"""Seeded deterministic regime-switching market generator."""
from __future__ import annotations
import numpy as np
from .models import AssetClass, Instrument

ASSET_SPECS = (
 ("EQ_US","US Equity Index",AssetClass.EQUITY, 0.085,0.19,0,0),
 ("EQ_INTL","Global Equity Index",AssetClass.EQUITY,0.075,0.21,0,0),
 ("EQ_SMALL","Small Cap Index",AssetClass.EQUITY,0.095,0.25,0,0),
 ("GOV_SHORT","Treasury Short",AssetClass.GOV_BOND,0.035,0.025,1,2),
 ("GOV_LONG","Treasury Long",AssetClass.GOV_BOND,0.042,0.09,1,12),
 ("CORP_A","A Corporate Bond",AssetClass.CORP_BOND,0.052,0.055,3,5),
 ("CORP_BBB","BBB Corporate Bond",AssetClass.CORP_BOND,0.061,0.08,4,6),
 ("CORP_HY","High Yield Bond",AssetClass.CORP_BOND,0.078,0.14,6,4),
 ("LIQ_GOV","Government Liquid Fund",AssetClass.LIQUID,0.031,0.008,1,0),
 ("LIQ_CORP","Corporate Liquid Fund",AssetClass.LIQUID,0.039,0.02,3,0),
 ("GOLD","Gold",AssetClass.GOLD,0.055,0.16,0,0),
)

def instruments() -> dict[str, Instrument]:
    """Build a heterogeneous, explicit instrument universe."""
    return {s[0]: Instrument(s[0],s[1],s[2],10_000,*s[3:5],rating=s[5],duration=s[6],lot_size=1,liquidity=.9 if s[2] != AssetClass.CORP_BOND else .55) for s in ASSET_SPECS}

class MarketSimulator:
    """Generate reproducible returns with correlated regimes and credit/liquidity stress."""
    def __init__(self, seed: int, instruments_by_id: dict[str,Instrument]) -> None:
        self.seed=seed; self.rng=np.random.default_rng(seed); self.ids=list(instruments_by_id)
        self.instruments=instruments_by_id
        self.prices={k:v.price_minor for k,v in instruments_by_id.items()}
        self.regime=0; self.last_returns={}; self.rating={k:v.rating for k,v in instruments_by_id.items()}
        self.liquidity={k:v.liquidity for k,v in instruments_by_id.items()}

    def step(self, day: int) -> tuple[dict[str,float],str]:
        """Advance one day and return point-in-time simple returns and regime label."""
        if day and day % 63 == 0: self.regime=int(self.rng.choice(4,p=[.58,.20,.12,.10]))
        labels=("calm","volatile","crash","rate_shock"); regime=labels[self.regime]
        n=len(self.ids); common=float(self.rng.normal())
        scale=(.65,1.6,2.8,1.25)[self.regime]
        result={}
        for k in self.ids:
            inst=self.instruments[k]; eps=float(self.rng.normal())
            corr=.55 if inst.asset_class==AssetClass.EQUITY else .18
            drift=inst.annual_return/252
            if self.regime==2 and inst.asset_class==AssetClass.EQUITY: drift-=.0022
            if self.regime==3 and inst.duration>0: drift-=.00015*inst.duration
            ret=drift + inst.annual_volatility/np.sqrt(252)*scale*(corr*common+(1-corr**2)**.5*eps)
            result[k]=float(np.clip(ret,-.30,.30))
            self.prices[k]=max(1,int(round(self.prices[k]*(1+result[k]))))
        self.last_returns=result
        if self.regime==2 and day % 31==0:
            key="CORP_BBB"; self.rating[key]=min(7,self.rating[key]+1)
        if self.regime in (1,2):
            for k in self.ids:
                if self.instruments[k].asset_class==AssetClass.CORP_BOND:self.liquidity[k]=max(.05,self.liquidity[k]*.95)
        return result,regime
