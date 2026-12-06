"""Independent portfolio-state verification for daily defense in depth."""
from datetime import date
from .models import ClientProfile, Instrument, PortfolioState
from .money import money_product

class PostTradeVerifier:
    """Recheck holdings and cash after trades, events, and market repricing."""
    def __init__(self, instruments: dict[str, Instrument]) -> None:
        self.instruments = instruments

    def verify(self, profile: ClientProfile, state: PortfolioState, cash_minor: int,
               nav_minor: int, today: date) -> list[str]:
        """Return current state violations; KYC is evaluated on orders, not holdings."""
        breaches: list[str] = []
        if cash_minor < 0: breaches.append("CASH-001")
        if cash_minor < max(profile.min_cash_buffer_minor, state.reserved_withdrawals_minor): breaches.append("LIQ-001")
        values: dict[str,int] = {}
        for key, qty in state.quantities.items():
            if qty < 0: breaches.append("CASH-001"); continue
            if qty == 0: continue
            inst = self.instruments[key]
            values[key] = money_product(qty, inst.price_minor)
            if key in profile.exclusions or inst.asset_class.value in profile.exclusions or inst.restricted: breaches.append("EXCL-001")
            if profile.mandate=="cash_only" and inst.asset_class.value not in {"liquid_fund","cash"}: breaches.append("MAND-001")
            if inst.asset_class.value in {"equity","gold"} and profile.risk_band<2: breaches.append("SUIT-001")
            if inst.asset_class.value in {"corporate_bond","government_bond"} and inst.duration > profile.max_duration: breaches.append("DUR-001")
            if inst.asset_class.value == "corporate_bond" and (inst.rating == 0 or inst.rating > profile.min_credit_rating): breaches.append("CREDIT-001")
        total=max(1,sum(values.values())+cash_minor)
        for key,val in values.items():
            inst=self.instruments[key]
            if val/total>profile.max_instrument_weight: breaches.append("CONC-002")
            issuer=sum(v for k,v in values.items() if self.instruments[k].issuer==inst.issuer)
            if issuer/total>profile.max_issuer_weight: breaches.append("CONC-001")
            class_value=sum(v for k,v in values.items() if self.instruments[k].asset_class==inst.asset_class)
            if class_value/total>profile.max_asset_class_weight.get(inst.asset_class,1.0): breaches.append("CONC-002")
        return sorted(set(breaches))
