"""Deterministic constrained allocation agent."""
from collections import defaultdict
from .models import AssetClass, ClientProfile, Instrument
from .research import Estimate

def target_weights(profile: ClientProfile, instruments: dict[str,Instrument], estimates: dict[str,Estimate]) -> dict[str,float]:
    """Allocate risk-adjusted budget subject to instrument, issuer, and class caps."""
    eligible=[]
    for key,inst in instruments.items():
        if key in profile.exclusions or inst.asset_class.value in profile.exclusions or inst.restricted: continue
        if inst.asset_class==AssetClass.CORP_BOND and (inst.rating==0 or inst.rating>profile.min_credit_rating): continue
        if inst.duration>profile.max_duration and inst.asset_class in {AssetClass.GOV_BOND,AssetClass.CORP_BOND}: continue
        if profile.mandate=="cash_only" and inst.asset_class not in {AssetClass.LIQUID}: continue
        if inst.asset_class in {AssetClass.EQUITY,AssetClass.GOLD} and profile.risk_band<2: continue
        e=estimates[key]; score=max(.0001,e.expected_return)/(e.volatility**2+.0001)
        eligible.append((key,inst,score))
    if not eligible:return {}
    # Keep headroom for price drift between rebalance dates. Allocate greedily by score;
    # residual budget remains in cash rather than being renormalized past a constraint.
    weights={key:0.0 for key,_,_ in eligible}; issuer_used=defaultdict(float); class_used=defaultdict(float)
    instrument_cap=max(0.0,profile.max_instrument_weight*.80)
    issuer_cap=max(0.0,profile.max_issuer_weight*.80)
    class_caps={a:max(0.0,c*.80) for a,c in profile.max_asset_class_weight.items()}
    equity_cap=min(.90,.25+.12*profile.risk_band)*.80
    class_caps[AssetClass.EQUITY]=min(class_caps.get(AssetClass.EQUITY,1.0),equity_cap)
    remaining=1.0
    ordered=sorted(eligible,key=lambda item:(-item[2],item[0]))
    while remaining>1e-9:
        active=[]
        for key,inst,score in ordered:
            icap=min(instrument_cap, issuer_cap-issuer_used[inst.issuer],
                     class_caps.get(inst.asset_class,1.0)-class_used[inst.asset_class])
            if icap>1e-9: active.append((key,inst,score,icap))
        if not active: break
        score_total=sum(x[2] for x in active)
        proposed={key:min(cap,remaining*score/score_total) for key,_,score,cap in active}
        allocated=sum(proposed.values())
        if allocated<=1e-12: break
        for key,inst,_,_ in active:
            amount=proposed[key]; weights[key]+=amount; issuer_used[inst.issuer]+=amount; class_used[inst.asset_class]+=amount
        remaining-=allocated
    return {key:weight for key,weight in weights.items() if weight>1e-9}
