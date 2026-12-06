from datetime import date
from hypothesis import given, strategies as st
from portfolio_sim.clients import make_clients
from portfolio_sim.compliance import ComplianceGate
from portfolio_sim.market import instruments
from portfolio_sim.models import OrderProposal

@given(risk=st.integers(1,5), qty=st.integers(-100,100), cash=st.integers(0,10_000_000))
def test_gate_never_approves_short_or_negative_cash(risk,qty,cash):
    assets=instruments(); profiles,states,_=make_clients(9,1); p=profiles['C001']; p.risk_band=risk; p.kyc_expiry=date(2028,1,1); p.kyc_valid=True
    state=states['C001']; state.cash_minor=cash
    gate=ComplianceGate(assets); order=OrderProposal('C001','EQ_US',qty,1)
    decision=gate.evaluate(order,p,state,{},cash,max(1,cash),date(2026,1,2),1)
    if decision.approved:
        assert qty>0 and cash>=qty*assets['EQ_US'].price_minor

def test_expired_kyc_rejected_and_logged():
    assets=instruments(); profiles,states,_=make_clients(1,1); p=profiles['C001']; p.kyc_expiry=date(2026,1,1)
    d=ComplianceGate(assets).evaluate(OrderProposal('C001','LIQ_GOV',1,1),p,states['C001'],{},10**9,10**9,date(2026,1,2),1)
    assert not d.approved and any(v.rule_id=='KYC-001' and not v.passed for v in d.verdicts)
