"""Double-entry style portfolio ledger; mutation is restricted to approved orders/events."""
from .models import GateDecision, Instrument, OrderProposal
from .money import fee_minor, money_product

class Ledger:
    """Maintain integer cash and quantities with exact value reconciliation."""
    def __init__(self, prices: dict[str, Instrument]) -> None:
        self.prices = prices
        self.cash: dict[str, int] = {}
        self.positions: dict[str, dict[str, int]] = {}
        self.entries: list[dict[str, object]] = []

    def open_account(self, client_id: str, cash_minor: int) -> None:
        self.cash[client_id] = cash_minor
        self.positions[client_id] = {}

    def apply_order(self, decision: GateDecision) -> None:
        """Apply an order only when accompanied by an approved gate decision."""
        if not isinstance(decision, GateDecision) or not decision.approved:
            raise PermissionError("ledger accepts only approved compliance decisions")
        order=decision.order
        instrument = self.prices[order.instrument_id]
        quantity = order.quantity
        notional = money_product(abs(quantity), instrument.price_minor)
        fee = fee_minor(notional)
        delta_cash = notional + fee if quantity < 0 else -(notional + fee)
        self.cash[order.client_id] += delta_cash
        current = self.positions[order.client_id].get(order.instrument_id, 0)
        self.positions[order.client_id][order.instrument_id] = current + quantity
        self.entries.append({"client": order.client_id, "instrument": order.instrument_id,
                             "quantity": quantity, "cash_delta": delta_cash, "fee": fee})

    def apply_cashflow(self, client_id: str, amount_minor: int, memo: str) -> None:
        self.cash[client_id] += amount_minor
        self.entries.append({"client": client_id, "cashflow": amount_minor, "memo": memo})

    def nav(self, client_id: str) -> int:
        return self.cash[client_id] + sum(money_product(q, self.prices[i].price_minor)
            for i, q in self.positions[client_id].items())

    def reconcile(self, client_id: str, expected_nav_minor: int | None = None) -> bool:
        nav = self.nav(client_id)
        return nav >= 0 and (expected_nav_minor is None or nav == expected_nav_minor)
