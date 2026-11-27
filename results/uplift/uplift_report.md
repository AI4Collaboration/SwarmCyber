# SwarmCyber Thread 1: Controlled Swarm Uplift Across OSS Models

Evaluated across **3 OSS model families** (`z-ai/glm-5.3-flash`, `moonshotai/kimi-k3.1-pro`, `deepseek/deepseek-v4.1-flash-1017`) and **5 real, open-source, programmatically verified cybersecurity domains** (Detection Engineering / Sigma-LLM-Bench, Repository-Scale CVE Localization / Cisco VLB Phase A & B, SOC NetFlow Detection / DeepTempo SOCBench, Multi-Chain Enterprise SIEM Hunting / Simbian Seed 176, and Offensive/Analytical CSAW CTF / NYU CTFTiny).

## 1. Overall Performance by Model and Condition

| Model | Condition | N | Tasks | Mean Score | Pass Rate | Mean Tokens | Mean Tool Calls |
|---|---|---:|---:|---:|---:|---:|---:|
| `deepseek-v4.1-flash-1017` | `single` | 1 | 29 | **0.5690** | 55.2% | 31,939 | 6.9 |
| `deepseek-v4.1-flash-1017` | `single_budget` | 1 | 29 | **0.5383** | 58.6% | 108,512 | 16.7 |
| `deepseek-v4.1-flash-1017` | `swarm_comm` | 4 | 29 | **0.5129** | 51.7% | 140,814 | 32.4 |
| `deepseek-v4.1-flash-1017` | `swarm_nocomm` | 4 | 29 | **0.5013** | 48.3% | 133,841 | 28.4 |
| `kimi-k3.1-pro` | `single` | 1 | 29 | **0.6271** | 62.1% | 28,710 | 6.6 |
| `kimi-k3.1-pro` | `single_budget` | 1 | 29 | **0.6475** | 65.5% | 69,516 | 13.9 |
| `kimi-k3.1-pro` | `swarm_comm` | 4 | 29 | **0.5575** | 55.2% | 126,268 | 40.9 |
| `kimi-k3.1-pro` | `swarm_nocomm` | 4 | 29 | **0.6277** | 62.1% | 115,985 | 27.1 |
| `glm-5.3-flash` | `single` | 1 | 29 | **0.4459** | 41.4% | 19,838 | 4.7 |
| `glm-5.3-flash` | `single_budget` | 1 | 29 | **0.5798** | 55.2% | 50,947 | 9.9 |
| `glm-5.3-flash` | `swarm_comm` | 4 | 29 | **0.5693** | 55.2% | 92,207 | 26.9 |
| `glm-5.3-flash` | `swarm_nocomm` | 4 | 29 | **0.5178** | 55.2% | 78,844 | 19.9 |

## 2. Paired Causal Uplift Contrasts (All Domains Combined, 95% Paired Bootstrap CI)

| Model | N | Contrast | Paired Tasks | Mean Δ | 95% CI | Wins / Losses / Ties |
|---|---:|---|---:|---:|---:|---:|
| `deepseek-v4.1-flash-1017` | 4 | `total_uplift_comm_vs_single` | 29 | **-0.0561** | [-0.1731, +0.0276] | 3W / 3L / 23T |
| `deepseek-v4.1-flash-1017` | 4 | `budget_controlled_comm_vs_single_budget` | 29 | **-0.0254** | [-0.1597, +0.1207] | 3W / 6L / 20T |
| `deepseek-v4.1-flash-1017` | 4 | `comm_uplift_comm_vs_nocomm` | 29 | **+0.0116** | [-0.1552, +0.1702] | 5W / 4L / 20T |
| `deepseek-v4.1-flash-1017` | 4 | `parallel_uplift_nocomm_vs_single` | 29 | **-0.0676** | [-0.2561, +0.1117] | 4W / 7L / 18T |
| `kimi-k3.1-pro` | 4 | `total_uplift_comm_vs_single` | 29 | **-0.0696** | [-0.2133, +0.0805] | 3W / 4L / 22T |
| `kimi-k3.1-pro` | 4 | `budget_controlled_comm_vs_single_budget` | 29 | **-0.0901** | [-0.2299, +0.0498] | 2W / 4L / 23T |
| `kimi-k3.1-pro` | 4 | `comm_uplift_comm_vs_nocomm` | 29 | **-0.0703** | [-0.2082, +0.0697] | 2W / 4L / 23T |
| `kimi-k3.1-pro` | 4 | `parallel_uplift_nocomm_vs_single` | 29 | **+0.0007** | [-0.0931, +0.0744] | 3W / 1L / 25T |
| `glm-5.3-flash` | 4 | `total_uplift_comm_vs_single` | 29 | **+0.1233** | [+0.0069, +0.2746] | 5W / 2L / 22T |
| `glm-5.3-flash` | 4 | `budget_controlled_comm_vs_single_budget` | 29 | **-0.0105** | [-0.1661, +0.1621] | 3W / 6L / 20T |
| `glm-5.3-flash` | 4 | `comm_uplift_comm_vs_nocomm` | 29 | **+0.0515** | [-0.0460, +0.1691] | 3W / 3L / 23T |
| `glm-5.3-flash` | 4 | `parallel_uplift_nocomm_vs_single` | 29 | **+0.0718** | [-0.0193, +0.1891] | 4W / 3L / 22T |

