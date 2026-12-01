from decimal import Decimal as D

import pytest

from atlas_sdk.brokers.models import RiskView
from atlasdaemon.risk_gate.drawdown import DrawdownGuard

LIMIT = D("0.20")


def order(reduces_position: bool = False) -> RiskView:
    return RiskView("AAPL.ALPACA", "buy", D(10), D(1800), reduces_position)


# --- no limit ---


def test_no_limit_allows_everything_and_never_trips():
    guard = DrawdownGuard(None)
    assert guard.check(order(), D("-0.99")) is None
    assert guard.observe(D("-0.99")) is False
    assert not guard.tripped


# --- the limit boundary ---


@pytest.mark.parametrize(
    "drawdown, allowed",
    [
        (D(0), True),
        (D("-0.1999"), True),
        (D("-0.20"), False),  # reaching the limit counts as a breach
        (D("-0.35"), False),
        (D("-1.5"), False),  # equity below zero
    ],
)
def test_new_exposure_blocked_from_the_limit_on(drawdown, allowed):
    assert (DrawdownGuard(LIMIT).check(order(), drawdown) is None) is allowed


def test_position_reducing_orders_always_allowed():
    guard = DrawdownGuard(LIMIT)
    assert guard.check(order(reduces_position=True), D("-0.50")) is None
    assert guard.tripped  # the check still trips the guard


def test_rejection_reason_states_drawdown_and_limit():
    reason = DrawdownGuard(LIMIT).check(order(), D("-0.2125"))
    assert reason is not None
    assert "21.2%" in reason and "20.0%" in reason


# --- latching ---


def test_stays_tripped_after_equity_recovers():
    guard = DrawdownGuard(LIMIT)
    guard.observe(D("-0.25"))
    assert guard.check(order(), D(0)) is not None


def test_observe_reports_the_breach_exactly_once():
    guard = DrawdownGuard(LIMIT)
    assert [guard.observe(d) for d in (D("-0.1"), D("-0.2"), D("-0.3"), D(0))] == [
        False,
        True,
        False,
        False,
    ]


def test_breach_seen_through_check_is_not_reported_again_by_observe():
    # check() trips the guard itself, so the following account update must not
    # produce a second breach event.
    guard = DrawdownGuard(LIMIT)
    guard.check(order(), D("-0.3"))
    assert guard.observe(D("-0.3")) is False


def test_restored_tripped_guard_blocks_immediately():
    guard = DrawdownGuard(LIMIT, tripped=True)
    assert guard.check(order(), D(0)) is not None
    assert guard.check(order(reduces_position=True), D(0)) is None


# --- configuration ---


@pytest.mark.parametrize("bad", [D(0), D("-0.2"), D("1.01")])
def test_invalid_limit_rejected(bad):
    with pytest.raises(ValueError, match="max_drawdown"):
        DrawdownGuard(bad)


def test_full_loss_limit_is_valid():
    guard = DrawdownGuard(D(1))
    assert guard.check(order(), D("-0.99")) is None
    assert guard.check(order(), D(-1)) is not None
