"""Plot aggregate NAV and peak-to-trough drawdown from a real CLI run."""
import json
import os
from pathlib import Path
import tempfile

mpl_cache = Path(tempfile.gettempdir()) / "buildmyidea-matplotlib-cache"
mpl_cache.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(mpl_cache))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

source = Path("data/run.json")
target = Path("../docs/screenshots/05-nav-drawdown.png")
run = json.loads(source.read_text())
nav = np.asarray(run["aggregate_nav_minor"], dtype=np.float64)
if len(nav) != run["days"] or not len(nav):
    raise SystemExit("run.json does not contain the complete aggregate NAV series")
peak = np.maximum.accumulate(nav)
drawdown = (nav - peak) / np.maximum(peak, 1)

fig, (nav_axis, drawdown_axis) = plt.subplots(2, 1, figsize=(11, 7), sharex=True,
                                                gridspec_kw={"height_ratios": [2, 1]})
fig.suptitle(f"Seed {run['seed']} · {run['clients']} clients · {run['days']} trading days", fontsize=13)
nav_axis.plot(np.arange(1, len(nav) + 1), nav / 100_000_000, color="#2563eb", linewidth=1.8)
nav_axis.set_ylabel("Aggregate NAV (100M minor units)")
nav_axis.grid(alpha=.25)
drawdown_axis.fill_between(np.arange(1, len(drawdown) + 1), drawdown * 100, 0,
                           color="#dc2626", alpha=.24)
drawdown_axis.plot(np.arange(1, len(drawdown) + 1), drawdown * 100,
                   color="#b91c1c", linewidth=1.2)
drawdown_axis.set_ylabel("Drawdown (%)")
drawdown_axis.set_xlabel("Trading day")
drawdown_axis.grid(alpha=.25)
fig.text(.01, .01, f"Source: {source} · max drawdown {drawdown.min():.2%}", fontsize=8, color="#475569")
fig.tight_layout(rect=(0, .03, 1, .95))
target.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(target, dpi=150, bbox_inches="tight")
plt.close(fig)
with Image.open(target) as image:
    image.save(target, optimize=True)
print(f"Wrote {target} from {source}; observations={len(nav)}, max_drawdown={drawdown.min():.6f}")
