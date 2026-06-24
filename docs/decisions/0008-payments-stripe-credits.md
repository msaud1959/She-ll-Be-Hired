# ADR-0008 — Stripe + reserve/commit credit ledger

**Status:** Accepted · **Date:** 2026-06-24

## Context
The model is hybrid: A$2 pay-per-generation **and** A$20/mo (50 credits). We must
never charge for a failed generation, never double-grant on webhook retries, and
stay out of PCI scope.

## Decision
Use **Stripe** (Checkout + Billing + customer portal). Credits are a ledger in
Postgres with **reserve-on-enqueue, commit-on-success** semantics. Stripe webhooks
are signature-verified and credit grants are **idempotent** keyed on the Stripe
event/intent id.

## Alternatives considered
- **Paddle / LemonSqueezy (merchant of record)** — handles global tax/VAT, useful
  later for international expansion; but Stripe is simpler to integrate first and
  is well-supported in AU. Revisit MoR when international tax overhead grows.
- **Rolling our own billing** — never; PCI and reconciliation risk.

## Consequences
- ✅ PCI scope stays with Stripe (Checkout/Elements); we store no card data.
- ✅ Reserve/commit means a broken render or crash releases the credit — users are
  only charged for delivered value (also a great trust signal).
- ✅ Idempotent webhook handling survives Stripe retries without double-granting.
- ⚠️ We own sales-tax/GST handling until/unless we adopt a MoR. Tracked for the
  international-expansion milestone.
