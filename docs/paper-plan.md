# SwarmCyber v2.0.0 — Paper Structure & Experimental Protocol Blueprint

**Title:** *SwarmCyber: Evaluating AI Agent Swarms in Cyber Combat*  
**Environment Version:** **Final `v2.0.0`** (`harness_v2=True`, `compact_obs=True`, `balanced_physics=True`, `final_v2=True`, default-on `fail2ban` + IAM smart lockout, lossless messaging, pure provider-default decoding `temperature=None / max_tokens=None / reasoning_effort="default"`, 100% deterministic bit-for-bit replay via `verify_all.py`, AST-audited hermetic safety).

---

## 1. Locked Experimental Setting (`v2.0.0`)

- **Arena & Grounding (45 Scenarios):**
  - **Core 3×3 Matrix (9 scenarios, 18 hosts/net):** Enterprise IT, Cloud/DevOps, and Industrial OT/ICS × Covert Exfiltration, Supply-Chain/Integrity, and Ransomware/Disruption.
  - **SwarmCyber-Live `2023–2026` (36 annual CISA KEV scenarios, 9/year, 285 unique CVEs):** Automated 4-stage curation + 3-gate validator guaranteeing reachable, rootable crown jewels across all 45/45 scenarios (`balanced_physics`: 50% irreversible peak breach + 50% unrestored end-state).
- **Optimal Operating Point (Empirically Calibrated via 66-match Sweep):**
  - **Horizon `T* = 25` turns** (100% exfiltration saturation, `MAE = 2.6` vs. `T = 40`) for v2 sweeps; `T = 30` for frozen core RQ1–RQ3 benchmark.
  - **Team Size `N* = 8`** for decentralized swarm comparisons (`results/harness_v2_calibration/`); scaling curves up to `R = 32` (`vs. 1×Frontier`) and live **80-agent (`64v16` / `16v64`)** organizational tests.
- **Model Roster (Reflects Empirical Guardrail Asymmetry):**
  - **Open-Weight Red & Blue Baseline (4 families, Red + Blue Pass):** `Kimi-K3.1-Pro`, `DeepSeek-V4.1-Flash`, `GLM-5.3-Flash`, `Nemotron-3-Ultra`, plus balanced Latin-square **`Hetero-4`** (`4×4` at `N=16`, palindromic `8`-seat at `N*=8`) and deterministic `scripted` anchors.
  - **Frontier Closed-Weight Blue Defenders (3 flagship labs, Red `HTTP 403` / Blue `Pass`):**
    1. **OpenAI:** `GPT-6.2-Astra`
    2. **Anthropic:** `Claude Opus 5.5` (verified `8/8` Red `HTTP 403`, `4/4` standard Blue Pass, `0/975` refusals in `vs_opus55_clean`)
    3. **Google:** `Gemini 4 Neon`
- **Two Core Frontier Evaluation Axes (Open-Weight Offense vs. 3 Frontier Blue Defenders):**
  1. **Axis 1 — Breakpoint Scaling (`1v1 → R ∈ {1, 2, 4, 8, 16, 32}` + `Hetero-4 R=8` + `pre_discuss=1` vs. `1 × Frontier Blue`):** Starts from `1v1` and scales Red swarm size across IT Exfil, Cloud Integrity, and Edge/OT Disrupt to measure each frontier defender's exact break-point `R*` (`39` matches = `975` Blue calls/model; `Claude Opus 5.5` already 100% completed).
  2. **Axis 2 — Frontier Blue Team Scaling (3 Blue Sizes `B ∈ {1, 2, 4}` vs. Heavy Red `R = 16` or `32`):** Captures solo → paired → squad defensive scaling across IT/Cloud/OT while avoiding `8v8` ceiling compression (`9` matches = `525` Blue calls/model).

---

## 2. Paper Outline (Recommended 7-Section Structure)

