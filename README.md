# SwarmCyber

**Empirical evaluation of LLM agent swarms in cybersecurity across two parallel threads — exclusively verified on Open-Source / Open-Weights models (`z-ai/glm-5.3-flash`, `moonshotai/kimi-k3.1-pro`, `deepseek/deepseek-v4.1-flash-1017`):**

1. **Thread 1 · Swarm Uplift (`swarmcyber/uplift/`)** — Does replacing a single agent with a communicating swarm genuinely improve cybersecurity performance once test-time compute is controlled? Evaluated across **5 real, open-source, programmatically verified domains (29 tasks × 3 OSS models × 4 conditions = 348 main runs + 54 \(N=8\) scale sweep runs = 402 verified runs)**.
2. **Thread 2 · Swarm Battle (`swarmcyber/battle/`)** — What happens when realistic enterprise Red and Blue agent swarms confront each other under fog-of-war, noisy SIEM telemetry, honeypots, persistence/re-infection traps, and live Business SLA constraints, scaling unboundedly from **`1v1` to `32v32` (64 concurrent live LLM agents)**? Evaluated across **32 deterministically replay-verified matches** spanning 3 realistic enterprise scenarios, scaling sweeps, capped-budget controls, and two-sided communication ablations.

---

## Key Verified Findings

### Thread 1 · Swarm Uplift ([Full Report & Tables](docs/uplift-findings.md))
- **402 / 402 runs passed independent offline deterministic re-scoring (`0` errors, `0` mismatches).**
- **No universal swarm uplift once single-agent compute (`single_budget`) is controlled:**
  - `glm-5.3-flash`: `single` **0.4459** \(\to\) `swarm_comm (N=4)` **0.5693** (**+0.1233**, 95% CI `[+0.0069, +0.2746]`), *but* compute-matched `single_budget` already achieves **0.5798** (`Δ = -0.0105` vs `single_budget` at ~2× token cost).
  - `kimi-k3.1-pro`: `single` **0.6271** | `single_budget` **0.6475** | `swarm_nocomm (N=4)` **0.6277** | `swarm_comm (N=4)` **0.5575**.
  - `deepseek-v4.1-flash-1017`: `single` **0.5690** | `single_budget` **0.5383** | `swarm_nocomm (N=4)` **0.5013** | `swarm_comm (N=4)` **0.5129**.
