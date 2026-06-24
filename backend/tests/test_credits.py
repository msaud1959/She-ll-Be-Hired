import pytest

from app.services.credits import InsufficientCredits, LedgerOps, LedgerState


def test_reserve_then_commit():
    s = LedgerState(balance=5, reserved=0)
    s = LedgerOps.reserve(s, 1)
    assert s.reserved == 1 and s.available == 4
    s = LedgerOps.commit(s, 1)
    assert s.balance == 4 and s.reserved == 0


def test_reserve_then_release_keeps_balance():
    s = LedgerState(balance=3, reserved=0)
    s = LedgerOps.reserve(s, 1)
    s = LedgerOps.release(s, 1)
    assert s.balance == 3 and s.reserved == 0  # failed render costs nothing


def test_cannot_oversell():
    s = LedgerState(balance=1, reserved=1)  # the only credit is already reserved
    with pytest.raises(InsufficientCredits):
        LedgerOps.reserve(s, 1)


def test_grant_adds_balance():
    s = LedgerState(balance=0, reserved=0)
    s = LedgerOps.grant(s, 50)
    assert s.balance == 50


def test_commit_more_than_reserved_is_error():
    s = LedgerState(balance=5, reserved=1)
    with pytest.raises(ValueError):
        LedgerOps.commit(s, 2)
