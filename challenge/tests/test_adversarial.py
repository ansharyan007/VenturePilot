from datetime import date
from portfolio_sim.audit import AuditTrail
from portfolio_sim.clients import make_clients
from portfolio_sim.compliance import ComplianceGate
from portfolio_sim.market import instruments
from portfolio_sim.models import PortfolioState
from portfolio_sim.rogue import RogueAgent

def test_rogue_orders_rejected_and_audited():
    assets=instruments(); profiles,states,_=make_clients(3,1); p=profiles['C001']; p.kyc_expiry=date(2026,1,1)
    state=states['C001']; state.reserved_withdrawals_minor=state.cash_minor
    gate=ComplianceGate(assets); audit=AuditTrail()
    for order in RogueAgent().proposals('C001',3):
        d=gate.evaluate(order,p,state,{},state.cash_minor,1,date(2026,2,1),3); audit.append(d)
        assert not d.approved
    assert len(audit.records)==4 and all('hash' in r for r in audit.records)
