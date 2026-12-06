"""Portfolio risk estimates from point-in-time return observations."""
import numpy as np

def risk_summary(returns: list[float], navs: list[int]) -> dict[str,float]:
    """Compute historical VaR, CVaR, and drawdown from observed daily series."""
    r=np.asarray(returns,dtype=float)
    if not len(r): return {"var95":0.0,"cvar95":0.0,"max_drawdown":0.0}
    q=float(np.quantile(r,.05)); tail=r[r<=q]
    peak=np.maximum.accumulate(np.asarray(navs,dtype=float))
    dd=(peak-np.asarray(navs,dtype=float))/np.maximum(peak,1)
    return {"var95":-q,"cvar95":-float(tail.mean()) if len(tail) else -q,"max_drawdown":float(dd.max(initial=0))}
