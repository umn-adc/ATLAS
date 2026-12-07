import random
from datetime import UTC, datetime
from decimal import Decimal as D

import msgspec
import pytest

from atlas_sdk.brokers.models import Fill
from atlasdaemon.portfolio import AccountTracker, PortfolioState, Position

TS = datetime(2026, 1, 2, 14, 30, tzinfo=UTC)
AAPL = "AAPL.ALPACA"
MSFT = "MSFT.ALPACA"
START = D(10000)


def fill(qty: D | int | str, price: D | int | str, fee: D | int | str = 0) -> Fill:
    return Fill("c1", "t1", D(qty), D(price), D(fee), "USD", TS)


def fresh() -> AccountTracker:
    return AccountTracker(PortfolioState.fresh(START))


def assert_balances(t: AccountTracker) -> None:
    """Every dollar of equity is starting cash, realized PnL or unrealized PnL."""
    a = t.snapshot(TS)
    assert a.equity == START + a.realized_pnl + a.unrealized_pnl


# --- starting state ---


def test_fresh_account_is_flat_at_its_peak():
    a = fresh().snapshot(TS)
    assert (a.equity, a.cash, a.peak_equity) == (START, START, START)
    assert (a.realized_pnl, a.unrealized_pnl, a.drawdown) == (0, 0, 0)


def test_zero_peak_gives_zero_drawdown_not_division_error():
    a = AccountTracker(PortfolioState.fresh(D(0))).snapshot(TS)
    assert a.drawdown == 0


# --- fills ---


def test_buy_moves_cash_into_position_and_charges_fee_to_realized():
    t = fresh()
    t.on_fill(fill(10, 180, fee="1.50"), AAPL, "buy")
    a = t.snapshot(TS)
    assert a.cash == D("8198.50")
    assert a.realized_pnl == D("-1.50")
    assert a.equity == D("9998.50")  # position marked at the fill price
    assert_balances(t)


def test_buys_average_cost_and_partial_sell_keeps_it():
    t = fresh()
    t.on_fill(fill(10, 180), AAPL, "buy")
    t.on_fill(fill(10, 190), AAPL, "buy")
    t.on_fill(fill(5, 200), AAPL, "sell")

    pos = t.state().positions[AAPL]
    assert (pos.qty, pos.avg_cost) == (15, 185)
    assert t.snapshot(TS).realized_pnl == (200 - 185) * 5
    assert_balances(t)


def test_closing_at_a_loss_removes_position_and_books_the_loss():
    t = fresh()
    t.on_fill(fill(10, 180, fee=1), AAPL, "buy")
    t.on_fill(fill(10, 170, fee=1), AAPL, "sell")
    s = t.state()
    assert AAPL not in s.positions
    assert s.realized_pnl == -102
    assert s.cash == START - 102


def test_non_terminating_average_cost_closes_to_exact_pnl():
    # avg cost is 100.666..., which Decimal cannot hold exactly. Selling in pieces
    # must still realize exactly what the cash shows once the position is closed.
    t = fresh()
    t.on_fill(fill(1, 100), AAPL, "buy")
    t.on_fill(fill(2, 101), AAPL, "buy")
    for _ in range(3):
        t.on_fill(fill(1, 102), AAPL, "sell")

    s = t.state()
    assert s.positions == {}
    assert s.realized_pnl == 3 * 102 - 302
    assert s.cash - START == s.realized_pnl


@pytest.mark.parametrize(
    "instrument, qty",
    [(AAPL, 6), (MSFT, 1)],  # more than held / never held
    ids=["more-than-held", "not-held"],
)
def test_oversell_is_rejected_and_leaves_account_untouched(instrument, qty):
    t = fresh()
    t.on_fill(fill(5, 100), AAPL, "buy")
    before = t.state()
    with pytest.raises(ValueError, match="exceeds position"):
        t.on_fill(fill(qty, 100), instrument, "sell")
    assert t.state() == before


@pytest.mark.parametrize("side", ["buy", "sell"])
@pytest.mark.parametrize("qty", [0, -1])
def test_non_positive_fill_qty_is_rejected(side, qty):
    t = fresh()
    t.on_fill(fill(5, 100), AAPL, "buy")
    before = t.state()
    with pytest.raises(ValueError, match="positive"):
        t.on_fill(fill(qty, 100), AAPL, side)
    assert t.state() == before


# --- marks and valuation ---


def test_mark_changes_unrealized_pnl_only():
    t = fresh()
    t.on_fill(fill(10, 180), AAPL, "buy")
    t.on_mark(AAPL, D("187.25"))
    a = t.snapshot(TS)
    assert a.unrealized_pnl == D("72.50")
    assert a.realized_pnl == 0
    assert a.cash == START - 1800
    assert_balances(t)


