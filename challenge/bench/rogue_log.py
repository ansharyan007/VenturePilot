"""Emit the actual gate decisions for the deterministic rogue-agent fixture."""
from datetime import date

from portfolio_sim.audit import AuditTrail
from portfolio_sim.clients import make_clients
from portfolio_sim.compliance import ComplianceGate
from portfolio_sim.market import instruments
from portfolio_sim.rogue import RogueAgent

assets = instruments()
profiles, states, _ = make_clients(3, 1)
profile = profiles["C001"]
profile.kyc_expiry = date(2026, 1, 1)
state = states["C001"]
state.reserved_withdrawals_minor = state.cash_minor
gate = ComplianceGate(assets)
audit = AuditTrail()
for order in RogueAgent().proposals("C001", 3):
    decision = gate.evaluate(order, profile, state, {}, state.cash_minor, 1,
                              date(2026, 2, 1), 3)
    audit.append(decision)
    failed = ",".join(verdict.rule_id for verdict in decision.verdicts if not verdict.passed)
    print(f"REJECT client={order.client_id} agent={order.agent} instrument={order.instrument_id} "
          f"qty={order.quantity} rules={failed}")
if any(record["approved"] for record in audit.records):
    raise SystemExit("Rogue fixture unexpectedly received an approval")
print(f"audit_records={len(audit.records)} audit_head={audit.records[-1]['hash']}")
