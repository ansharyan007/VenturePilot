"""Append-only deterministic audit log."""
from hashlib import sha256
import json
from .models import GateDecision

class AuditTrail:
    """Append gate records in stable order, with a tamper-evident hash chain."""
    def __init__(self) -> None:
        self.records: list[dict[str, object]] = []
        self._head = "0" * 64

    def append(self, decision: GateDecision) -> None:
        order = decision.order
        payload = {"approved": decision.approved,
                   "order": {"client_id":order.client_id,"instrument_id":order.instrument_id,
                             "quantity":order.quantity,"day":order.day,"agent":order.agent,"rationale":order.rationale},
                   "verdicts": [{"rule_id":v.rule_id,"passed":v.passed,"reason":v.reason,"inputs":v.inputs} for v in decision.verdicts],
                   "previous": self._head}
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        self._head = sha256(raw.encode()).hexdigest()
        self.records.append({**payload, "hash": self._head})

    def bytes(self) -> bytes:
        return ("\n".join(json.dumps(r, sort_keys=True, separators=(",", ":"), default=str)
                          for r in self.records) + ("\n" if self.records else "")).encode()
