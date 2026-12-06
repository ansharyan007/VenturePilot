"""Render shareable PNG summaries from measured run, benchmark, and test output."""
import json
import os
import subprocess
from pathlib import Path
import tempfile

mpl_cache = Path(tempfile.gettempdir()) / "buildmyidea-matplotlib-cache"
mpl_cache.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(mpl_cache))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT.parent / "docs" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)

def save_text(title: str, lines: list[str], filename: str, size=(12, 5)) -> None:
    fig, axis = plt.subplots(figsize=size)
    fig.patch.set_facecolor("#0b1220")
    axis.set_facecolor("#0b1220")
    axis.axis("off")
    axis.text(.04, .92, title, color="#93c5fd", fontsize=15, weight="bold", va="top")
    axis.text(.04, .82, "\n".join(lines), color="#e2e8f0", fontsize=9.4,
              family="monospace", va="top", linespacing=1.5)
    fig.savefig(SHOTS / filename, dpi=140, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    with Image.open(SHOTS / filename) as image:
        image.save(SHOTS / filename, optimize=True)

run = json.loads((ROOT / "data" / "run.json").read_text())
save_text("make run · measured CLI result", [
    f"seed={run['seed']}  horizon={run['days']} trading days  clients={run['clients']}",
    f"FINAL PROOF: breaches={run['breaches']} unsuitable_trades={run['unsuitable_trades']}",
    f"proposals={run['proposals']}  approved={run['approved']}  rejected={run['rejected']}",
    f"runtime={run['runtime_seconds']:.2f}s  peak_traced_memory={run['peak_memory_bytes']:,} bytes",
    f"mean two-year client return={run['mean_return']:.2%}  cross-client SD={run['return_spread']:.2%}",
], "02-challenge-run-summary.png", (11, 3.5))

bench = json.loads((ROOT / "data" / "benchmarks.json").read_text())
lines = ["seed  breaches  approved  rejected  mean_return  runtime_s  peak_bytes"]
for row in bench["runs"]:
    lines.append(f"{row['seed']:>4}  {row['breaches']:>8}  {row['approved']:>8}  {row['rejected']:>8}  "
                 f"{row['mean_return']:>10.2%}  {row['runtime_seconds']:>9.2f}  {row['peak_memory_bytes']:>10,}")
lines += [f"mean runtime={bench['runtime_mean_seconds']:.2f}s · return mean={bench['mean_return_mean']:.2%} "
          f"· seed spread={bench['mean_return_stdev']:.2%}",
          f"Python {bench['environment']['python']} · NumPy {bench['environment']['numpy']} · "
          f"{bench['environment']['platform']} · {bench['environment']['cpu_count']} logical CPUs"]
save_text("make bench · five measured seeds", lines, "03-challenge-benchmark.png", (12, 4.5))

rogue = subprocess.run([str(ROOT / ".venv" / "bin" / "python"), "bench/rogue_log.py"],
                       cwd=ROOT, check=True, text=True, capture_output=True)
save_text("Rogue agent · Compliance Gate decisions", rogue.stdout.rstrip().splitlines(),
          "04-gate-rogue-log.png", (12, 4.3))

tests = subprocess.run(["make", "test"], cwd=ROOT, check=True, text=True, capture_output=True)
save_text("make test · actual test-suite output", tests.stdout.rstrip().splitlines(),
          "06-challenge-tests.png", (10, 3.2))
print("Rendered run summary, benchmark, rogue gate log, and pytest output from actual artifacts.")
