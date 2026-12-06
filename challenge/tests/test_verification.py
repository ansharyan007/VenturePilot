from datetime import date
from portfolio_sim.clients import make_clients
from portfolio_sim.market import instruments
from portfolio_sim.models import AssetClass
from portfolio_sim.verification import PostTradeVerifier

def test_verifier_finds_suitability_and_concentration_breaches():
    assets=instruments(); profiles,states,_=make_clients(18,1); p=profiles['C001']; s=states['C001']
    p.risk_band=1; p.max_instrument_weight=.10
    s.quantities={'EQ_US':20}
    found=PostTradeVerifier(assets).verify(p,s,0,200_000,date(2026,1,1))
    assert 'SUIT-001' in found and 'CONC-002' in found

def test_expired_kyc_is_order_rule_not_existing_holding_breach():
    assets=instruments(); profiles,states,_=make_clients(19,1); p=profiles['C001']; p.kyc_expiry=date(2020,1,1)
    assert 'KYC-001' not in PostTradeVerifier(assets).verify(p,states['C001'],states['C001'].cash_minor,states['C001'].cash_minor,date(2026,1,1))
