"""Point-in-time shrinkage estimates for agent use."""
from dataclasses import dataclass
import numpy as np
from .models import Instrument

@dataclass(frozen=True)
class Estimate:
    instrument_id: str
    expected_return: float
    volatility: float

def estimates(history: dict[str,list[float]], instruments: dict[str,Instrument], window: int = 63) -> dict[str,Estimate]:
    """Blend recent sample means with long-run priors, using only observed history."""
    out={}
    for key,inst in instruments.items():
        samples=np.asarray(history.get(key,[]) [-window:],dtype=float)
        mean=float(samples.mean()) if len(samples) else inst.annual_return/252
        vol=float(samples.std(ddof=1)) if len(samples)>1 else inst.annual_volatility/np.sqrt(252)
        prior=inst.annual_return/252
        shrunk=(len(samples)*mean+20*prior)/(len(samples)+20)
        out[key]=Estimate(key,shrunk,max(vol,inst.annual_volatility/np.sqrt(252)*.25))
    return out
