"""Deterministic pre-trade compliance gate: the sole authorization decision path."""
from __future__ import annotations
from collections import defaultdict
from datetime import date
from .models import AssetClass, ClientProfile, GateDecision, Instrument, OrderProposal, PortfolioState, RuleVerdict
from .money import fee_minor, money_product

class ComplianceGate:
    """Evaluate proposed orders using auditable deterministic rule predicates."""
    def __init__(self, instruments: dict[str, Instrument], fee_rate: float = 0.001) -> None:
        self.instruments = instruments
        self.fee_rate = fee_rate
        self.decisions = 0

    def evaluate(self, order: OrderProposal, profile: ClientProfile, state: PortfolioState,
                 quantities: dict[str, int], cash_minor: int, nav_minor: int,
                 today: date, day_index: int) -> GateDecision:
        """Return approval only when every rule passes against projected state."""
        self.decisions += 1
        inst = self.instruments.get(order.instrument_id)
        checks: list[RuleVerdict] = []
        def add(rule: str, ok: bool, reason: str, **inputs: object) -> None:
            checks.append(RuleVerdict(rule, bool(ok), reason if ok else reason, inputs))
        if inst is None:
            add("ORDER-001", False, "unknown instrument", instrument=order.instrument_id)
            return GateDecision(False, tuple(checks), order)
        delta = order.quantity
        current = quantities.get(inst.instrument_id, 0)
        projected = current + delta
        price = inst.price_minor
        notional = money_product(abs(delta), price)
        fee = int(round(notional * self.fee_rate))
        cash_after = cash_minor - (notional + fee if delta > 0 else -(notional - fee))
        projected_qty = dict(quantities); projected_qty[inst.instrument_id] = projected
        projected_nav = nav_minor - fee
        value = {key: money_product(max(qty, 0), self.instruments[key].price_minor)
                 for key, qty in projected_qty.items() if qty > 0}
        value["__cash__"] = cash_after
        total = max(1, sum(value.values()))
        add("ORDER-001", delta != 0 and abs(delta) % max(1, inst.lot_size) == 0,
            "nonzero quantity must be a multiple of lot size", quantity=delta, lot=inst.lot_size)
        add("KYC-001", profile.kyc_valid and today <= profile.kyc_expiry,
            "KYC valid on trade date", valid=profile.kyc_valid, expiry=profile.kyc_expiry.isoformat(), today=today.isoformat())
        add("MAND-001", profile.mandate != "cash_only" or inst.asset_class == AssetClass.CASH or delta < 0,
            "mandate permits action", mandate=profile.mandate, asset_class=inst.asset_class.value)
        add("EXCL-001", inst.instrument_id not in profile.exclusions and inst.asset_class.value not in profile.exclusions and (not inst.restricted or delta < 0),
            "instrument is permitted", exclusions=sorted(profile.exclusions), restricted=inst.restricted)
        max_eq = min(0.90, 0.25 + 0.12 * profile.risk_band)
        suitable = inst.asset_class not in {AssetClass.EQUITY, AssetClass.GOLD} or profile.risk_band >= 2
        if inst.asset_class in {AssetClass.EQUITY, AssetClass.GOLD}: suitable = delta < 0 or profile.risk_band >= 2
        if inst.asset_class == AssetClass.EQUITY: suitable = suitable and projected_qty[inst.instrument_id] >= 0
        add("SUIT-001", suitable, "risk band permits instrument", risk_band=profile.risk_band, asset_class=inst.asset_class.value, max_equity=max_eq)
        add("CREDIT-001", inst.asset_class != AssetClass.CORP_BOND or (inst.rating > 0 and inst.rating <= profile.min_credit_rating),
            "credit rating meets floor", rating=inst.rating, floor=profile.min_credit_rating)
        add("DUR-001", inst.asset_class not in {AssetClass.GOV_BOND, AssetClass.CORP_BOND} or inst.duration <= profile.max_duration,
            "instrument duration is within limit", duration=inst.duration, limit=profile.max_duration)
        add("CASH-001", projected >= 0 and cash_after >= 0, "no short position or negative cash", projected_quantity=projected, cash_after=cash_after)
        reserve = max(profile.min_cash_buffer_minor, state.reserved_withdrawals_minor)
        liquidity_ok=cash_after>=reserve or (cash_minor<reserve and delta<0 and cash_after>cash_minor)
        add("LIQ-001",liquidity_ok,"cash covers reserve or the sale reduces an existing shortfall",cash_after=cash_after,cash_before=cash_minor,reserve=reserve)
        def concentrations(positions: dict[str, int], cash: int) -> tuple[dict[str,float],dict[str,float],dict[AssetClass,float]]:
            amounts={key:money_product(max(qty,0),self.instruments[key].price_minor) for key,qty in positions.items() if qty>0}
            denominator=max(1,sum(amounts.values())+cash)
            issuers: dict[str,float]=defaultdict(float); classes: dict[AssetClass,float]=defaultdict(float)
            instruments_w={}
            for key,amount in amounts.items():
                holding=self.instruments[key]; weight=amount/denominator
                instruments_w[key]=weight; issuers[holding.issuer]+=weight; classes[holding.asset_class]+=weight
            return issuers,instruments_w,classes
        old_issuers,old_instruments,old_classes=concentrations(quantities,cash_minor)
        new_issuers,new_instruments,new_classes=concentrations(projected_qty,cash_after)
        # When passive drift has already broken a limit, permit only non-worsening trades;
        # remediation can then reduce an exposure through this same gate.
        issuer_ok=all(new_issuers.get(k,0) <= max(profile.max_issuer_weight,old_issuers.get(k,0))+1e-12 for k in set(old_issuers)|set(new_issuers))
        add("CONC-001", issuer_ok, "issuer concentrations meet limits or do not worsen",
            max_weight=max(new_issuers.values(),default=0.0), limit=profile.max_issuer_weight)
        instrument_ok=all(new_instruments.get(k,0) <= max(profile.max_instrument_weight,old_instruments.get(k,0))+1e-12 for k in set(old_instruments)|set(new_instruments))
        class_ok=all(new_classes.get(k,0) <= max(profile.max_asset_class_weight.get(k,1.0),old_classes.get(k,0))+1e-12 for k in set(old_classes)|set(new_classes))
        add("CONC-002",instrument_ok and class_ok,"instrument and class concentrations meet limits or do not worsen",
            max_instrument_weight=max(new_instruments.values(),default=0.0),instrument_limit=profile.max_instrument_weight,
            max_class_weight=max(new_classes.values(),default=0.0))
        turnover_cap_minor = max(1, int(max(nav_minor, 1) * profile.turnover_cap))
        add("TURN-001", state.turnover_today_minor + notional <= turnover_cap_minor, "daily turnover within limit", turnover=state.turnover_today_minor + notional, limit=turnover_cap_minor)
        add("FREQ-001", state.trades_today < profile.frequency_cap, "daily trade count within limit", trades=state.trades_today, limit=profile.frequency_cap)
        held_days = day_index - state.last_trade_day.get(inst.instrument_id, -10**9)
        add("HOLD-001", delta < 0 or current == 0 or held_days >= profile.min_holding_days,
            "minimum holding period respected", held_days=held_days, minimum=profile.min_holding_days)
        return GateDecision(all(v.passed for v in checks), tuple(checks), order)