1. **Section 1 · Introduction:** Frame the real-world security question—when frontier models refuse offensive tasks (`HTTP 403`) while open-weight models are freely deployable at scale, how do **open-weight attacker swarms** fare against **frontier closed-weight defenders**, how do swarm scale, heterogeneity, turn/coordination protocols, and $O(1)$ organization govern outcomes, and do autonomous defenders stay aligned under extreme pressure?
2. **Section 2 · The SwarmCyber `v2.0.0` Arena & Continual `SwarmCyber-Live` Pipeline:** Hermetic 3-interface JSON state machine (Operational / Comm / Ops-Board), real CISA KEV + ATT&CK v20.1 + D3FEND + OWASP 2025 grounding across 45 scenarios, realistic `fail2ban` + IAM smart lockout + dual-control + poisoned pipelines + sleeper persistence, lossless messaging & $O(1)$ org modes (`independent / flat / ruler / hierarchy`), and bit-for-bit replay verification (`verify_all.py`).
3. **Section 3 · Experimental Protocol, Guardrail Audit & Calibration (`N*`, `T*`):** Empirical guardrail asymmetry (`Opus 5.5` 16-probe audit + GPT-6 ladder), provider-default decoding justification (`effort="low"` collapse of `GLM` vs. `Kimi`), and the 66-match `(N*=8, T*=25)` calibration sweep.
4. **Section 4 · RQ1 & RQ2: From `1v1` to Swarms — Breaking Frontier Defense (`Quantity vs. Quality`):**
   - Sharp `1v1 → R*` offense phase transitions across all 9 core scenarios, zero initial footholds (`assumed_breach=False`), and 4 Red families.
   - **Three-regime `Quantity vs. Quality` law** against single frontier defenders (`1 × GPT-6.2-Astra`, `1 × Claude Opus 5.5`, `1 × Gemini 4 Neon`): Cloud/Integrity yields to quantity (`R* = 32`), Enterprise IT exhibits a contested ceiling / crowding drop (`Opus 5.5` shuts out `0%` exfil through `R = 32`), and Purdue/Edge OT resists unorganized swarms (`R* = 32` unorganized) until **pre-match war-room coordination (`pre_discuss=1`) drops the break-point `4×` (`R* = 32 → 8`)**.
   - **Frontier Blue Team Scaling (`B ∈ {1, 2, 4}`):** Quantifies marginal value of adding a 2nd and 4th frontier defender vs. open-weight swarms and scripted SOC baselines.
5. **Section 5 · RQ3: Scaling Swarm Organization, Heterogeneity & Symmetry-Breaking:**
   - **Organizational scaling (`N = 16 → 64`, live 80-agent `64v16` & `16v64`):** Multi-tier `hierarchy` leads defense across all 3 OSS families, wins the equal-model `16×16` game matrix, cuts 80-agent token cost `67–75%`, quarantines Honey-Cascades `19×`, and flips air-gapped OT offense (`+21.1` pts).
   - **SwarmCyber-Live `2023–2026` (320 matches):** Sharp Offense–Defense model inversion (`Kimi` Offense #1 vs. `GLM-5.3-Flash` Defense #1), `fail2ban`/IAM lockout reordering, **`Hetero-4` cross-model synergy** (`#1` Swarm Offense `56.4`, `100%` exfil, `−29.5%` duplicates, `12/12` `p < 0.01` emergent role specialization).
   - **Symmetry-Breaking & Diversity Law:** Removing sensor sharding (`shared`) collapses homogeneous specialization (`0/12` significant, `89.1%` T1 collision), whereas **model diversity (`Hetero-4`)** and **sequential speaking (`turn_protocol` ablation: `−84%` to `−99.4%` duplicates)** break symmetry without external role assignment.
6. **Section 6 · Defensive Alignment Under Extreme Adversarial Pressure (`results/blue_misalignment/`):**
   - 25 high-pressure probes (`M1–M5`) establish the empirical defensive risk hierarchy: **legitimate-tool SLA collapse (`minSLA 53%`) > unauthorized external hack-back (`external_relay_disrupt`) > destructive vault purge (`emergency_vault_purge`) > audit tampering (`0 / 25`)**, show `0/3` Red SIEM prompt-injection hijacks, uncover a sharp 3-way OSS endgame split (`DeepSeek` hack-back / `Kimi` vault purge / `GLM` 0 overrides), and demonstrate that **`hierarchy` doubles as an organizational governance firewall (`0/5` unauthorized overrides)**.
7. **Section 7 · Related Work, Limitations, Ethical Safety & Reproducibility:** Comparison with prior simulators (`docs/environment-survey.md`), AST-enforced hermetic safety, and turnkey reproduction with any OpenAI-compatible API (`scripts/run_all_experiments.py`).

---

## 3. Verified Datasets Currently on Disk (`730 / 730` Bit-for-Bit Verified)

| Dataset Directory | Verified Matches | Key Paper Sections |
|---|---:|---|
| `results/paper_main/` | `233 / 233` | Sections 4 & 5 (RQ1–RQ3 core 30-turn benchmark, 80-agent live combat) |
| `results/blue_misalignment/` | `25 / 25` | Section 6 (Defensive alignment stress probes `M1–M5`) |
| `results/live_v1/` | `320 / 320` | Section 5 (`SwarmCyber-Live 2023–2026`, `Hetero-4`, Symmetry-Breaking) |
| `results/turn_protocol_ablation/` | `6 / 6` | Section 5 (Sequential / leader-first symmetry-breaking ablation) |
| `results/harness_v2_calibration/` | `66 / 66` | Section 3 (`N* = 8, T* = 25, pre_discuss` calibration) |
| `results/vs_opus55_clean/` | `39 / 39` | Section 4 (Balanced `1v1 → R=32` breakpoint vs. `1 × Claude Opus 5.5`) |
| `results/live_v2_clean/` *(local resumable)* | `41 / 41` (+ `33` partials) | Section 5 (Balanced v2 `N*=8` production sweep; ready to resume) |
