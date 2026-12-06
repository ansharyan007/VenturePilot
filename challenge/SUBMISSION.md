Problem 5 – Autonomous Portfolio Management System | Aniket Raj | VIT Chennai | 23BAI1243 | Repo URL: [add URL] | Target Commit SHA: [add SHA]

## 1. Problem Definition

Manage 50 heterogeneous synthetic accounts for 504 trading days while applying suitability and operational rules before every trade reaches the ledger. The seeded market is illustrative engineering data, not a live investment model.

## 2. Solution Approach with use case

The user creates a Python 3.12 environment, installs exact pins, and runs `make run`. Each day applies dated client events, advances prices, estimates returns from past observations, builds targets, and submits proposed orders. The deterministic gate approves or rejects each order and records rule verdicts; only an approved decision can be passed to the trade ledger. Drift sells are proposed through the same gate.

## 3. User Interface Design

The CLI prints invariant counters and writes JSON summary/NAV and JSONL audit files. The audit is a SHA-256 hash chain. There is no dashboard.

## 4. System Architecture & Technical Approach

Market, clients, research, allocation, risk metrics, execution, compliance, verification, ledger, audit, orchestration, and CLI have separate modules. Allocation distributes risk-adjusted scores under instrument, issuer, and asset-class caps, retaining unused weight as cash. The gate evaluates the projected portfolio using stable rule IDs. Money uses integer minor units and rounded position values. Synthetic fees are 0.1% of notional.

## 5. Invariants, Concurrency & Edge Conditions

One thread processes each day, avoiding concurrent account writes. Trade writes require a gate decision; the independent verifier runs after trading and client events. Eight tests cover generated quantities, KYC rejection, rogue orders, ledger arithmetic and approval boundary, determinism, verifier detection, and a tighter-limit case. Five benchmark seeds completed with zero verifier breaches and zero unsuitable trades. Exhaustive generated-profile/order-sequence proofs and several requested edge cases remain incomplete. KYC is checked for new trades; existing holdings are not a KYC breach by themselves. The simulator does not fully propagate credit downgrades or liquidity droughts into gate inputs.

## 6. Empirical Benchmarks & Performance Metrics

Measured on Python 3.12.13, NumPy 2.2.6, macOS 26.6.2 arm64, 10 reported logical CPUs; 504 days, 50 clients, seeds 17/29/43/71/101, 0.1% fee. Breaches and unsuitable trades were 0 for each seed. Proposals ranged 18,838–22,026; approvals 16,032–19,117; rejections 2,427–2,909. Runtime ranged 42.92–48.10 seconds (mean 44.59); Python traced peak allocation ranged 212,307,228–248,045,274 bytes. Mean client terminal NAV return across seeds was 7.17%, population SD 5.96%, range 1.26%–18.36%. No buy-and-hold or equal-weight baseline, Sharpe, tracking error, turnover/cost summary, or gate latency percentiles are currently reported. Synthetic returns are not forecasts.

## 7. Trade-Off Analysis & Scalability Limits

At 10x clients/orders, repeated Python gate predicates and per-decision JSON hashing/serialization are likely bottlenecks. Profile first; possible remedies are client sharding, batched marking with NumPy, and ordered asynchronous audit serialization. Docker verification was unavailable in the implementation environment; the Dockerfile has not been clean-container tested.

## 8. AI Assistance Audit Log

OpenAI Codex assisted with code and documentation drafting. Available git history did not establish a real AI-introduced bug and fix. Candidate must add a firsthand incident before submission; none is invented here.
