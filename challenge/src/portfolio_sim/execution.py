"""Execution proposal agent; all orders are proposals until gated."""
from .models import Instrument, OrderProposal

def proposals(client_id: str, day: int, weights: dict[str,float], quantities: dict[str,int],
              cash_minor: int, nav_minor: int, instruments: dict[str,Instrument],
              agent: str = "rebalance") -> list[OrderProposal]:
    """Convert target weights into rounded lot-size order proposals."""
    result=[]
    for key,w in sorted(weights.items()):
        inst=instruments[key]; current=quantities.get(key,0)
        desired=int(nav_minor*w//inst.price_minor); lot=max(1,inst.lot_size)
        desired=(desired//lot)*lot; delta=desired-current
        if delta: result.append(OrderProposal(client_id,key,delta,day,agent,"target-weight rebalance"))
    return result
