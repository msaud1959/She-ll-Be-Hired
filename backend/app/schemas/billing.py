from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class CreditsOut(BaseModel):
    balance: int
    reserved: int
    available: int
    monthly_allowance: int
    period_resets_at: datetime | None = None


class CheckoutResponse(BaseModel):
    checkout_url: str


class CheckoutSubscriptionRequest(BaseModel):
    success_url: str
    cancel_url: str


class CheckoutCreditsRequest(BaseModel):
    success_url: str
    cancel_url: str
    quantity: int = 1