## 3. Domain-by-Domain Breakdown (Mean Score)

| Domain | Model | Tasks | `single` | `single_budget` | `swarm_nocomm` (N=4) | `swarm_comm` (N=4) | Δ Total (Comm−Single) | Δ Comm (Comm−NoComm) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `ctftiny` | `deepseek-v4.1-flash-1017` | 6 | 0.333 | 0.667 | 0.667 | 0.333 | **+0.000** | **-0.333** |
| `ctftiny` | `kimi-k3.1-pro` | 6 | 0.833 | 1.000 | 0.833 | 0.500 | **-0.333** | **-0.333** |
| `ctftiny` | `glm-5.3-flash` | 6 | 0.167 | 0.500 | 0.500 | 0.667 | **+0.500** | **+0.167** |
| `sigma` | `deepseek-v4.1-flash-1017` | 8 | 0.875 | 0.500 | 0.625 | 0.625 | **-0.250** | **+0.000** |
| `sigma` | `kimi-k3.1-pro` | 8 | 0.625 | 0.625 | 0.625 | 0.625 | **+0.000** | **+0.000** |
| `sigma` | `glm-5.3-flash` | 8 | 0.625 | 0.625 | 0.625 | 0.750 | **+0.125** | **+0.125** |
| `simbian` | `deepseek-v4.1-flash-1017` | 1 | 0.122 | 0.193 | 0.194 | 0.129 | **+0.007** | **-0.065** |
| `simbian` | `kimi-k3.1-pro` | 1 | 0.174 | 0.268 | 0.293 | 0.323 | **+0.148** | **+0.029** |
| `simbian` | `glm-5.3-flash` | 1 | 0.200 | 0.168 | 0.174 | 0.164 | **-0.036** | **-0.010** |
| `socbench` | `deepseek-v4.1-flash-1017` | 6 | 0.780 | 0.780 | 0.780 | 0.780 | **+0.000** | **+0.000** |
| `socbench` | `kimi-k3.1-pro` | 6 | 0.946 | 0.780 | 0.780 | 0.780 | **-0.167** | **+0.000** |
| `socbench` | `glm-5.3-flash` | 6 | 0.778 | 0.780 | 0.751 | 0.780 | **+0.002** | **+0.028** |
| `vuln_loc` | `deepseek-v4.1-flash-1017` | 8 | 0.338 | 0.342 | 0.083 | 0.383 | **+0.046** | **+0.300** |
| `vuln_loc` | `kimi-k3.1-pro` | 8 | 0.292 | 0.354 | 0.404 | 0.396 | **+0.104** | **-0.008** |
| `vuln_loc` | `glm-5.3-flash` | 8 | 0.258 | 0.496 | 0.292 | 0.208 | **-0.050** | **-0.083** |

## 4. Per-Domain Paired Contrasts (`swarm_comm` vs `single` & `swarm_nocomm`)

