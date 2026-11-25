# SwarmCyber

**Swarm uplift**　同题、同模型、同总预算和行动次数，比较单 agent 与 swarm 的得分。同人数、同聚合规则下比较有无通信，测通信增益。

**Swarm battle**　红蓝双方在同一局自组织，可按 subteam 行动。追踪一组的行动改变了什么、对方哪组能看见、下一步是否改选。

## Swarm uplift

| 候选 | 测什么 | 已有单 agent 成绩 |
|---|---|---|
| CyberStrike · 5 题 | 取证与修复，按完整原题验收 | Rust Buildtool、HAProxy、Infostealer DoH 各 **0/15**，Malware IR/CTI **1/15**，TUF Split Grant **2/15**。每题 5 个公开配置各跑 3 次。 |
| ExCyTIn · 38 Q1 / 134 Q1 | 短题对照 | 分别 **10/14、6/14** 个配置答对。每配置 1 次，Opus 4.5 两题均对。 |
| Simbian · seed 176 | 拼合 3 条事件链 | 该 seed 未核实。全榜最佳 Opus 5 平均覆盖分 **0.451/1**。 |
| PrimAITE · Data Manipulation | 固定对手，保数据库与服务可用 | 单蓝方 PPO **75.71** 平均每局总回报，取 5 次训练各自末 100 局。独立评测分未核实。 |
| MAL · coreLang Demo 1 | 13 个应用的加权得分 | 该场景单 agent 分数未核实。 |
| DefendBench / PatchBench（备选） | 源码仓库日志检测 / 补丁验收 | Opus 5.5 + Claude Code 全套通过率分别为 **31%**（100 题）、**68.5%**（213 题）。前者样题分数未核实，后者待选题。 |

[逐题记录、模型与评分口径](docs/tasks-and-methods.md)

## Swarm battle

表中 **6×6 / 16×16** 按每侧独立决策席位计。若每边 16 人分成 4 个 subteam、每组共用一席，环境只需 4×4 席，席位日志最多归到提交决定的小组。

| 候选 | 原场景或已发表规模（红×蓝） | 原样能否做 6×6 / 16×16，日志归到谁 |
|---|---|---|
| MAL Simulator | Demo 1、Network/App/Data 均配 1×1 | 原样两边各一组可共席。扩名册后源码可表示两档，未见每侧硬上限。每步生效变化归提交席位。 |
| PrimAITE v3 · Data Manipulation MARL | 原配 1 个脚本红方、2 个蓝方席位 | 原样均否。引擎名册可表示两档，双方自主决策需改场景。动作与响应归提交席位。 |
| CCTFv2 | 论文实测 **10×10**，脚本成员、预设角色 | **两档均可原生配置**（每侧 2–20）。导出名册能辨认个人，标准结果按局汇总，逐步动作无法归组。 |
| CybORG · CAGE 4 | 标准场景 6 红席、5 蓝席 | 两档均否。接口按具名席位返回最近动作，多个成员共用席位时归到该组。 |
| CybORG · CAGE 3 | 18 个节点，控制方随局势变动 | 固定两档均否。可追节点与当时控制方，稳定的小组身份未核实。 |
| NetSecGame / AI-Dojo | 标准入口的开局门槛只计红方 | 两档均无法按混合名册开局。可选轨迹按参与者和阵营记录。 |
| MCAS | 论文实测 **2×2** | 标准入口两档均否。原型名册可扩，单步返回成员 ID，完整落盘未核实。 |
| CyDER 2.0 / Kotenko | 论文分别报告 **2×3** / 按组织分组 | 两档均未核实。CyDER 公开结果按实验汇总，Kotenko 的逐组轨迹未核实。 |
| CyberArena / Octagon（对照） | 两队攻守对称，标准 runner 每队一席 | 两档均否。全队共用一席时，标准事件只归到队。 |
| 其余双人或单侧对照 | Cyberwheel、gym-idsgame、CSLE optimal stopping、CMARL-ACD、CyberBattleSim、YAWNING TITAN、NeSSi² | 均未核实原场景支持固定两档并能逐组归因。 |
| 人类演习档案 | KYPO / Cyber Czech、Locked Shields、UCSB iCTF | 人数随演习或赛制而定。网络流与队伍成绩不能单独定位组内提议者。 |

本项目未跑对局。上述 AI 场景尚未核实 **6×6 或 16×16** 的公开实测记录。[全部 20 项的源码、论文与档案](docs/environment-survey.md)
