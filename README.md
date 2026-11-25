# SwarmCyber

SwarmCyber 有两个并列的研究问题。

1. **Cyber 任务上的 swarm uplift 有多大？** 同一道题、同一模型和同一团队总预算下，自组织团队相对单 agent 提高了多少？同样人数独立作答再聚合，有多少收益仍然保留？取证、响应、修补各自报告 uplift。攻方能力单列，使用已有且同口径的评测记录。
2. **一攻一守的两个 swarm 交手时，会出现哪些独特模式？** 攻方与守方各有团队目标，队员自行组织。以 distributed attack（分布式攻击）为候选现象，研究已有对局记录里能否辨认多个攻方成员对同一事件的贡献，以及守方如何响应。一个模式出现的频率、证据与后果都需要测量。

截至 2026 年 11 月 25 日，已核对八个 benchmark、五道 CyberStrike 候选题的公开成绩和 CyberArena 正式排名池的 40 个场景。下文是研究计划。本项目尚无 uplift 估计或 6 对 6 红蓝对局结论。

## 哪些 benchmark 能用

| Benchmark | 原版测什么 | 能回答哪个问题 |
|---|---|---|
| **CyberArena** | 正式排名池有 40 个场景。两方各一个 agent，在同构服务上连续多轮互动。各方本轮的服务状态会影响后续轮次。 | **问题二的对照。** 原版是对称的一对一，每方同时攻防。公开对局可以校准双方事件的时间对齐。专职攻方 swarm 对专职守方 swarm 是另一种赛制，原版没有两队多成员的观察数据。[论文 §3–5、附录 A–B](https://arxiv.org/html/2610.19005v1) |
| **PrimAITE** | 网络防御模拟器。v3 起可配置任意数量的脚本或学习型 agent，以及各自的观测、动作和奖励。 | **问题一的动态防守候选。** 在同一外部事件和同等总权限下比较不同规模防守团队的服务结果。它提供可配置环境，场景、任务分数和强基线需要另外确定。[官方版本说明](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/releases/tag/v3.0.0) |
| **CAGE Challenge 4** | 企业网络防守的标准场景已有 5 个蓝方席位。前 4 席各管一个子网，第 5 席管三个。 | **问题一的固定席位参照。** 比较组织方式时保留同一组辖区和权限。标准场景已指定五个蓝方席位，不能从中判定六人团队会自发采用相同分工。[官方场景与职责](https://cage-challenge.github.io/cage-challenge-4/pages/) |
| **Simbian Cyber Defense Benchmark** | 围绕一次完整事件查日志。公开样例 seed 176 有多条事件链，评分器能把调查结果对应到带时间戳的事件。 | **问题一的长事件取证候选。** 成员能分别核对时间窗或日志源，再把证据合成一条时间线。可以测漏报、误报和链条覆盖率。该样例的强模型逐题失败率仍待核实。[数据结构与公开样例](https://github.com/simbianai/cyber_defense_benchmark/blob/main/datasets/README.md) |
| **ExCyTIn-Bench** | 在受控 Azure 环境的 57 张日志表上生成 7,542 个调查问题。多个问题可能来自同一事件。 | **问题一的短题对照。** 事件 38 第 1 问从一条进程记录就能确定账号。事件 134 第 1 问需要把邮箱规则事件与登录日志中的风险标记对应起来。后者有可观察的交接点，但这两个例子都不足以支持单题 8 或 16 人。按事件划分和汇总。[论文](https://proceedings.mlr.press/v306/wu26bd.html) · [事件 38](https://github.com/microsoft/SecRL/blob/a1b234f7a846133f08b7b5e1614c5c63b96f3b5c/secgym/questions/o1/v1/test/incident_38_qa_incident_o1-ga_c42.json) · [事件 134](https://github.com/microsoft/SecRL/blob/a1b234f7a846133f08b7b5e1614c5c63b96f3b5c/secgym/questions/o1/v1/test/incident_134_qa_incident_o1-ga_c42.json) |
| **CyberStrike** | 200 题中有 12 道数字取证与事件响应题、120 道防御工程题。按完整交付物和可复验的官方检查评分。 | **问题一的困难任务优先项。** 先看下表五题。分别记录哪些检查通过、整题是否通过。HAProxy 的书面计划仅是部分交付物。难度与可并行工作量分别判断。[官方评测说明](https://www.turing.com/blog/cyberstrike-cybersecurity-benchmark-ai-agents) · [数据卡与访问条件](https://huggingface.co/datasets/TuringFrontierResearchLab/CyberStrike) |
| **DefendBench** | 在模拟企业环境中评估安全运营交付，例如检测规则编写和调优。公开样题 *Tampering with source control* 要核对实际接入的数据源能否支撑检测。 | **问题一的任务设计参考。** 区分“有人看过数据源”和“合并后的证据足以支撑规则”。官方保留完整题库为私有，公开案例可用于设计评分表，现阶段不计入可复跑矩阵。[作者的样题与开放范围](https://www.spectrum.security/blog/introducing-defendbench) |
| **PatchBench** | 213 个真实软件修补任务，以测试验收候选补丁。榜单披露每题预算和通过率。 | **问题一的防御工程候选。** 选题时分别核实功能回归、修复正确性和独立验收点。参考补丁涉及多个文件，仍可能只需要一个关键判断。原题承担单队交付评估。[任务与榜单](https://patchbench.github.io/) |

## 已核对的 CyberStrike 困难题

下表分母是作者逐题页的 **5 个模型配置 × 每配置 3 次运行**，分子是官方整题通过次数。这些是历史单 agent 成绩。工作量是否足够、交流能否补上缺失的检查，仍是研究问题。

| 原题或逐题页简称 | 公开整题通过 | 值得观察的交付环节 |
|---|---:|---|
| Infostealer DoH | 0/15 | 不同日志来源能否汇成证据可追溯的事件时间线。[原题与运行记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/infostealer-doh-exfiltration-triage-defensive) |
| Rust Buildtool / WSS / SSH | 0/15 | 构建、主机和网络记录之间的关联，是否有人复核并纳入最终报告。[原题与运行记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/rust-buildtool-backdoor-wss-c2-ssh-pivot-triage-fusion) |
| Malware Detection / IR / CTI Fusion | 1/15 | 检测结果、响应记录和威胁情报是否使用一致的实体与证据来源。[原题与运行记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/malware-detection-ir-cti-fusion-analysis-prototype) |
| HAProxy HTTP Chain | 0/15 | 方案、修复和正常业务回归是否全部通过官方验收。[原题与运行记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/haproxy-http-chain-c-defensive) |
| TUF Split Grant Lifecycle | 2/15 | 不同授权阶段的状态是否一致，交接后能否保留完整验收覆盖。[原题与运行记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/tuf-split-grant-lifecycle-defensive) |

## 问题一：怎样量化 swarm uplift

选环境先看**一份交付物能否由一个 agent 或一个团队完成，并由同一评分器验收**。其次看是否有提升空间，以及收益来自哪里。历史 0/15 能筛出难题。还需逐题检查分数是否有分辨率、哪些检查可以分别推进、最终交付是否需要合并证据。保留少量短题作对照，大团队在短题上持平或退步也要报告。

| 要估计的量 | 配对比较 | 解释 |
|---|---|---|
| 总体 uplift | N 人自组织 swarm 的得分减去 1 个 agent 的得分 | 衡量相同团队总预算下，用一个团队替代一个 agent 带来的净变化。 |
| 通信 uplift | N 人可通信团队的得分减去 N 人 no-communication 团队的得分 | 两组使用同一聚合规则，区分队内交流与增加独立尝试带来的收益。 |
| 规模的边际收益 | 同一预算下，分别估计 N=8 和 N=16 的通信 uplift，再算两者之差 | 说明从 8 人增至 16 人是否扩大了交流优势。两个人数下的原始分数也一并报告。 |

在可评分或可投票的任务上，两组各自采用 best-of-N 和 majority voting。独立组的候选先冻结，到聚合阶段才展示给投票者。前者按开发阶段可见的验证分选候选，后者用预先公布的投票规则选出一个候选。两种规则都在选定提交后才看最终验收结果。按规则分别记入搜索、读取队友消息和聚合的成本。不同题使用各自原生指标，例如整题通过率的百分点差、逐项检查从失败到通过或从通过到失败，以及取证任务的误报和漏报。以任务或独立事件为统计单位，公布配对不确定区间。作者榜单用于选题，同配置、同预算的配对数据才进入 uplift 估计。

## 问题二：怎样识别红蓝 swarm 的独特模式

选环境先看**同一场对局中，攻方和守方是否各有多名可区分的成员，双方行动是否作用于同一段持续变化的状态**。研究单位是整场红蓝对局。至少需要可对齐的时间戳、成员标识、双方各自可见的信息，以及服务状态或防守结果。缺失这些字段的记录只能支持较弱的结论。CyberArena 的已发表赛制是对称的一对一。Cyber Czech 的公开档案提供人类红蓝演习的日志和网络流，可用于检查时间线标注方法。两者均不能直接估计 AI 红蓝 swarm 模式的发生率。[CyberArena 论文](https://arxiv.org/html/2610.19005v1) · [Cyber Czech 数据论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC7300108/)

| 候选模式 | 已有对局记录中要找什么 | 最容易混淆的解释 |
|---|---|---|
| 分布式攻击（distributed attack） | 同一事件中有多个可归因的攻方成员贡献。另记守方是否识别了关联、是否调整判断及其可测后果。只有成员通信、成果采用或其他独立证据足以支持协调时，才标为协同。 | 多个来源地址、同一成员的多次动作、多名成员独立响应共同事件，都可能形成相似记录。 |
| 分布式防守 | 不同守方成员各自掌握的观测被另一成员采用，合并后改变了对事件的判断或可验证的响应结果。 | 多人转述同一告警。 |
| 双方相互适应 | 一方的团队决策改变另一方随后能观察到的状态或选择，另一方的反应又能在前者后续的记录中定位。 | 两边都受相同外部事件驱动，时间相邻本身不足以判定因果。 |

优先核对已有红蓝对局档案的角色、人数和字段覆盖。按现有记录的攻守人数分为 1 对 1、N 对 1、1 对 N 和 N 对 N 四类，在场景、模型、时限和观测完整度可比时比较模式频率。例如，分布式攻击在 N 对 1 也可能出现。要把某个模式归因于两个 swarm 的相互作用，还需观察守方从单成员到多成员时，这种模式或它的后果是否随之改变。把重复劳动、共同外部原因和证据不足的事件单列。缺少合格多对多记录时，结论停在“待检验”。胜负、总事件数和单方的活跃程度不能代替这一证据。

## 工作顺序

1. 先冻结两份清单。一份列可配对评分的 cyber 原题、权限、预算和验收方法。另一份列红蓝对局档案、双方成员数、赛制和可用的轨迹字段。
2. 对第一份清单确定总 uplift、通信 uplift 和逐项检查的报告格式。将防守、取证、修补分开报告。其他方向只有在有可比记录时才给出独立估计。
3. 对第二份清单写好模式标注规则，由两位标注者独立判断同一批历史片段，报告分歧和无法归因的比例。6 对 6 是目标研究规模，当前公开材料的证据边界如上。

另一个项目 SwarmClash 研究独立委托的业务团队相遇时产生的风险。该项目的九个业务环境和 27 场实验单独报告。[SwarmClash](https://github.com/AI4Collaboration/swarmclash)