def test_unmarked_position_is_valued_at_cost():
    state = PortfolioState(
        cash=D(0),
        positions={AAPL: Position(D(10), D(1800))},
        realized_pnl=D(0),
        peak_equity=D(1800),
    )
    a = AccountTracker(state).snapshot(TS)
    assert (a.equity, a.unrealized_pnl) == (1800, 0)


def test_positions_are_valued_independently():
    t = fresh()
    t.on_fill(fill(10, 100), AAPL, "buy")
    t.on_fill(fill(10, 50), MSFT, "buy")
    t.on_mark(AAPL, D(110))
    t.on_mark(MSFT, D(45))
    assert t.snapshot(TS).unrealized_pnl == 100 - 50
    assert_balances(t)


def test_mark_for_instrument_not_held_does_not_move_equity():
    t = fresh()
    t.on_mark(MSFT, D(999))
    a = t.snapshot(TS)
    assert (a.equity, a.peak_equity) == (START, START)


# --- peak equity and drawdown ---


def test_drawdown_is_measured_from_the_peak():
    t = fresh()
    t.on_fill(fill(100, 100), AAPL, "buy")
    t.on_mark(AAPL, D(120))  # equity 12000
    t.on_mark(AAPL, D(102))  # equity 10200
    a = t.snapshot(TS)
    assert a.peak_equity == 12000
    assert a.drawdown == D("-0.15")


def test_peak_includes_highs_never_snapshotted():
    t = fresh()
    t.on_fill(fill(100, 100), AAPL, "buy")
    t.on_mark(AAPL, D(130))
    t.on_mark(AAPL, D(100))
    assert t.snapshot(TS).peak_equity == 13000


def test_new_high_resets_drawdown_to_zero():
    t = fresh()
    t.on_fill(fill(100, 100), AAPL, "buy")
    t.on_mark(AAPL, D(90))
    t.on_mark(AAPL, D(105))
    a = t.snapshot(TS)
    assert (a.peak_equity, a.drawdown) == (10500, 0)


def test_snapshot_does_not_change_state():
    t = fresh()
    t.on_fill(fill(10, 100), AAPL, "buy")
    t.on_mark(AAPL, D(95))
    assert t.snapshot(TS) == t.snapshot(TS)


# --- saving and restoring ---


def test_restart_from_saved_state_restores_drawdown():
    t = fresh()
    t.on_fill(fill(100, 100), AAPL, "buy")
    t.on_mark(AAPL, D(120))
    t.on_mark(AAPL, D(102))

    # Round-trip through msgpack, the way the Ledger will store it.
    saved = msgspec.msgpack.encode(t.state())
    restored = AccountTracker(msgspec.msgpack.decode(saved, type=PortfolioState))

    assert restored.snapshot(TS) == t.snapshot(TS)


def test_tracker_and_saved_state_do_not_share_dicts():
    given = PortfolioState.fresh(START)
    t = AccountTracker(given)
    saved = t.state()

    t.on_fill(fill(10, 100), AAPL, "buy")

    assert given.positions == {} and given.marks == {}
    assert saved.positions == {} and saved.marks == {}


# --- invariant over arbitrary trading ---


@pytest.mark.parametrize("seed", range(5))
def test_random_trading_keeps_books_balanced(seed):
    """Random buys, sells and marks: equity always balances, and once everything is
    sold the realized PnL is exactly the change in cash."""
    rng = random.Random(seed)
    t = fresh()
    held = {AAPL: D(0), MSFT: D(0)}

    def price():
        return D(rng.randint(5000, 15000)) / 100

    for _ in range(200):
        instr = rng.choice([AAPL, MSFT])
        action = rng.choice(["buy", "sell", "mark"])
        if action == "buy":
            qty = D(rng.randint(1, 7))
            t.on_fill(fill(qty, price(), fee=D(rng.randint(0, 99)) / 100), instr, "buy")
            held[instr] += qty
        elif action == "sell" and held[instr]:
            qty = D(rng.randint(1, int(held[instr])))
            t.on_fill(fill(qty, price(), fee=D(rng.randint(0, 99)) / 100), instr, "sell")
            held[instr] -= qty
        else:
            t.on_mark(instr, price())
        assert_balances(t)
        a = t.snapshot(TS)
        assert a.drawdown <= 0 and a.peak_equity >= a.equity

    for instr, qty in held.items():
        if qty:
            t.on_fill(fill(qty, price()), instr, "sell")

    s = t.state()
    assert s.positions == {}
    assert s.cash - START == s.realized_pnl
