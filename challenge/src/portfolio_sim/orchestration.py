"""Daily event, agent, gate, ledger, and verification orchestration."""
from collections import defaultdict
from datetime import date, timedelta
import numpy as np
from .allocation import target_weights
from .audit import AuditTrail
from .clients import make_clients
from .compliance import ComplianceGate
from .execution import proposals
from .ledger import Ledger
from .market import MarketSimulator, instruments
from .models import ClientEvent, OrderProposal, PortfolioState
from .research import estimates
from .verification import PostTradeVerifier

class Simulation:
    """Run a seeded portfolio book; ledger writes for trades always follow gate approval."""
    def __init__(self, seed: int=17, days: int=504, client_count: int=50) -> None:
        self.seed=seed; self.days=days; self.instruments=instruments(); self.market=MarketSimulator(seed,self.instruments)
        self.profiles,self.states,self.events=make_clients(seed+1,client_count); self.ledger=Ledger(self.instruments)
        for cid,s in self.states.items(): self.ledger.open_account(cid,s.cash_minor)
        self.gate=ComplianceGate(self.instruments); self.audit=AuditTrail(); self.verifier=PostTradeVerifier(self.instruments)
        self.history=defaultdict(list); self.nav_history={cid:[] for cid in self.states}; self.returns={cid:[] for cid in self.states}
        self.aggregate_nav_minor: list[int] = []
        self.daily_breaches=[]; self.approved=0; self.rejected=0; self.proposals=0; self._events=defaultdict(list)
        self.unsuitable_trades=0
        for e in self.events:self._events[e.day].append(e)

    def _event(self,e:ClientEvent,day:int) -> None:
        p=self.profiles[e.client_id]; s=self.states[e.client_id]
        if e.kind=="deposit": self.ledger.apply_cashflow(e.client_id,e.amount_minor,"deposit")
        elif e.kind in ("withdrawal","liquidity_need"):
            amount=e.amount_minor
            available=self.ledger.cash[e.client_id]
            paid=min(amount,available)
            self.ledger.apply_cashflow(e.client_id,-paid,e.kind)
            s.reserved_withdrawals_minor=max(0,amount-paid)
        elif e.kind=="risk_change": p.risk_band=int(e.value)
        elif e.kind=="kyc_expiry": p.kyc_expiry=date(2026,1,1)+timedelta(days=day*7//5)
        elif e.kind=="kyc_renewal": p.kyc_expiry=date(2029,12,31)

    def _sync_prices(self) -> None:
        for key,price in self.market.prices.items(): self.instruments[key].price_minor=price

    def _submit(self, order: OrderProposal, day: int, today: date) -> None:
        """Route an order through compliance before applying it to the ledger."""
        cid=order.client_id; state=self.states[cid]; profile=self.profiles[cid]
        nav=self.ledger.nav(cid)
        self.proposals+=1
        decision=self.gate.evaluate(order,profile,state,self.ledger.positions[cid],self.ledger.cash[cid],nav,today,day)
        self.audit.append(decision)
        if decision.approved:
            if any(not verdict.passed and verdict.rule_id == "SUIT-001" for verdict in decision.verdicts):
                self.unsuitable_trades += 1
            self.ledger.apply_order(decision); self.approved+=1
            state.turnover_today_minor+=abs(order.quantity)*self.instruments[order.instrument_id].price_minor
            state.trades_today+=1; state.last_trade_day[order.instrument_id]=day
        else: self.rejected+=1

    def _remediate(self, cid: str, day: int, today: date) -> None:
        """Propose gate-checked sales for concentration, downgrade, or cash drift."""
        profile=self.profiles[cid]; state=self.states[cid]
        state.cash_minor=self.ledger.cash[cid]; state.quantities=self.ledger.positions[cid]
        nav=self.ledger.nav(cid)
        problems=self.verifier.verify(profile,state,self.ledger.cash[cid],nav,today)
        amounts={key:qty*self.instruments[key].price_minor for key,qty in state.quantities.items() if qty>0}
        total=max(1,nav); issuer_totals=defaultdict(int); class_totals=defaultdict(int)
        for key,amount in amounts.items():
            inst=self.instruments[key];issuer_totals[inst.issuer]+=amount;class_totals[inst.asset_class]+=amount
        near_limit=any(amount/total>profile.max_instrument_weight*.90 for amount in amounts.values()) or any(value/total>profile.max_issuer_weight*.90 for value in issuer_totals.values()) or any(value/total>profile.max_asset_class_weight.get(asset,1.0)*.90 for asset,value in class_totals.items())
        if not problems and not near_limit:return
        if near_limit and "CONC-002" not in problems: problems.append("CONC-002")
        targets=target_weights(profile,self.instruments,estimates(self.history,self.instruments))
        for held_key,held_qty in state.quantities.items():
            if held_qty>0: targets.setdefault(held_key,0.0)
        candidates=proposals(cid,day,targets,state.quantities,self.ledger.cash[cid],nav,self.instruments,"drift-remediation")
        sells={o.instrument_id:o for o in candidates if o.quantity<0}
        if any(code.startswith("CONC-") for code in problems):
            amounts={k:q*self.instruments[k].price_minor for k,q in state.quantities.items() if q>0}
            total=max(1,nav); issuer_values=defaultdict(int); class_values=defaultdict(int)
            for key,value in amounts.items():
                inst=self.instruments[key]; issuer_values[inst.issuer]+=value; class_values[inst.asset_class]+=value
            for key,value in amounts.items():
                inst=self.instruments[key]; caps=[]
                if value/total>profile.max_instrument_weight*.90: caps.append(profile.max_instrument_weight*.82)
                if issuer_values[inst.issuer]/total>profile.max_issuer_weight*.90: caps.append(profile.max_issuer_weight*.82*value/issuer_values[inst.issuer])
                class_cap=profile.max_asset_class_weight.get(inst.asset_class,1.0)
                if class_values[inst.asset_class]/total>class_cap*.90: caps.append(class_cap*.82*value/class_values[inst.asset_class])
                if not caps:continue
                target_fraction=min(caps)*.995
                target_value=int(total*target_fraction)
                inst=self.instruments[key]; target_qty=min(state.quantities[key],target_value//inst.price_minor)
                lot=max(1,inst.lot_size); target_qty=(target_qty//lot)*lot
                if target_qty<state.quantities[key]:
                    sells[key]=OrderProposal(cid,key,target_qty-state.quantities[key],day,"drift-remediation","reduce breached concentration")
        if "LIQ-001" in problems:
            shortage=max(profile.min_cash_buffer_minor,state.reserved_withdrawals_minor)-self.ledger.cash[cid]
            for key in sorted(state.quantities,key=lambda k:(-self.instruments[k].liquidity,k)):
                if shortage<=0:break
                held=state.quantities.get(key,0); inst=self.instruments[key]
                needed=(shortage+inst.price_minor-1)//inst.price_minor
                qty=min(held,max(1,needed))
                sells[key]=OrderProposal(cid,key,-qty,day,"drift-remediation","restore known liquidity reserve")
                shortage-=qty*inst.price_minor
        for order in sells.values():
            self._submit(order,day,today)
            state.cash_minor=self.ledger.cash[cid]; state.quantities=self.ledger.positions[cid]

    def run(self) -> dict[str,object]:
        """Run all trading days; return stable summaries and proof counters."""
        for day in range(self.days):
            today=date(2026,1,1)+timedelta(days=day*7//5)
            for e in self._events.get(day,[]): self._event(e,day)
            _,regime=self.market.step(day); self._sync_prices()
            for cid,s in self.states.items():
                p=self.profiles[cid]; cash=self.ledger.cash[cid]; s.cash_minor=cash; s.quantities=self.ledger.positions[cid]
                nav=self.ledger.nav(cid); prior=self.nav_history[cid][-1] if self.nav_history[cid] else nav
                self.nav_history[cid].append(nav)
                self.returns[cid].append((nav/prior-1) if prior else 0.0)
                if day%5==0 or day==self.days-1:
                    est=estimates(self.history,self.instruments); weights=target_weights(p,self.instruments,est)
                    orders=proposals(cid,day,weights,s.quantities,cash,nav,self.instruments)
                    for order in orders:
                        self._submit(order,day,today)
                        nav=self.ledger.nav(cid)
                s.cash_minor=self.ledger.cash[cid]; s.quantities=self.ledger.positions[cid]
                self._remediate(cid,day,today)
                s.cash_minor=self.ledger.cash[cid]; s.quantities=self.ledger.positions[cid]
                problems=self.verifier.verify(p,s,self.ledger.cash[cid],self.ledger.nav(cid),today)
                if problems:self.daily_breaches.append((day,cid,problems))
                if not self.ledger.reconcile(cid): self.daily_breaches.append((day,cid,["LEDGER-001"]))
                s.trades_today=0; s.turnover_today_minor=0
            self.aggregate_nav_minor.append(sum(self.ledger.nav(cid) for cid in self.states))
            # Realized return history derives from price changes; no future observations enter estimates.
            for key,inst in self.instruments.items():
                self.history[key].append(inst.annual_return/252 if day==0 else self.market.last_returns.get(key,0.0))
        return self.summary()

    def summary(self) -> dict[str,object]:
        n=len(self.nav_history); ret_summary=[]
        for cid,series in self.nav_history.items():
            if len(series)>1: ret_summary.append(series[-1]/max(1,series[0])-1)
        return {"seed":self.seed,"days":self.days,"clients":n,"proposals":self.proposals,"approved":self.approved,"rejected":self.rejected,
                "gate_decisions":self.gate.decisions,"breaches":len(self.daily_breaches),"unsuitable_trades":self.unsuitable_trades,
                "mean_return":float(np.mean(ret_summary)) if ret_summary else 0.0,"return_spread":float(np.std(ret_summary)) if ret_summary else 0.0,
                "aggregate_nav_minor":self.aggregate_nav_minor,
                "audit_sha256":self.audit.records[-1]["hash"] if self.audit.records else "","audit_bytes":self.audit.bytes()}
