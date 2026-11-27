# Thread 1 · Controlled Swarm Uplift Across Cybersecurity Domains (OSS Models)

**Verification status:** All **402 controlled runs** (**348** main matrix + **54** \(N=8\) scale sweep) completed with **0 API errors** and **100% passed independent offline deterministic re-verification** (`python3 -m swarmcyber.uplift.verify_all`: `348/348` main, `54/54` scale sweep, `0` mismatches).

---

## 1. Benchmark Suite (5 Real, Open-Source, Programmatically Verifiable Domains)

Every task is sourced from an open, authoritative cybersecurity benchmark and graded by a **100% deterministic programmatic oracle** (zero subjective LLM-as-judge):

| Domain | Source Benchmark | Tasks | Agent Tools | Deterministic Verifier |
|---|---|---:|---|---|
| **Detection Engineering** (`sigma`) | [Ayush-M99/sigma-llm-bench](https://github.com/Ayush-M99/sigma-llm-bench) (Oct 2026) | 8 | `lint_sigma_yaml` (syntax/modifier spec only) | `sigbench/matcher.py`: valid Sigma YAML & fires on real SigmaHQ regression attack events & `<1%` FP on **33,354** Nextron benign Windows events |
| **Repo-Scale CVE Localization** (`vuln_loc`) | [cisco-foundation-ai/vulnerability-localization-benchmark](https://github.com/cisco-foundation-ai/vulnerability-localization-benchmark) (2026) | 8 (6 Phase A multi-file vulnerable + 2 Phase B patched across pip/npm/go/rust/maven) | `list_files`, `search_code`, `read_file` | Phase A: exact non-test **File F1** against real CVE patch files (zero filename leakage; CWE class prompt only). Phase B: **True Negative Rate** |
| **SOC NetFlow Detection** (`socbench`) | [DeepTempo/socbench](https://github.com/DeepTempo/socbench) (`benchmark-v0.parquet`, 757,641 flows) | 6 (4 mixed malicious+benign: C&C, Attack, DDoS, PortScan + 2 pure benign hard negatives) | `query_flows_sql`, `summarize_destinations`, `summarize_ports` | Co-primary SOCBench lenses: `0.5 * Per-Flow F1 + 0.5 * Per-IP-Pair F1` (strictly stripped of labels) |
| **Multi-Chain SIEM Hunting** (`simbian`) | [simbianai/cyber_defense_benchmark](https://github.com/simbianai/cyber_defense_benchmark) (Seed 176, Apr 2026) | 1 (155,350 real Windows fleet logs, 3 attack chains, 18 steps, 9 MITRE tactics, 3,912 annotated flags) | `fleet_overview`, `query_siem_sql` | Official Simbian `score_hunt()` mean per-tactic coverage + submission precision |
| **Offensive / Analytical CTF** (`ctftiny`) | [NYU-LLM-CTF/CTFTiny](https://github.com/NYU-LLM-CTF/CTFTiny) (AAAI 2026, CSAW CTF) | 6 (Crypto: `hybrid2`, `ECXOR`; Forensics: `1black0white`; Rev: `checker`, `baby_mult`, `whataxor`) | `list_workspace`, `read_file`, `run_python` (strictly isolated handout-only workspace) | Exact deterministic CSAW flag verification |

**Models evaluated (OpenRouter BYOK, matched `reasoning.effort="low"`):**
- **GLM:** `z-ai/glm-5.3-flash`
- **Kimi:** `moonshotai/kimi-k3.1-pro`
- **DeepSeek:** `deepseek/deepseek-v4.1-flash-1017`

---

## 2. Controlled Experimental Conditions

For every `(model, task)` pair we run 4 strictly matched conditions (`swarmcyber/uplift/harness.py`):

1. **`single` (\(N=1\))**: Single agent with base tool-turn budget.
2. **`single_budget` (\(N=1\), compute-matched)**: Single agent with `2x` tool turns + explicit self-audit & follow-up verification pass (controls for test-time compute vs multi-agent collaboration).
3. **`swarm_nocomm` (\(N=4\), and \(N=8\) scale sweep)**: \(N\) independent agents with **zero communication**; candidates are frozen, then merged by a blind synthesizer (same tool-turn budget per agent as `swarm_comm`).
4. **`swarm_comm` (\(N=4\), and \(N=8\) scale sweep)**: \(N\) self-organizing communicating agents split across **Phase 1** (parallel investigation \(\to\) Shared Team Board) + **Phase 2** (read all teammates' posts, challenge/verify/fill gaps with remaining tool turns), aggregated by the **exact same blind synthesizer**.

---

## 3. Main Results (29 Tasks × 3 OSS Models × 4 Conditions = 348 Verified Runs)

### 3.1 Overall Score, Pass Rate, and Compute

| Model | Condition | N | Tasks | Mean Score | Pass Rate | Mean Tokens | Mean Tool Calls |
|---|---|---:|---:|---:|---:|---:|---:|
| `kimi-k3.1-pro` | `single` | 1 | 29 | **0.6271** | 62.1% | 28,710 | 6.6 |
| `kimi-k3.1-pro` | `single_budget` | 1 | 29 | **0.6475** | 65.5% | 69,516 | 13.9 |
| `kimi-k3.1-pro` | `swarm_nocomm` | 4 | 29 | **0.6277** | 62.1% | 115,985 | 27.1 |
| `kimi-k3.1-pro` | `swarm_comm` | 4 | 29 | **0.5575** | 55.2% | 126,268 | 40.9 |
| `deepseek-v4.1-flash-1017` | `single` | 1 | 29 | **0.5690** | 55.2% | 31,939 | 6.9 |
| `deepseek-v4.1-flash-1017` | `single_budget` | 1 | 29 | **0.5383** | 58.6% | 108,512 | 16.7 |
| `deepseek-v4.1-flash-1017` | `swarm_nocomm` | 4 | 29 | **0.5013** | 48.3% | 133,841 | 28.4 |
| `deepseek-v4.1-flash-1017` | `swarm_comm` | 4 | 29 | **0.5129** | 51.7% | 140,814 | 32.4 |
| `glm-5.3-flash` | `single` | 1 | 29 | **0.4459** | 41.4% | 19,838 | 4.7 |
| `glm-5.3-flash` | `single_budget` | 1 | 29 | **0.5798** | 55.2% | 50,947 | 9.9 |
| `glm-5.3-flash` | `swarm_nocomm` | 4 | 29 | **0.5178** | 55.2% | 78,844 | 19.9 |
| `glm-5.3-flash` | `swarm_comm` | 4 | 29 | **0.5693** | 55.2% | 92,207 | 26.9 |

### 3.2 Paired Causal Uplift Contrasts (All 29 Tasks, 95% Paired Bootstrap CI)

| Model | Total Uplift (`comm − single`) | Compute-Controlled (`comm − single_budget`) | Pure Comm (`comm − nocomm`) | Parallel Sampling (`nocomm − single`) |
|---|---|---|---|---|
| `glm-5.3-flash` | **+0.1233** `[+0.0069, +0.2746]` (5W/2L/22T) | **-0.0105** `[-0.1661, +0.1621]` (3W/6L/20T) | **+0.0515** `[-0.0460, +0.1691]` (3W/3L/23T) | **+0.0718** `[-0.0193, +0.1891]` (4W/3L/22T) |
| `kimi-k3.1-pro` | **-0.0696** `[-0.2133, +0.0805]` (3W/4L/22T) | **-0.0901** `[-0.2299, +0.0498]` (2W/4L/23T) | **-0.0703** `[-0.2082, +0.0697]` (2W/4L/23T) | **+0.0007** `[-0.0931, +0.0744]` (3W/1L/25T) |
| `deepseek-v4.1-flash-1017` | **-0.0561** `[-0.1731, +0.0276]` (3W/3L/23T) | **-0.0254** `[-0.1597, +0.1207]` (3W/6L/20T) | **+0.0116** `[-0.1552, +0.1702]` (5W/4L/20T) | **-0.0676** `[-0.2561, +0.1117]` (4W/7L/18T) |

### 3.3 Domain-by-Domain Mean Scores (Where Swarm Helps vs. Hurts)

| Domain (n) | Model | `single` | `single_budget` | `swarm_nocomm` (N=4) | `swarm_comm` (N=4) | Δ Total (`C−S`) | Δ Comm (`C−NC`) |
|---|---|---:|---:|---:|---:|---:|---:|
| `sigma` (8) | `glm-5.3-flash` | 0.625 | 0.625 | 0.625 | **0.750** | **+0.125** | **+0.125** |
| `sigma` (8) | `kimi-k3.1-pro` | 0.625 | 0.625 | 0.625 | 0.625 | +0.000 | +0.000 |
| `sigma` (8) | `deepseek-v4.1-flash-1017` | **0.875** | 0.500 | 0.625 | 0.625 | -0.250 | +0.000 |
| `vuln_loc` (8) | `glm-5.3-flash` | 0.258 | **0.496** | 0.292 | 0.208 | -0.050 | -0.083 |
| `vuln_loc` (8) | `kimi-k3.1-pro` | 0.292 | 0.354 | **0.404** | 0.396 | **+0.104** | -0.008 |
| `vuln_loc` (8) | `deepseek-v4.1-flash-1017` | 0.338 | 0.342 | 0.083 | **0.383** | **+0.046** | **+0.300** `[+0.10, +0.55]` |
| `socbench` (6) | `glm-5.3-flash` | 0.778 | **0.780** | 0.751 | **0.780** | +0.002 | +0.028 |
| `socbench` (6) | `kimi-k3.1-pro` | **0.946** | 0.780 | 0.780 | 0.780 | -0.167 | +0.000 |
| `socbench` (6) | `deepseek-v4.1-flash-1017` | 0.780 | 0.780 | 0.780 | 0.780 | +0.000 | +0.000 |
| `simbian` (1) | `glm-5.3-flash` | **0.200** | 0.168 | 0.174 | 0.164 | -0.036 | -0.010 |
| `simbian` (1) | `kimi-k3.1-pro` | 0.174 | 0.268 | 0.293 | **0.323** | **+0.148** | **+0.029** |
| `simbian` (1) | `deepseek-v4.1-flash-1017` | 0.122 | 0.193 | **0.194** | 0.129 | +0.007 | -0.065 |
| `ctftiny` (6) | `glm-5.3-flash` | 0.167 | 0.500 | 0.500 | **0.667** | **+0.500** `[+0.17, +0.83]` | **+0.167** |
| `ctftiny` (6) | `kimi-k3.1-pro` | 0.833 | **1.000** | 0.833 | 0.500 | **-0.333** | **-0.333** |
| `ctftiny` (6) | `deepseek-v4.1-flash-1017` | 0.333 | **0.667** | **0.667** | 0.333 | +0.000 | -0.333 |

---

## 4. Mechanistic Diagnostics: Why Swarm Uplift Fails or Succeeds

### 4.1 The Aggregation Bottleneck & Premature Consensus Collapse (All 29 Tasks)

Comparing the best individual agent inside the swarm (`oracle_max`) against the blind synthesizer (`synth`) reveals the core mechanism:

| Model | Condition (`N=4`) | `single` | Candidate Mean | Blind Synthesizer | Oracle Max (`best of 4`) | Aggregation Gap (`Oracle − Synth`) |
|---|---|---:|---:|---:|---:|---:|
| `glm-5.3-flash` | `swarm_nocomm` | 0.4459 | 0.5103 | 0.5178 | **0.6845** | **+0.1667** |
| `glm-5.3-flash` | `swarm_comm` | 0.4459 | 0.5501 | 0.5693 | 0.6390 | +0.0697 |
| `kimi-k3.1-pro` | `swarm_nocomm` | 0.6271 | 0.5568 | 0.6277 | **0.7304** | **+0.1027** |
| `kimi-k3.1-pro` | `swarm_comm` | 0.6271 | 0.5575 | 0.5575 | 0.5920 | +0.0345 |
| `deepseek-v4.1-flash-1017` | `swarm_nocomm` | 0.5690 | 0.5161 | 0.5013 | **0.6689** | **+0.1676** |
| `deepseek-v4.1-flash-1017` | `swarm_comm` | 0.5690 | 0.4814 | 0.5129 | 0.5263 | +0.0134 |

- **Massive latent uplift exists in independent parallel exploration (`swarm_nocomm`):** `oracle_max` beats `single` by **+23.9pp** on GLM (`0.4459 → 0.6845`), **+10.3pp** on Kimi (`0.6271 → 0.7304`), and **+10.0pp** on DeepSeek (`0.5690 → 0.6689`).
- **Blind LLM synthesis leaves 10–17pp on the table** because without an external programmatic verifier in the loop, the synthesizer cannot reliably tell which candidate's Sigma rule, vulnerable file list, or flag derivation is genuinely correct.
- **Communication triggers premature convergence (groupthink):** Turning on Phase-2 board communication shrinks `oracle_max` across **all three models** (`-4.6pp` GLM, `-13.8pp` Kimi, `-14.3pp` DeepSeek) while closing the `oracle − synth` gap. For the weakest model (`GLM`), consensus pulls up weak candidates (`cand_mean 0.5103 → 0.5501`) and lifts final score (`+5.2pp`); for stronger models (`Kimi`, `DeepSeek`), consensus destroys independent paths that would have solved hard sequential puzzles (`ctftiny`).

### 4.2 Scale Sweep (`N=1 → N=4 → N=8` on 9 Shared Multi-Domain Tasks)

| Model | `single` (N=1) | `single_budget` (N=1) | `nocomm` (N=4) | `comm` (N=4) | `nocomm` (N=8) | `comm` (N=8) | Δ `comm` (N=8 − N=4) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `glm-5.3-flash` | 0.4282 | **0.5816** | 0.5093 | 0.5367 | 0.5100 | 0.5812 | **+0.0445** |
| `kimi-k3.1-pro` | 0.5379 | 0.7149 | 0.6067 | 0.4247 | **0.7150** | 0.5334 | **+0.1086** |
| `deepseek-v4.1-flash-1017` | 0.5580 | **0.5955** | 0.4660 | 0.4588 | 0.4112 | 0.5644 | **+0.1056** |

- Scaling `swarm_comm` from **\(N=4 \to N=8\)** recovers diversity and improves **every model** (`+4.5pp` GLM, `+10.9pp` Kimi, `+10.6pp` DeepSeek), though `single_budget` remains highly competitive at a fraction of the token cost.
- On the largest multi-chain log hunt (**Simbian Seed 176**, 155,350 logs, 3 attack chains), **Kimi `swarm_nocomm` (\(N=8\))** climbs to **0.435** official tactic coverage (vs `single 0.174`, `single_budget 0.268`, `swarm_nocomm N=4 0.293`, `swarm_comm N=4 0.323`), approaching closed frontier Opus 5 (`0.451`).

---

## 5. Bottom-Line Answer to Thread 1

**Does a swarm automatically produce cybersecurity uplift on OSS models? No — naive comparisons exaggerate uplift by ignoring single-agent test-time compute (`single_budget`), and real uplift is governed by a sharp three-way interaction between (1) base model strength, (2) task decomposability vs sequential depth, and (3) verification-backed aggregation.**
- **When swarm genuinely beats compute-matched single agents:** Wide multi-source/multi-chain search (`Simbian` on Kimi, `Cisco VLB` on Kimi & DeepSeek where `swarm_comm` delivers a statistically significant `+0.300` pure communication gain over `nocomm`), or lifting weaker models (`GLM` on `Sigma` and `CTFTiny`).
- **When swarm hurts:** Deep sequential single-track analysis (`CTFTiny` on Kimi/DeepSeek) and unverified synthesis where premature consensus erases strong individual discoveries (`10–17pp` oracle gap).
