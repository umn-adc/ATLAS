from decimal import Decimal

from atlas_sdk.brokers.models import RiskView


class DrawdownGuard:
    """
    Enforces one deployment's max-drawdown limit.

    Once drawdown reaches the limit the guard trips, and it stays tripped even if equity
    recovers: a deployment that breached its limit is stopped, not let back in on a bounce.
    While tripped, only orders that reduce a position are allowed, so the deployment can
    still get flat.

    The Risk Gate calls `observe()` on every account update, so a breach is caught even
    when the strategy sends no orders, and `check()` on every Submit and Replace.

    Args:
        max_drawdown: Largest loss from peak equity allowed, as a positive fraction,
            e.g. Decimal("0.20") for 20%. None means no limit.
        tripped: Whether the guard was already tripped, e.g. restored after a restart.

    Raises:
        ValueError: max_drawdown is not in (0, 1]
    """

    def __init__(self, max_drawdown: Decimal | None, tripped: bool = False) -> None:
        if max_drawdown is not None and not 0 < max_drawdown <= 1:
            raise ValueError(f"max_drawdown must be in (0, 1], got {max_drawdown}")
        self._max_drawdown = max_drawdown
        self._tripped = tripped

    @property
    def tripped(self) -> bool:
        return self._tripped

    def observe(self, drawdown: Decimal) -> bool:
        """
        Record the deployment's current drawdown.

        Args:
            drawdown: From `Account.drawdown`, a fraction <= 0, e.g. Decimal("-0.15")

        Returns:
            True only on the update that trips the guard, so the caller sends one breach event
        """
        if self._tripped or self._max_drawdown is None:
            return False
        if drawdown <= -self._max_drawdown:
            self._tripped = True
            return True
        return False

    def check(self, order: RiskView, drawdown: Decimal) -> str | None:
        """
        Decide whether an order may go out.

        Args:
            order: The order as the Risk Gate sees it
            drawdown: The deployment's current drawdown, a fraction <= 0

        Returns:
            None if the order may go out, otherwise the reason it was rejected
        """
        self.observe(drawdown)
        if not self._tripped or order.reduces_position:
            return None
        assert self._max_drawdown is not None  # only a set limit can trip
        return (
            f"max drawdown breached: {_pct(drawdown)} from peak, "
            f"limit {_pct(self._max_drawdown)}; only position-reducing orders allowed"
        )


def _pct(fraction: Decimal) -> str:
    return f"{abs(fraction) * 100:.1f}%"
