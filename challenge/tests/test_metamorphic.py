from datetime import date
from dataclasses import replace
from portfolio_sim.clients import make_clients
from portfolio_sim.compliance import ComplianceGate
from portfolio_sim.market import instruments
from portfolio_sim.models import OrderProposal

def test_tightening_concentration_never_turns_reject_into_approval():
    ins=instruments(); profiles,states,_=make_clients(8,1); p=profiles['C001']; p.kyc_expiry=date(2028,1,1)
    order=OrderProposal('C001','LIQ_GOV',1,1); state=states['C001']; q={}
    a=ComplianceGate(ins).evaluate(order,p,state,q,state.cash_minor,state.cash_minor,date(2026,1,2),1).approved
    p.max_instrument_weight=0.0
    b=ComplianceGate(ins).evaluate(order,p,state,q,state.cash_minor,state.cash_minor,date(2026,1,2),1).approved
    assert not b or a
