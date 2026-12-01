from datetime import datetime
from decimal import Decimal

import msgspec

from atlas_sdk.brokers.models import Fill, Side
from atlas_sdk.protocol import Account

# Cost released on a partial sell is rounded to this, so every amount stays an exact
# finite decimal and equity == starting cash + realized + unrealized holds exactly.
_COST_PRECISION = Decimal("1e-9")


class Position(msgspec.Struct, frozen=True):
    qty: Decimal  # units held, > 0 (long only for now)
    cost: Decimal  # total paid for the units held, fees excluded

    @property
    def avg_cost(self) -> Decimal:
        return self.cost / self.qty


class PortfolioState(msgspec.Struct):
    """What the Ledger saves, and what an AccountTracker starts from."""

    cash: Decimal
    positions: dict[str, Position]  # instrument_id -> position
    realized_pnl: Decimal
    peak_equity: Decimal
    marks: dict[str, Decimal] = {}  # instrument_id -> latest price

    @classmethod
    def fresh(cls, starting_cash: Decimal) -> "PortfolioState":
        return cls(starting_cash, {}, Decimal(0), starting_cash)


class AccountTracker:
    """
    The Account Tracker holds information for a *deployment's* account.
    Holds: cash, positions, PnL, peak equity, and drawdown.

    the Message Bus turns its snapshots into `Account` messages while
    the Risk Gate checks its drawdown against limits and the Ledger saves its state.

    Fees are charged to realized PnL, so equity = starting cash + realized + unrealized.
    Long positions only for now: selling more than is held raises ValueError.

    Args:
        state: `PortfolioState.fresh(starting_cash)` on a first run, or the state
            last saved to the Ledger on a restart.
    """

    def __init__(self, state: PortfolioState) -> None:
        self._cash = state.cash
        self._realized_pnl = state.realized_pnl
        self._peak_equity = state.peak_equity
        self._positions = dict(state.positions)  # Position is frozen, so sharing is safe
        self._marks = dict(state.marks)

    def on_fill(self, fill: Fill, instrument_id: str, side: Side) -> None:
        """
        Apply a fill to cash, the position and realized PnL.

        Args:
            fill: The fill from the broker
            instrument_id: Instrument the order was for
            side: Side of the order

        Raises:
            ValueError: Fill qty is not positive, or a sell is larger than the position held
        """
        if fill.qty <= 0:
            raise ValueError(f"fill qty must be positive, got {fill.qty}")
        pos = self._positions.get(instrument_id)
        held = pos.qty if pos else Decimal(0)
        notional = fill.qty * fill.price

        if side == "buy":
            cost = pos.cost if pos else Decimal(0)
            self._positions[instrument_id] = Position(held + fill.qty, cost + notional)
            self._cash -= notional + fill.fee
            self._realized_pnl -= fill.fee
        else:
            if pos is None or fill.qty > held:
                raise ValueError(f"sell of {fill.qty} {instrument_id} exceeds position {held}")
            # Release cost in proportion to qty sold. A full close releases all of it,
            # so rounding from a non-terminating average never leaks into realized PnL.
            released = (
                pos.cost
                if fill.qty == held
                else (pos.cost * fill.qty / held).quantize(_COST_PRECISION)
            )
            self._realized_pnl += notional - released - fill.fee
            self._cash += notional - fill.fee
            if fill.qty == held:
                del self._positions[instrument_id]
            else:
                self._positions[instrument_id] = Position(held - fill.qty, pos.cost - released)

        self._marks[instrument_id] = fill.price
        self._update_peak()

    def on_mark(self, instrument_id: str, price: Decimal) -> None:
        """
        Record the latest price for an instrument.

        Args:
            instrument_id: Instrument the price is for
            price: Latest price, e.g. a bar close
        """
        self._marks[instrument_id] = price
        if instrument_id in self._positions:
            self._update_peak()

    def snapshot(self, ts: datetime) -> Account:
        """
        Build an Account message from the current state.

        Args:
            ts: When the snapshot is taken

        Returns:
            The deployment's account
        """
        unrealized, market_value = self._valuation()
        equity = self._cash + market_value
        self._peak_equity = max(self._peak_equity, equity)
        peak = self._peak_equity
        drawdown = (equity - peak) / peak if peak else Decimal(0)
        return Account(
            ts=ts,
            equity=equity,
            cash=self._cash,
            realized_pnl=self._realized_pnl,
            unrealized_pnl=unrealized,
            peak_equity=peak,
            drawdown=drawdown,
        )

    def state(self) -> PortfolioState:
        """
        Copy the current state for the Ledger to save.

        Returns:
            State that restores this tracker when passed to AccountTracker()
        """
        return PortfolioState(
            cash=self._cash,
            positions=dict(self._positions),
            realized_pnl=self._realized_pnl,
            peak_equity=self._peak_equity,
            marks=dict(self._marks),
        )

    def _valuation(self) -> tuple[Decimal, Decimal]:
        """Return (unrealized PnL, market value) of open positions at current marks."""
        unrealized = Decimal(0)
        market_value = Decimal(0)
        for instr, p in self._positions.items():
            value = self._marks[instr] * p.qty if instr in self._marks else p.cost
            unrealized += value - p.cost
            market_value += value
        return unrealized, market_value

    def _update_peak(self) -> None:
        # Called on every fill and mark, so highs between snapshots still count.
        equity = self._cash + self._valuation()[1]
        self._peak_equity = max(self._peak_equity, equity)
