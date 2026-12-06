# Yubi Engineering Campus Challenge — Problem 5

**Candidate:** Aniket Raj · VIT Chennai · 23BAI1243

A deterministic Python simulator for 50 synthetic client portfolios over 504 trading days. Research, allocation, execution, and client-event modules propose actions; the deterministic Compliance Gate authorizes every trade before the ledger accepts it.

## Run locally

Requires Python 3.12. The repository pins runtime and test dependencies.

```sh
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
make run
```

`make run` runs seed 17 by default, writes `data/run.json` (including aggregate daily NAV) and `data/run.audit.jsonl`, and exits nonzero if the final verifier reports a breach or unsuitable trade. `make test` runs the invariant suite. `make bench` runs seeds 17, 29, 43, 71, and 101 and writes `data/benchmarks.json`. `PYTHON` can override the interpreter path for Make targets.

## Design

`market.py` simulates 11 instruments and four return regimes. `research.py` shrinks observed return estimates toward instrument priors. `allocation.py` proposes long-only, risk-adjusted weights with headroom under concentration caps. `execution.py` converts weights to integer lots. `compliance.py` checks KYC, mandate, exclusions, suitability, concentration, credit, duration, cash, liquidity, turnover, frequency, holding period, and lot rules. `ledger.py` accepts only an approved `GateDecision` for trades; client cashflows use a separate event path. `verification.py` independently checks account state daily. Drift remediation proposes sells through the same gate and retains unresolved issues for the final assertion. Decisions are recorded in an append-only SHA-256 hash chain.

## Measured result

On Python 3.12.13, NumPy 2.2.6, macOS 26.6.2 arm64, and 10 reported logical CPUs, `make bench` completed five 504-day, 50-client seeds. All five reported zero verifier breaches and zero unsuitable trades. Mean runtime was 44.59 seconds (range 42.92–48.10); mean per-client terminal NAV return was 7.17% (cross-seed population SD 5.96%). The model is synthetic and this return is not a forecast. The benchmark does not yet report baseline comparisons, Sharpe, tracking error, decision-latency percentiles, or a real process RSS measurement; `peak_memory_bytes` is Python traced allocation.

## Limits

Credit downgrade and liquidity-drought state is generated, but current instrument quality/liquidity changes are not consistently propagated to gate inputs or execution. The tests cover eight cases, including Hypothesis-generated order quantities, but do not prove safety for every profile and order sequence. Edge-event coverage is partial. Passive drift remediation is implemented but only the five recorded seeds are verified breach-free. The Dockerfile is present; Docker was unavailable in the verification environment, so a clean-container run was not verified.

See [the challenge submission](SUBMISSION.md) for the structured write-up.
