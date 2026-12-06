from portfolio_sim.orchestration import Simulation

def test_same_seed_same_audit_and_nav():
    a=Simulation(42,25,5); b=Simulation(42,25,5); sa=a.run(); sb=b.run()
    assert a.audit.bytes()==b.audit.bytes()
    assert sa['mean_return']==sb['mean_return']
