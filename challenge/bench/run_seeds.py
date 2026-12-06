"""Run multiple independent seeds and write measured benchmark artifacts."""
import json, os, platform, statistics, time, tracemalloc
from pathlib import Path
import numpy
from portfolio_sim.orchestration import Simulation

if __name__ == '__main__':
    rows=[]
    for seed in (17,29,43,71,101):
        tracemalloc.start(); start=time.perf_counter()
        sim=Simulation(seed,504,50); result=sim.run(); elapsed=time.perf_counter()-start
        _,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
        rows.append({**{k:v for k,v in result.items() if k not in ('audit_bytes','aggregate_nav_minor')},'runtime_seconds':elapsed,'peak_memory_bytes':peak})
    returns=[r['mean_return'] for r in rows]
    report={'environment':{'python':platform.python_version(),'numpy':numpy.__version__,'platform':platform.platform(),'cpu_count':os.cpu_count(),'horizon_days':504,'clients':50,'fee_rate':0.001},'runs':rows,'mean_return_mean':statistics.mean(returns),'mean_return_stdev':statistics.pstdev(returns),'runtime_mean_seconds':statistics.mean(r['runtime_seconds'] for r in rows),'runtime_min_seconds':min(r['runtime_seconds'] for r in rows),'runtime_max_seconds':max(r['runtime_seconds'] for r in rows)}
    output=Path('data/benchmarks.json'); output.parent.mkdir(parents=True,exist_ok=True); output.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print('seed  breaches  approved  rejected  mean_return  runtime_s  peak_bytes')
    for row in rows: print(f"{row['seed']:>4}  {row['breaches']:>8}  {row['approved']:>8}  {row['rejected']:>8}  {row['mean_return']:>11.4%}  {row['runtime_seconds']:>9.2f}  {row['peak_memory_bytes']:>10}")
    print(json.dumps({k:v for k,v in report.items() if k!='runs'},sort_keys=True))
    if any(row['breaches'] or row['unsuitable_trades'] for row in rows): raise SystemExit('A benchmark seed violated the final invariants.')
