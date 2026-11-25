# 红蓝 swarm 对局环境调查

截至 2026 年 11 月 25 日，本清单收录 20 个环境、具体赛制或演习档案。其中 9 个有双方多个行动者的直接证据或作者明确声明，8 个用于辨认双人博弈和单方可控环境的边界，3 个提供人类团队对照。CAGE 3 和 CAGE 4 是同一平台的两种对局。NetSecGame 的底层 CYST 不另计。这一轮只查资料和源码，没有运行实验。

人数以**一局之内、每侧有多少决策单位**为准。一名成员可以占一个席位，一个 subteam 也可以共同决定一个席位的动作。每方参与人数、可独立提交决定的小组数、每步实际动作数分别记录。资料中出现多个 agent 名称时，还要确认它们共享同一局状态。下表的“未核实”表示目前的材料不足以回答该项。

## 双方多行动者的候选

| 环境 | 同一局里确认了什么 | 人数与 subteam 的证据边界 | 能归因到哪里 |
|---|---|---|---|
| **NetSecGame / AI-Dojo** | 官方说明多个红、蓝和背景成员可在同一个网络仿真中实时交互。 | 源码对单局连接数有配置限额。固定两方的 6 对 6、16 对 16 性能均未核实，内置随机守方也要和有独立决策的蓝方成员分开计数。 | 轨迹带成员名、阵营、状态、动作和奖励。跨成员的事件能否对齐到同一条时间线，以及哪项建议被小组采用，仍待核实。[官方说明](https://stratosphereips.github.io/NetSecGame/) · [轨迹字段](https://github.com/stratosphereips/NetSecGame/blob/44ac0e0ba5e1c0e97ebf41306b347a0a2a91c66b/netsecgame/game/coordinator.py#L1049-L1070) |
| **MAL Simulator** | 多个决策者在同一张抽象安全图上行动。上游分别有多个红方、多个蓝方的测试，论文定义了同一时间步的联合动作。 | 两个上游测试分别覆盖一侧多人。论文中的策略对决和这些测试都没有给出 16 对 16 的结果。图上的动作冲突有确定的结算顺序。 | 并行环境区分具名成员状态，完整逐局导出和组内讨论未核实。[原论文 §5](https://arxiv.org/html/2609.16563v1) · [多人测试](https://github.com/mal-lang/mal-simulator/blob/e416f83da2bfa9a34a3344672ac121193f6a71f7/tests/test_mal_simulator.py#L1264-L1356) |
| **MCAS · Multi Cyber Agent Simulator** | 原论文的同一案例有两名红方和两名蓝方。各成员轮流改变共同网络状态。 | 有已发表的 **2 对 2**。作者把更丰富的成员通信与协调列作后续工作。6 对 6、16 对 16 未核实。 | 论文图 4 区分成员行为。跨成员通信和完整可重放的逐局日志仍待核实。[原论文 §§III–V、图 4](https://arxiv.org/html/2506.04849v1) |
| **PrimAITE v3** | 同一实例容纳多个具名席位。v3.0.0 和 v3.3.0 的名册及调度没有每方 6 或 16 的固定上限。 | 两方归属由实验定义，原生 `team` 字段仅供阅读。可用一个席位表示共同提交一个动作的小组。16 对 16 尚无本项目实测。 | 默认动作历史保留时间步、席位、动作、参数和仿真响应。只能追到向环境提交动作的单位。[阵营定义](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/docs/source/configuration/agents.rst#L50-L60) · [名册](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/session/ray_envs.py#L33-L54) · [日志](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/session/io.py#L101-L118) |
| **CybORG / CAGE 4** | 企业网络内有 5 个蓝方席位和多个可在同局活动的红方席位，成员有不同辖区。 | 标准场景的席位数随辖区和活动条件而定。已有论文在此研究分层防守，分层组织属于该研究的策略设置。 | 可辨认辖区与成员，仍要区分场景规则激活新席位、成员独立行动和真正的协作。[环境论文](https://doi.org/10.1002/aaai.70021) · [分层防守研究](https://www.ifaamas.org/Proceedings/aamas2025/pdfs/p2747.pdf) |
| **CybORG / CAGE 3** | 在 18 个节点组成的移动通信网络中，节点的控制方能在一局内改变，红蓝各自可有多名活动成员。 | 18 是节点总数。适合观察局部可见、通信受限以及阵营人数变化，标准场景不能直接提供固定的 16 对 16。 | 节点归属和服务是否成功可观察。仅按节点计数会把控制权变化误读为协作人数变化。[官方场景](https://github.com/cage-challenge/cage-challenge-3) · [场景研究](https://chrishicks.io/assets/pdf/cw_AISec2023.pdf) |
| **CCTFv2** | NetLogo 模型中每队有多个成员。原论文表 1 明列每侧 10 人，比赛双方作用于同一组节点。 | **10 对 10** 是明确的等人数参照。研究固定总人数，改变角色配比、技能和报告延迟，适合与自由形成的小组对照。 | 能观察既定分工和报告延迟如何改变结果。角色及信息传递规则由作者预设，逐成员原始行动导出未核实。[原论文 §4、表 1](https://www.mdpi.com/1099-4300/26/5/384) |
| **CyDER 2.0 上的多智能体研究** | 作者报告三种网络规模，每一种都配置 2 名红方和 3 名蓝方。 | **2 对 3** 是论文报告值。论文改变的是网络大小，不能据此推断增加队员后的表现。可复用的对局实现与规模上限未核实。 | 有汇总实验结果，未核实到可重放的个人决策与组内记录。[原论文，Environment configuration](https://doi.org/10.1038/s41598-026-45937-9) |
| **Kotenko 的多智能体网络安全仿真** | 作者将双方组件建模为 agent 团队，并研究不同组织或 ISP 的防守小组合作。 | 对“队中有队”尤其相关。组织关系来自模型设计，公开可复用版本及每侧人数上限未核实。 | 适合作为按组织分析协作的前例，未核实到具名成员的可下载逐局轨迹。[作者论文](https://computingonline.net/index.php/computing/article/view/508) |

## 双边决策或单侧可控的对照

| 环境或赛制 | 公开材料支持的结论 |
|---|---|
| **CyberArena / Octagon** | 可观察两队对同一局状态的相互响应。配置和调度每队一个 agent，标准事件归队。小组共用一个席位时，记录只到队级。[席位加载](https://github.com/cyber-arena-ai/octagon/blob/ebd8c740ea63ec1cd44c57ea6a0aef559e48a540/gamemgr/config.py#L703-L719) · [事件字段](https://github.com/cyber-arena-ai/octagon/blob/ebd8c740ea63ec1cd44c57ea6a0aef559e48a540/gamemgr/events.py#L167-L194) |
| **Cyberwheel** | 官方举例为一个 RL 红方和一个 RL 蓝方同时学习。多人分属两边、每组有独立决策记录的能力仍待核实。[ORNL 项目说明](https://github.com/ORNL/cyberwheel) |
| **gym-idsgame** | 作者将核心模型明确定义为两个玩家的 Markov game，可作为每方共同提交一个决定的抽象对照。[作者说明](https://github.com/Kim-Hammar/gym-idsgame/blob/master/README.md) |
| **CSLE 的 optimal-stopping game** | 该具体博弈是一个攻击者与一个防守者。CSLE 还包含其他环境，这一结论只适用于该游戏。[原论文](https://arxiv.org/abs/2205.14694) · [平台目录](https://kim-hammar.github.io/csle/) |
| **CMARL-ACD 的 NASim 扩展** | 作者展示同局双方策略共同学习并面对有噪声的告警。公开说明没有给出同侧多个独立席位或 subteam 的证据。[研究组说明](https://github.com/cyb3rlab/CMARL-ACD/blob/main/README.md) |
| **CyberBattleSim** | 官方基准描述抽象网络里一方行动、守方观察并响应。现有说明不足以证明两侧均可增设独立决策成员。[微软项目说明](https://github.com/microsoft/CyberBattleSim/blob/main/docs/quickintro.md) |
| **YAWNING TITAN** | 官方目标是评估蓝方对概率型红方的防守表现。适合保留作固定对手的对照，双方可学习或可扩人数尚未证实。[Dstl 文档](https://dstl.github.io/YAWNING-TITAN/) |
| **NeSSi²** | 有基于 agent 的网络仿真及检测组件。作者展示的是组件和检测能力，目前没有据此确认两个有组织、有独立决策席位的队伍。[作者的 AAMAS 演示论文](https://aamas.csc.liv.ac.uk/Proceedings/aamas2011/papers/DM15.pdf) |

## 人类团队与历史档案

| 平台或演习 | 对 swarm 研究能提供什么 |
|---|---|
| **KYPO / Cyber Czech 2019** | 一支专家红队面对 5 支各有 4 人的蓝队，公开事后网络流和日志。可校准如何从对局记录辨认双方响应，网络来源本身不能定位到实际提议者。[原始数据论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC7300108/) |
| **Locked Shields 2012** | 官方复盘记载 40 名红方成员面对 9 支蓝队，每支蓝队有相似的自有网络。适合研究组织与跨组协作的尺度。40 是全体红方人数，不能当作每场红蓝对局的席位数。[CCDCOE 官方复盘](https://ccdcoe.org/library/publications/cyber-defence-exercise-locked-shields-2012-after-action-report/) |
| **UCSB iCTF** | 多支人类队伍同场，传统赛制每队都需维持自身服务，同时与其他队伍竞争。可研究团队级相互响应，赛制与专职红对专职蓝不同。公开赛事和队伍计分没有直接解决个人归因。[主办方赛制与历届记录](https://ictf.cs.ucsb.edu/) |

本轮资料分别支持多人同场、公开轨迹、或队中分组。尚未找到同时覆盖固定红蓝 **16 对 16**、双方自由形成 subteam，以及可对齐组内决定与对手响应的公开逐局记录。小规模论文和源码中的可配置人数都保留为候选依据。实际吞吐、动作时序是否公平、共同决策耗时以及原始事件能否逐一归因，目前没有新测量值。