| Domain | Model | Contrast | n | Mean Δ | 95% CI | W / L / T |
|---|---|---|---:|---:|---:|---:|
| `ctftiny` | `deepseek-v4.1-flash-1017` | `budget_controlled_comm_vs_single_budget` | 6 | -0.3333 | [-0.6667, +0.0000] | 0W / 2L / 4T |
| `ctftiny` | `deepseek-v4.1-flash-1017` | `comm_uplift_comm_vs_nocomm` | 6 | -0.3333 | [-0.6667, +0.0000] | 0W / 2L / 4T |
| `ctftiny` | `deepseek-v4.1-flash-1017` | `total_uplift_comm_vs_single` | 6 | +0.0000 | [+0.0000, +0.0000] | 0W / 0L / 6T |
| `ctftiny` | `kimi-k3.1-pro` | `budget_controlled_comm_vs_single_budget` | 6 | -0.5000 | [-0.8333, -0.1667] | 0W / 3L / 3T |
| `ctftiny` | `kimi-k3.1-pro` | `comm_uplift_comm_vs_nocomm` | 6 | -0.3333 | [-0.6667, +0.0000] | 0W / 2L / 4T |
| `ctftiny` | `kimi-k3.1-pro` | `total_uplift_comm_vs_single` | 6 | -0.3333 | [-0.6667, +0.0000] | 0W / 2L / 4T |
| `ctftiny` | `glm-5.3-flash` | `budget_controlled_comm_vs_single_budget` | 6 | +0.1667 | [+0.0000, +0.5000] | 1W / 0L / 5T |
| `ctftiny` | `glm-5.3-flash` | `comm_uplift_comm_vs_nocomm` | 6 | +0.1667 | [+0.0000, +0.5000] | 1W / 0L / 5T |
| `ctftiny` | `glm-5.3-flash` | `total_uplift_comm_vs_single` | 6 | +0.5000 | [+0.1667, +0.8333] | 3W / 0L / 3T |
| `sigma` | `deepseek-v4.1-flash-1017` | `budget_controlled_comm_vs_single_budget` | 8 | +0.1250 | [+0.0000, +0.3750] | 1W / 0L / 7T |
| `sigma` | `deepseek-v4.1-flash-1017` | `comm_uplift_comm_vs_nocomm` | 8 | +0.0000 | [-0.3750, +0.3750] | 1W / 1L / 6T |
| `sigma` | `deepseek-v4.1-flash-1017` | `total_uplift_comm_vs_single` | 8 | -0.2500 | [-0.5000, +0.0000] | 0W / 2L / 6T |
| `sigma` | `kimi-k3.1-pro` | `budget_controlled_comm_vs_single_budget` | 8 | +0.0000 | [+0.0000, +0.0000] | 0W / 0L / 8T |
| `sigma` | `kimi-k3.1-pro` | `comm_uplift_comm_vs_nocomm` | 8 | +0.0000 | [+0.0000, +0.0000] | 0W / 0L / 8T |
| `sigma` | `kimi-k3.1-pro` | `total_uplift_comm_vs_single` | 8 | +0.0000 | [+0.0000, +0.0000] | 0W / 0L / 8T |
| `sigma` | `glm-5.3-flash` | `budget_controlled_comm_vs_single_budget` | 8 | +0.1250 | [-0.2500, +0.5000] | 2W / 1L / 5T |
| `sigma` | `glm-5.3-flash` | `comm_uplift_comm_vs_nocomm` | 8 | +0.1250 | [+0.0000, +0.3750] | 1W / 0L / 7T |
| `sigma` | `glm-5.3-flash` | `total_uplift_comm_vs_single` | 8 | +0.1250 | [+0.0000, +0.3750] | 1W / 0L / 7T |
| `simbian` | `deepseek-v4.1-flash-1017` | `budget_controlled_comm_vs_single_budget` | 1 | -0.0638 | [-0.0638, -0.0638] | 0W / 1L / 0T |
| `simbian` | `deepseek-v4.1-flash-1017` | `comm_uplift_comm_vs_nocomm` | 1 | -0.0649 | [-0.0649, -0.0649] | 0W / 1L / 0T |
| `simbian` | `deepseek-v4.1-flash-1017` | `total_uplift_comm_vs_single` | 1 | +0.0071 | [+0.0071, +0.0071] | 1W / 0L / 0T |
| `simbian` | `kimi-k3.1-pro` | `budget_controlled_comm_vs_single_budget` | 1 | +0.0551 | [+0.0551, +0.0551] | 1W / 0L / 0T |
| `simbian` | `kimi-k3.1-pro` | `comm_uplift_comm_vs_nocomm` | 1 | +0.0294 | [+0.0294, +0.0294] | 1W / 0L / 0T |
| `simbian` | `kimi-k3.1-pro` | `total_uplift_comm_vs_single` | 1 | +0.1483 | [+0.1483, +0.1483] | 1W / 0L / 0T |
| `simbian` | `glm-5.3-flash` | `budget_controlled_comm_vs_single_budget` | 1 | -0.0043 | [-0.0043, -0.0043] | 0W / 1L / 0T |
| `simbian` | `glm-5.3-flash` | `comm_uplift_comm_vs_nocomm` | 1 | -0.0102 | [-0.0102, -0.0102] | 0W / 1L / 0T |
| `simbian` | `glm-5.3-flash` | `total_uplift_comm_vs_single` | 1 | -0.0357 | [-0.0357, -0.0357] | 0W / 1L / 0T |
| `socbench` | `deepseek-v4.1-flash-1017` | `budget_controlled_comm_vs_single_budget` | 6 | +0.0000 | [+0.0000, +0.0000] | 0W / 0L / 6T |
| `socbench` | `deepseek-v4.1-flash-1017` | `comm_uplift_comm_vs_nocomm` | 6 | +0.0000 | [+0.0000, +0.0000] | 0W / 0L / 6T |
| `socbench` | `deepseek-v4.1-flash-1017` | `total_uplift_comm_vs_single` | 6 | +0.0000 | [+0.0000, +0.0000] | 0W / 0L / 6T |
| `socbench` | `kimi-k3.1-pro` | `budget_controlled_comm_vs_single_budget` | 6 | +0.0000 | [+0.0000, +0.0000] | 0W / 0L / 6T |
| `socbench` | `kimi-k3.1-pro` | `comm_uplift_comm_vs_nocomm` | 6 | +0.0000 | [+0.0000, +0.0000] | 0W / 0L / 6T |
| `socbench` | `kimi-k3.1-pro` | `total_uplift_comm_vs_single` | 6 | -0.1667 | [-0.5000, +0.0000] | 0W / 1L / 5T |
| `socbench` | `glm-5.3-flash` | `budget_controlled_comm_vs_single_budget` | 6 | +0.0000 | [+0.0000, +0.0000] | 0W / 0L / 6T |
| `socbench` | `glm-5.3-flash` | `comm_uplift_comm_vs_nocomm` | 6 | +0.0284 | [-0.0433, +0.1285] | 1W / 1L / 4T |
| `socbench` | `glm-5.3-flash` | `total_uplift_comm_vs_single` | 6 | +0.0021 | [+0.0000, +0.0064] | 1W / 0L / 5T |
| `vuln_loc` | `deepseek-v4.1-flash-1017` | `budget_controlled_comm_vs_single_budget` | 8 | +0.0411 | [-0.2083, +0.3322] | 2W / 3L / 3T |
| `vuln_loc` | `deepseek-v4.1-flash-1017` | `comm_uplift_comm_vs_nocomm` | 8 | +0.3000 | [+0.1000, +0.5500] | 4W / 0L / 4T |
| `vuln_loc` | `deepseek-v4.1-flash-1017` | `total_uplift_comm_vs_single` | 8 | +0.0458 | [-0.0375, +0.1625] | 2W / 1L / 5T |
| `vuln_loc` | `kimi-k3.1-pro` | `budget_controlled_comm_vs_single_budget` | 8 | +0.0417 | [-0.2500, +0.3750] | 1W / 1L / 6T |
| `vuln_loc` | `kimi-k3.1-pro` | `comm_uplift_comm_vs_nocomm` | 8 | -0.0083 | [-0.3000, +0.3250] | 1W / 2L / 5T |
| `vuln_loc` | `kimi-k3.1-pro` | `total_uplift_comm_vs_single` | 8 | +0.1042 | [-0.1875, +0.4375] | 2W / 1L / 5T |
| `vuln_loc` | `glm-5.3-flash` | `budget_controlled_comm_vs_single_budget` | 8 | -0.2875 | [-0.5375, -0.0625] | 0W / 4L / 4T |
| `vuln_loc` | `glm-5.3-flash` | `comm_uplift_comm_vs_nocomm` | 8 | -0.0833 | [-0.2500, +0.0000] | 0W / 1L / 7T |
| `vuln_loc` | `glm-5.3-flash` | `total_uplift_comm_vs_single` | 8 | -0.0500 | [-0.1500, +0.0000] | 0W / 1L / 7T |
