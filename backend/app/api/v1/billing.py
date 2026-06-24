from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.db import get_db
from app.core.logging import get_logger
from app.models.billing import GenerationCredit
from app.models.user import User
from app.schemas.billing import (
    CheckoutCreditsRequest,
    CheckoutResponse,
    CheckoutSubscriptionRequest,
    CreditsOut,
)
from app.services import credits as credit_service
from app.services.billing import (
    create_credit_checkout,
    create_subscription_checkout,
    handle_stripe_event,
)

router = APIRouter(tags=["billing"])
log = get_logger("api.billing")


@router.get("/billing/credits", response_model=CreditsOut)
async def get_credits(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> CreditsOut:
    wallet = (
        await db.execute(select(GenerationCredit).where(GenerationCredit.user_id == user.id))
    ).scalar_one_or_none()
    if wallet is None:
        wallet = GenerationCredit(user_id=user.id, balance=0, reserved=0)
        db.add(wallet)
        await db.flush()
    return CreditsOut(
        balance=wallet.balance,
        reserved=wallet.reserved,
        available=wallet.balance - wallet.reserved,
        monthly_allowance=wallet.monthly_allowance,
        period_resets_at=wallet.period_resets_at,
    )


@router.post("/billing/checkout/subscription", response_model=CheckoutResponse)
async def checkout_subscription(
    payload: CheckoutSubscriptionRequest, user: User = Depends(get_current_user)
) -> CheckoutResponse:
    url = create_subscription_checkout(user, payload.success_url, payload.cancel_url)
    return CheckoutResponse(checkout_url=url)


@router.post("/billing/checkout/credits", response_model=CheckoutResponse)
async def checkout_credits(
    payload: CheckoutCreditsRequest, user: User = Depends(get_current_user)
) -> CheckoutResponse:
    url = create_credit_checkout(user, payload.success_url, payload.cancel_url, payload.quantity)
    return CheckoutResponse(checkout_url=url)


@router.post("/webhooks/stripe", include_in_schema=False)
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(default=""),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    if not settings.stripe_webhook_secret:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Billing not configured")
    payload = await request.body()
    try:
        result = await handle_stripe_event(db, payload, stripe_signature, credit_service)
    except ValueError as exc:  # signature / parse error
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    return {"status": result}
