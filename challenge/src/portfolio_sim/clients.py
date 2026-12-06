"""Synthetic heterogeneous client accounts and deterministic life events."""
from datetime import date, timedelta
import numpy as np
from .models import AssetClass, ClientEvent, ClientProfile, PortfolioState

def make_clients(seed: int, count: int = 50) -> tuple[dict[str,ClientProfile],dict[str,PortfolioState],list[ClientEvent]]:
    """Create seeded client profiles, opening balances, and dated client events."""
    rng=np.random.default_rng(seed); profiles={}; states={}; events=[]
    for idx in range(count):
        cid=f"C{idx+1:03d}"; risk=int(rng.integers(1,6)); balance=int(rng.choice([25_000,250_000,2_500_000,20_000_000]))
        if idx==0: risk=1; balance=2_500_000
        if idx==1: balance=100
        prof=ClientProfile(cid,risk,int(rng.integers(252,2520)),int(rng.integers(25,80)),int(rng.integers(0,2_000_000)),date(2029,12,31),max_issuer_weight=float(rng.uniform(.15,.38)),max_instrument_weight=float(rng.uniform(.20,.50)),max_asset_class_weight={AssetClass.EQUITY:min(.9,.18+.14*risk),AssetClass.CORP_BOND:.45},min_credit_rating=5,max_duration=float(rng.uniform(3,10)),mandate=str(rng.choice(["balanced","income","growth","cash_only"],p=[.65,.15,.18,.02])),min_cash_buffer_minor=int(balance*.01),turnover_cap=2.0,frequency_cap=30,min_holding_days=2)
        if idx%9==0: prof.exclusions=frozenset({"CORP_HY"})
        profiles[cid]=prof; states[cid]=PortfolioState(cid,balance)
        # In-range dated cashflows, profile/KYC changes, and forced needs.
        for day in sorted(set([int(rng.integers(20,480)),int(rng.integers(20,480)),int(rng.integers(20,480))])):
            kind=str(rng.choice(["deposit","withdrawal","risk_change","kyc_expiry","liquidity_need"]))
            amount=int(balance*rng.uniform(.01,.08))
            if kind in ("deposit","withdrawal","liquidity_need"):
                events.append(ClientEvent(cid,day,kind,amount))
            elif kind=="risk_change": events.append(ClientEvent(cid,day,kind,value=max(1,risk-1)))
            else: events.append(ClientEvent(cid,day,kind,value=True))
    # One client has a dated KYC expiry and a next-day renewal event.
    expiry_day=260
    events.append(ClientEvent("C001",expiry_day,"kyc_expiry"))
    for expiry in [event for event in events if event.kind=="kyc_expiry"]:
        events.append(ClientEvent(expiry.client_id,expiry.day+1,"kyc_renewal"))
    # Explicit edge profiles: near-retirement and tiny balance.
    profiles["C001"].age=78
    if count > 1: profiles["C002"].min_cash_buffer_minor=50
    events.sort(key=lambda e:(e.day,e.client_id,e.kind))
    return profiles,states,events
