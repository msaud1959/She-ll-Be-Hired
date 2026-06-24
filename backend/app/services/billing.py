"""Stripe integration (ADR-0008).

Checkout session creation + webhook handling with idempotent credit grants. A
Stripe event is recorded as a Payment keyed on the payment-intent id, so webhook
retries can never double-grant credits.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.models.billing import Payment, PaymentKind, PaymentStatus
from app.models.user import User

log = get_logger("services.billing")


def _stripe():
    if not settings.stripe_secret_key:
        raise RuntimeError("Stripe is not configured (STRIPE_SECRET_KEY missing)")
    import stripe

    stripe.api_key = settings.stripe_secret_key
    return stripe


def create_subscription_checkout(user: User, success_url: str, cancel_url: str) -> str:
    stripe = _stripe()
    session = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": settings.stripe_price_subscription_monthly, "quantity": 1}],
        success_url=success_url,
        cancel_url=cancel_url,
        client_reference_id=str(user.id),
        metadata={"user_id": str(user.id), "kind": "subscription"},
    )
    return session.url


def create_credit_checkout(user: User, success_url: str, cancel_url: str, quantity: int) -> str:
    stripe = _stripe()
    session = stripe.checkout.Session.create(
        mode="payment",
        line_items=[{"price": settings.stripe_price_credit_pack, "quantity": quantity}],
        success_url=success_url,
        cancel_url=cancel_url,
        client_reference_id=str(user.id),
        metadata={"user_id": str(user.id), "kind": "credit_pack", "quantity": str(quantity)},
    )
    return session.url


async def handle_stripe_event(
    db: AsyncSession, payload: bytes, signature: str, credit_service
) -> str:
    """Verify + process a Stripe webhook. Idempotent on the payment-intent id."""
    import stripe

    try:
        event = stripe.Webhook.construct_event(
            payload, signature, settings.stripe_webhook_secret
        )
    except Exception as exc:  # signature/parse failure
        raise ValueError(f"Invalid Stripe signature: {exc}") from exc

    if event["type"] != "checkout.session.completed":
        return "ignored"

    session = event["data"]["object"]
    intent_id = session.get("payment_intent") or session.get("id")
    metadata = session.get("metadata") or {}
    user_id = uuid.UUID(metadata["user_id"])
    kind = metadata.get("kind", "credit_pack")

    # Idempotency guard: skip if we've already recorded this intent.
    existing = (
        await db.execute(select(Payment).where(Payment.stripe_payment_intent_id == intent_id))
    ).scalar_one_or_none()
    if existing is not None:
        return "duplicate"

    if kind == "subscription":
        credits_granted = settings.subscription_monthly_credits
        payment_kind = PaymentKind.subscription
    else:
        quantity = int(metadata.get("quantity", "1"))
        credits_granted = settings.credit_pack_size * quantity
        payment_kind = PaymentKind.credit_pack

    payment = Payment(
        user_id=user_id,
        stripe_payment_intent_id=intent_id,
        amount=(session.get("amount_total") or 0) / 100,
        currency=(session.get("currency") or settings.currency),
        kind=payment_kind,
        status=PaymentStatus.succeeded,
        credits_granted=credits_granted,
    )
    db.add(payment)
    await credit_service.grant_credits(db, user_id, credits_granted)
    await db.flush()
    log.info("stripe_credit_grant", user_id=str(user_id), credits=credits_granted, kind=kind)
    return "processed"
