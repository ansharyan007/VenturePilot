from portfolio_sim.ledger import Ledger
from portfolio_sim.market import instruments
from datetime import date
import pytest
from portfolio_sim.compliance import ComplianceGate
from portfolio_sim.clients import make_clients
from portfolio_sim.models import OrderProposal

def test_double_entry_position_value_reconciles():
    assets=instruments(); ledger=Ledger(assets); ledger.open_account('C001',1_000_000); initial=ledger.nav('C001')
    profiles,states,_=make_clients(6,1); profile=profiles['C001']; profile.kyc_expiry=date(2029,1,1)
    state=states['C001']; order=OrderProposal('C001','LIQ_GOV',10,0)
    decision=ComplianceGate(assets).evaluate(order,profile,state,{},1_000_000,1_000_000,date(2026,1,1),0)
    assert decision.approved
    with pytest.raises(PermissionError): ledger.apply_order(OrderProposal('x','LIQ_GOV',10,0))
    ledger.apply_order(decision)
    assert ledger.reconcile('C001') and ledger.nav('C001') < initial
