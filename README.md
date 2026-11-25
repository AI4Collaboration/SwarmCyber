# SwarmCyber

**Swarm uplift**　同题、同模型、同总预算和行动次数，比较单 agent 与 swarm 的得分。同人数、同聚合规则下比较有无通信，测通信增益。

**Swarm battle**　红蓝双方在同一局自组织，可按 subteam 行动。追踪一组的行动如何改变对方可见的状态，以及对方随后是否改选。

## Swarm uplift 候选 benchmark

| 候选 | 测什么 |
|---|---|
| Simbian · seed 176 | 能否拼合 3 条事件链。 |
| CyberStrike · 5 题 | 取证和修复的逐项验收增益。 |
| PrimAITE · Data Manipulation | 固定对手，比较数据库完整性和服务可用性。 |
| MAL · coreLang Demo 1 | 固定对手，比较 13 个应用的加权得分。 |
| ExCyTIn · 38 Q1 / 134 Q1 | 短题对照，检验加人是否有益。 |

## Swarm battle 候选 benchmark

| 候选 | 用途或限制 |
|---|---|
| MAL Simulator | Demo 1 看小组分工，Network/App/Data 校验行动归因。 |
| PrimAITE · Data Manipulation MARL | 原题只有一个脚本红方，双 swarm 对局需改场景。 |
| CybORG · CAGE 4 | 按辖区分工，标准场景有 5 个蓝方席位。 |
| CCTFv2 | 10 对 10，预设分工对照。 |

6 对 6、16 对 16 尚未实测。[逐题基线与方法](docs/tasks-and-methods.md) · [环境与场景证据](docs/environment-survey.md)
