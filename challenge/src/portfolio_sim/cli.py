"""Command-line entry point for reproducible portfolio simulations."""
import argparse
import json
import time
import tracemalloc
from .orchestration import Simulation

def main() -> None:
    parser=argparse.ArgumentParser(description="Run deterministic portfolio challenge simulation")
    parser.add_argument("--seed",type=int,default=17); parser.add_argument("--days",type=int,default=504); parser.add_argument("--clients",type=int,default=50)
    parser.add_argument("--out",default="data/run.json")
    args=parser.parse_args(); tracemalloc.start(); start=time.perf_counter()
    sim=Simulation(args.seed,args.days,args.clients); summary=sim.run(); elapsed=time.perf_counter()-start
    _,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
    summary.update({"runtime_seconds":round(elapsed,6),"peak_memory_bytes":peak})
    printable={k:v for k,v in summary.items() if k not in ("audit_bytes","aggregate_nav_minor")}
    printable["aggregate_nav_observations"]=len(summary["aggregate_nav_minor"])
    print("FINAL PROOF: breaches={breaches} unsuitable_trades={unsuitable_trades}".format(**summary))
    print(json.dumps(printable,sort_keys=True,indent=2))
    with open(args.out,"w",encoding="utf-8") as f: json.dump({k:v for k,v in summary.items() if k!="audit_bytes"},f,sort_keys=True,indent=2)
    with open(args.out.replace(".json",".audit.jsonl"),"wb") as f:f.write(sim.audit.bytes())
    assert summary["breaches"]==0 and summary["unsuitable_trades"]==0

if __name__ == "__main__":
    main()
