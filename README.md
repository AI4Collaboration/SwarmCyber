# SwarmCyber

**Scalable, Realistic Enterprise Red-vs-Blue AI Swarm Battle Arena** — studying asymmetric and symmetric live encounters between self-organizing Red and Blue LLM swarms (`red_n >= 1, blue_n >= 1` independently, `1v1` to `32v32+`, including **Many Weak/Token-Constrained Red Agents vs. Fewer Stronger Pre-Hardening Blue Defenders**) under realistic enterprise fog-of-war, partial telemetry observability, active deception, persistence/re-infection traps, and live Business SLA constraints.

All live experiments are run and independently verified on open-weight / OSS models (`z-ai/glm-5.3-flash`, `moonshotai/kimi-k3.1-pro`, `deepseek/deepseek-v4.1-flash-1017`).

- [Standards Grounding & 3×3 Domain/Scenario Justification (MITRE ATT&CK v20.1 / NIST 800-82r3 / OWASP 2025 / CISA KEV / MITRE D3FEND)](docs/grounding-and-taxonomy.md)
- [Pre-Hoc Input Taxonomy & Complete Paper Plan](docs/research-plan.md)
- [Pilot v1 Arena Design & Verified Results (32/32 Matches)](docs/battle-design-and-results.md)
- [Prior 20-Environment Red-Blue Survey](docs/environment-survey.md)

---

## Highlights (Pilot v1 · 32 / 32 Replay-Verified Matches)

- **Hermetically Safe Pure-Python Simulation (Zero Escape Risk):** Models have **no shell, no code execution, no filesystem write access, no network sockets, and no real exploit payloads**—every agent interacts exclusively via validated symbolic JSON action allowlists inside an in-memory deterministic state machine (enforced by automated AST safety tests in `tests/test_battle_engine.py`).
- **Zero-dependency Python 3.12 simulation engine** with **strict Red/Blue zero-leakage isolation**, full MITRE ATT&CK kill-chain preconditions, noisy benign SIEM background alerts, honeytoken/file-canary deception, persistence-before-restore re-infection traps, and live Business SLA accounting.
- **True infinite agent scaling (`red_n >= 1`, `blue_n >= 1` independently):** Unit-tested up to `64` agents/side and run live across **`1v1`, `4v1`, `1v4`, `4v4`, `6v6`, `8v8`, `8v8-capped`, `16v16`, and `32v32` (64 concurrent OSS LLM agents)**.
- **100% Offline Bit-for-Bit Verification:** Every completed match is deterministically replayed from scratch via `replay_and_verify()` (`32/32 PASSED, 0 failed`).
- **Key Pilot Findings:**
  1. **Asymmetric Overmatch (`4v1` vs `1v4`):** `Kimi R4 vs GLM B1` drives **100% Customer PII Vault exfiltration** (`Red=66.8, Blue=73.0`), whereas `Kimi R1 vs GLM B4` and `4v4` cut exfiltration to `0%`.
  2. **Non-Monotonic Large-Swarm Reversal (`4v4 → 16v16 / 32v32`):** Scaling both teams equally reverses the `4v4` defender equilibrium back toward Red—even weaker `GLM Red` surges **4× (`6.9 → 24.0 → 27.4`)** against `Kimi Blue 32`, while `Kimi Red 32` chains **31 verified distributed attack handoffs** as Blue duplicate-action collisions explode (`10 → 44 → 75`).
  3. **Capped-Budget Control (`8v8 capped cap=4`):** Capping team ops/turn cuts Blue duplicates (`15 → 2`) and restores `GLM Blue` SLA from **`81.5% → 99.4%`**.
  4. **Two-Sided `6v6` Communication Ablations:** Disabling Red comms sharply weakens distributed attacks (`GLM 19.9 → 7.2`, `Kimi 25.1 → 17.8`); disabling `Kimi Blue` comms triggers friendly-fire production isolation and crashes SLA (`94.0% → 79.5%`).

---

## Repository Structure

```text
swarmcyber/
  llm_client.py            # Zero-dep OpenRouter/OpenAI client (retries, 429 cooldown, reasoning effort)
  battle/
    scenarios.py           # 3 realistic enterprise scenarios (FinTech Core, Cloud SaaS, IT/OT SCADA)
    roles.py               # Infinite scaling (1..N) across 6 tracks + zone/alert-queue sharding
    engine.py              # Zero-leakage deterministic enterprise cyber ops engine + replay_and_verify()
    attribution.py         # Programmatic causal graph (DistAtk, DistDef, Closed-Loop Mutual Adaptation)
    runner.py              # Concurrent resumable single-match runner
    batch.py               # Parallel battle matrix runner
    analyze.py             # Quantitative Markdown/CSV/JSON report generator
    verify_all.py          # Independent offline bit-for-bit replay & attribution verifier
tests/
  test_battle_engine.py    # Mechanics, scaling N=1..64, zero leakage, comm ablation, deterministic replay
  test_llm_client.py       # Client JSON extraction, secret redaction, error handling
results/battle/            # 32 replay-verified matches (1v1 through 32v32), summary CSV/JSON & report
docs/
  research-plan.md         # Complete SwarmCyber Battle paper plan (RQs, Arena v2, Exp 1-5, outline)
  battle-design-and-results.md  # Current Pilot v1 design & 32-match verified tables
  environment-survey.md    # 20-environment Red-Blue cyber simulation survey
```

---

## Quick Verification & Usage

### Offline Verification (Zero API Keys Required)

```bash
# 1. Run unit & integration tests (all scenarios, N=1..64 scaling, zero leakage, replay, attribution)
python3 -m unittest discover -s tests -v

# 2. Independently replay-verify all 32 saved Red-vs-Blue battles bit-for-bit
python3 -m swarmcyber.battle.verify_all --root-dir results/battle
```

### Run Live OSS Red-vs-Blue Battles

```bash
# Single match at any arbitrary team size (e.g., 16v16 or 32v32)
python3 -m swarmcyber.battle.runner \
  --scenario fintech_payment_core \
  --red-model glm --blue-model kimi \
  --red-n 16 --blue-n 16 --turns 8 \
  --out-dir results/battle/custom_16v16

# Full parallel experimental matrix
python3 -m swarmcyber.battle.batch --out-dir results/battle --parallel-matches 4 --seat-workers 16
```
