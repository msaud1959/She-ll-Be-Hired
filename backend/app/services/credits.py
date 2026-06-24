"""Generation credit ledger (ADR-0008): reserve-on-enqueue, commit-on-success.

The pure arithmetic lives in `LedgerOps` so it is unit-testable offline; the async
helpers apply it to the DB row inside a transaction (row-locked) so concurrent
generations can't oversell credits.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import GenerationCredit


class InsufficientCredits(Exception):
    pass


@dataclass
class LedgerState:
    balance: int
    reserved: int

    @property
    def available(self) -> int:
        return self.balance - self.reserved


class LedgerOps:
    """Pure operations on a (balance, reserved) pair. No I/O."""

    @staticmethod
    def reserve(state: LedgerState, amount: int = 1) -> LedgerState:
        if amount <= 0:
            raise ValueError("amount must be positive")
        if state.available < amount:
            raise InsufficientCredits(f"need {amount}, have {state.available}")
        return LedgerState(state.balance, state.reserved + amount)

    @staticmethod
    def commit(state: LedgerState, amount: int = 1) -> LedgerState:
        """Generation succeeded: consume the reservation from the balance."""
        if amount > state.reserved:
            raise ValueError("cannot commit more than reserved")
        return LedgerState(state.balance - amount, state.reserved - amount)

    @staticmethod
    def release(state: LedgerState, amount: int = 1) -> LedgerState:
        """Generation failed: free the reservation, balance untouched."""
        if amount > state.reserved:
            raise ValueError("cannot release more than reserved")
        return LedgerState(state.balance, state.reserved - amount)

    @staticmethod
    def grant(state: LedgerState, amount: int) -> LedgerState:
        return LedgerState(state.balance + amount, state.reserved)


# --- Async DB helpers (apply LedgerOps to the persisted wallet) ---

async def _get_wallet(db: AsyncSession, user_id: uuid.UUID) -> GenerationCredit:
    wallet = (
        await db.execute(
            select(GenerationCredit)
            .where(GenerationCredit.user_id == user_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if wallet is None:
        wallet = GenerationCredit(user_id=user_id, balance=0, reserved=0)
        db.add(wallet)
        await db.flush()
    return wallet


def _state(w: GenerationCredit) -> LedgerState:
    return LedgerState(balance=w.balance, reserved=w.reserved)


async def reserve_credit(db: AsyncSession, user_id: uuid.UUID, amount: int = 1) -> None:
    wallet = await _get_wallet(db, user_id)
    new = LedgerOps.reserve(_state(wallet), amount)
    wallet.balance, wallet.reserved = new.balance, new.reserved


async def commit_credit(db: AsyncSession, user_id: uuid.UUID, amount: int = 1) -> None:
    wallet = await _get_wallet(db, user_id)
    new = LedgerOps.commit(_state(wallet), amount)
    wallet.balance, wallet.reserved = new.balance, new.reserved


async def release_credit(db: AsyncSession, user_id: uuid.UUID, amount: int = 1) -> None:
    wallet = await _get_wallet(db, user_id)
    new = LedgerOps.release(_state(wallet), amount)
    wallet.balance, wallet.reserved = new.balance, new.reserved


async def grant_credits(db: AsyncSession, user_id: uuid.UUID, amount: int) -> None:
    wallet = await _get_wallet(db, user_id)
    new = LedgerOps.grant(_state(wallet), amount)
    wallet.balance, wallet.reserved = new.balance, new.reserved