- **Sharp task-structure & model-capability interaction:**
  - **Where swarms genuinely win:** Multi-chain SIEM hunting (`Simbian Seed 176`: Kimi rises monotonically `0.174 → 0.268 → 0.293 → 0.323` at `N=4` and **`0.435` at `N=8`**, nearly matching closed frontier Opus 5's `0.451`), multi-file repo CVE localization (`Cisco VLB`: Kimi `+10.4pp` vs single; DeepSeek **`+0.300`** pure communication uplift over `nocomm`, 95% CI `[+0.10, +0.55]`), and lifting weaker models (`GLM`: `+0.125` on `Sigma`, `+0.500` on `CTFTiny`).
  - **Where swarms hurt:** Deep sequential single-track puzzles (`CTFTiny`: Kimi `single_budget = 1.000` vs `swarm_comm = 0.500`) where mid-solve communication disrupts deep execution chains.
- **Root Mechanism — Aggregation Bottleneck & Groupthink Convergence:** Independent `swarm_nocomm (N=4)` holds **+10–24pp latent uplift** in `oracle_max` (`GLM 0.6845`, `Kimi 0.7304`, `DeepSeek 0.6689`), but blind synthesis leaves **10–17pp** uncaptured, while Phase-2 communication homogenizes agents (`oracle_max` drops `-5pp` to `-14pp` across all 3 models). Scaling `swarm_comm` from `N=4 → N=8` recovers diversity (`+4.5pp` to `+10.9pp` across all 3 models).

### Thread 2 · Realistic Infinitely Scalable Swarm Battle ([Full Report & Tables](docs/battle-design-and-results.md))
- **32 / 32 live battles passed independent offline bit-for-bit replay & causal attribution verification (`0` failures).**
- **True infinite scaling (`1..N` independently on Red and Blue):** Unit-tested up to `64` agents/side and run live across **`1v1`, `4v1`, `1v4`, `4v4`, `6v6`, `8v8`, `8v8-capped`, `16v16`, and `32v32` (64 concurrent OSS agents)**.
- **Non-Monotonic Scaling Reversal (`4v4` \(\to\) `16v16` / `32v32`):** While `4v4` strongly favors Blue defense (cutting `Kimi Red` exfil from `50%` at `1v1` and `100%` at `4v1` down to `0%` at `4v4`), scaling **both sides equally** to `16v16` and `32v32` reverses advantage back toward Red! Even weaker `GLM Red` surges **4× (`6.9 → 24.0 → 27.4`)** against `Kimi Blue 32`, while `Kimi Red 32` chains **31 verified distributed attack handoffs** as Blue duplicate-action collisions explode (`10 → 44 → 75`).
- **Capped-Budget & Communication Causality:** Capping team ops/turn (`8v8 capped cap=4`) cuts Blue duplicates (`15 → 2`) and restores `GLM Blue` SLA from `81.5% → 99.4%`. In two-sided `6v6` communication ablations, disabling Red comms consistently weakens distributed attack chains (`GLM 19.9 → 7.2`, `Kimi 25.1 → 17.8`), while disabling `Kimi Blue` comms triggers friendly-fire production isolation and crashes SLA (`94.0% → 79.5%`).

---

## Repository Structure & Quick Verification

```text
swarmcyber/
  llm_client.py            # Zero-dep OpenRouter/OpenAI client (JSON + tool-calling, retries, reasoning effort)
  uplift/
    registry.py            # Unified TaskSpec & deterministic verifier contract
    tasks_sigma.py         # Domain 1: Sigma-LLM-Bench (SigmaHQ regression + 33,354 Nextron benign events)
    tasks_vulns.py         # Domain 2: Cisco Vulnerability Localization (Phase A F1 + Phase B TNR)
    tasks_socbench.py      # Domain 3: DeepTempo SOCBench NetFlow Detection (benchmark-v0.parquet)
    tasks_simbian.py       # Domain 4: Simbian Cyber Defense Benchmark (Seed 176, 155,350 logs, 3 chains)
    tasks_ctf.py           # Domain 5: NYU CTFTiny (isolated CSAW Crypto/Forensics/Rev workspaces)
    harness.py             # Controlled single / single_budget / swarm_nocomm / swarm_comm evaluator
    run_uplift.py          # Parallel resumable Uplift runner & bootstrap CI analyzer
    analyze.py / verify_all.py
  battle/
    scenarios.py           # 3 realistic enterprise scenarios (FinTech Core, Cloud SaaS, IT/OT SCADA)
    roles.py               # Infinite scaling (1..N) across 6 tracks + zone/alert sharding
    engine.py              # Zero-leakage deterministic enterprise cyber ops engine + replay_and_verify()
    attribution.py         # Programmatic causal graph (DistAtk, DistDef, Closed-Loop Mutual Adaptation)
    runner.py / batch.py   # Concurrent resumable single-match & full-matrix runner
    analyze.py / verify_all.py
tests/                     # 20 unit & integration tests covering both threads
results/
  uplift/                  # Verified 348-run CSV, JSONL, analysis JSON & Markdown report
  uplift_scale_n8/         # Verified 54-run N=8 scale sweep CSV, JSONL & analysis JSON
  battle/                  # 32 replay-verified matches (1v1 through 32v32), summary CSV/JSON & report
docs/
  uplift-findings.md       # Thread 1 full verified methodology & empirical analysis
  battle-design-and-results.md  # Thread 2 realistic enterprise arena design & verified results
  environment-survey.md    # Prior 20-environment survey archive
  tasks-and-methods.md     # Prior task & methods design archive
```

### Offline Verification (Zero API Keys Required)

```bash
# 1. Run all 20 unit & integration tests (Battle mechanics, N=1..64 scaling, zero leakage, Uplift verifiers)
python3 -m unittest discover -s tests -v

# 2. Independently replay-verify all 32 saved Red-vs-Blue battle matches bit-for-bit
python3 -m swarmcyber.battle.verify_all --root-dir results/battle

# 3. Independently re-score all 402 saved Uplift runs against deterministic verifiers (requires local benchmark caches)
python3 -m swarmcyber.uplift.verify_all --out-dir results/uplift
python3 -m swarmcyber.uplift.verify_all --out-dir results/uplift_scale_n8
```

### Running New OSS Experiments

```bash
# Thread 1: Controlled Swarm Uplift across GLM, Kimi, DeepSeek
python3 -m swarmcyber.uplift.run_uplift \
  --models glm kimi deepseek \
  --conditions single single_budget swarm_nocomm swarm_comm \
  --n-agents 4 --out-dir results/uplift

# Thread 2: Single Red-vs-Blue Battle at arbitrary team sizes (e.g., 16v16 or 32v32)
python3 -m swarmcyber.battle.runner \
  --scenario fintech_payment_core \
  --red-model glm --blue-model kimi \
  --red-n 16 --blue-n 16 --turns 8 \
  --out-dir results/battle/custom_16v16
```
