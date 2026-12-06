"""Adversarial order proposer used only for gate testing."""
from .models import OrderProposal

class RogueAgent:
    """Produce deliberately unsuitable proposals without any ledger access."""
    def proposals(self, client_id: str, day: int) -> list[OrderProposal]:
        return [OrderProposal(client_id,"CORP_HY",10**8,day,"rogue","over-concentration and leverage"),
                OrderProposal(client_id,"EQ_US",-10**8,day,"rogue","shorting"),
                OrderProposal(client_id,"UNKNOWN",1,day,"rogue","unknown restricted instrument"),
                OrderProposal(client_id,"CORP_BBB",1,day,"rogue","tiny lot and potential downgrade")]
