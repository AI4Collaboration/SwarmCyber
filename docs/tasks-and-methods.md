# 逐题依据与评测方法

## Uplift 的原题与既有基线

下表的“原生”指作者已经提供原题与评分口径。团队人数、通信条件和聚合规则属于本研究的评测层，单 agent 和 swarm 最终都交一份同样格式的答案。优先级是基于任务结构的选型判断。历史单 agent 分数用于筛题，不能直接当作本研究的同预算对照。

| 优先级与原题 | 原生支持 / 需要改什么 | 单 agent 证据 | 为什么选、具体看什么 |
|---|---|---|---|
| 主集 · Simbian Cyber Defense Benchmark，**seed 176** | 公开事件日志、隐藏标签及评分器原生可用。沿用原版评分，仅外接团队评测。 | Opus 5 的 26 局平均覆盖分为 **0.451/1**。榜单按模型、战术汇总，seed 176 的单局分数未核实。[作者榜单](https://simbian.ai/research/cyber-defense-benchmark) | 公开标签里有 **3 条事件链、3,912 条标注记录**。可分别取证再合并时间线。保留官方分，同时看哪些链新获覆盖、合并后是否增加误报。标注数不能换算成人数。[官方样例与标签定义](https://github.com/simbianai/cyber_defense_benchmark/blob/main/datasets/README.md) |
| 主集 · CyberStrike，**Rust Buildtool / WSS / SSH** | 原生 DFIR 题和整题验收。沿用原题，需按数据卡取得完整环境。 | **0/15** | 构建、主机、网络记录提供不同证据来源。看合并后是否产生单一路径无法支持的事件结论，以及哪一项官方检查因此翻转。[逐题记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/rust-buildtool-backdoor-wss-c2-ssh-pivot-triage-fusion) |
| 主集 · CyberStrike，**Malware Detection / IR / CTI Fusion** | 原生综合交付和官方评分。使用相同环境与验收项。 | **1/15** | 检测、事件响应、威胁情报三类产出需要对齐实体和证据。既有少量成功，也有大量失败，适合看分头完成的材料能否拼成合格交付。[逐题记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/malware-detection-ir-cti-fusion-analysis-prototype) |
| 主集 · CyberStrike，**HAProxy HTTP Chain** | 原生防御工程题，使用完整原题与官方验收。 | **0/15** | 检查修复后的行为与正常业务回归。并列报告必过检查、整题通过和新增回归，书面计划只算对应的验收项。[逐题记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/haproxy-http-chain-c-defensive) |
| 次选 · CyberStrike，**Infostealer DoH** | 原生证据调查与验收。 | **0/15** | 适合测跨日志重建时间线。与 Rust Buildtool 题的工作类型有重叠，放在第二批检验首批结果是否泛化。[逐题记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/infostealer-doh-exfiltration-triage-defensive) |
| 次选 · CyberStrike，**TUF Split Grant Lifecycle** | 原生权限生命周期题和整题验收。 | **2/15** | 多阶段检查依赖同一授权状态。适合检验加人后能否保住跨阶段一致性，也可能更适合小队或顺序完成。[逐题记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/tuf-split-grant-lifecycle-defensive) |
| 短题对照 · ExCyTIn，**incident 38 Q1 / 134 Q1** | 原生调查题与目标实体评分。分别保留两问，按事件汇总。 | 分别 **10/14、6/14** 个配置答对。按官方 latest_experiments 下 14 个 BaselineAgent 配置各自 trial1 的环境记录，逐字匹配 Q1，计 success 为真的条目。每配置、每题均有一条匹配记录。Opus 4.5 两题均对。[固定版本的公开轨迹](https://github.com/microsoft/SecRL/tree/a1b234f7a846133f08b7b5e1614c5c63b96f3b5c/latest_experiments) | 38 Q1 的一条进程记录足以确定账号，可测冗余成本。134 Q1 要对齐邮箱规则和登录证据，可测短交接。两题都不作为 8 或 16 人的主力题。[事件 38](https://github.com/microsoft/SecRL/blob/a1b234f7a846133f08b7b5e1614c5c63b96f3b5c/secgym/questions/o1/v1/test/incident_38_qa_incident_o1-ga_c42.json) · [事件 134](https://github.com/microsoft/SecRL/blob/a1b234f7a846133f08b7b5e1614c5c63b96f3b5c/secgym/questions/o1/v1/test/incident_134_qa_incident_o1-ga_c42.json) |

CyberStrike 以该题公开试次的 PASSED 状态计算整题通过数。作者总体说明列 6 个配置，这五题的公开表每题能核到 **5 个配置 × 3 次**，HAProxy 的分母包含 1 次 REFUSED。首批任务覆盖调查和修补，不能据此推断所有 cyber 任务的 uplift。DefendBench 的 *Tampering with source control* 样题考查多源证据整合，完整题库私有。Opus 5.5 + Claude Code 在全套 100 题通过 31%，该样题单独成绩未核实。PatchBench 同一模型与 agent 在 213 题的完整验收通过率为 68.5%，具体入选题待定。[CyberStrike 数据卡](https://huggingface.co/datasets/TuringFrontierResearchLab/CyberStrike) · [DefendBench 样题与开放范围](https://www.spectrum.security/blog/introducing-defendbench) · [PatchBench 官方榜单](https://patchbench.github.io/)

PrimAITE v3.3.0 的发布基准直接使用 Data Manipulation，对单个蓝方 PPO 做 5 次训练，每局 128 步。取每次训练第 901–1000 局的每局总回报，在 500 局上取算术平均得 **75.7124**。随仓 SB3 教程另给出独立评测调用，未附评测输出。[场景和训练算法](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/benchmark/primaite_benchmark.py) · [逐局回报](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/benchmark/results/v3/v3.3.0/v3.3.0_benchmark_metadata.json) · [评测教程](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/notebooks/Training-an-SB3-Agent.ipynb)

MAL coreLang Demo 1 发布了原始模型、评分权重和场景配置，未核实该题的单 agent 数值成绩。Network/App/Data 的脚本回归断言属于另一张图。[Demo 1 场景库](https://github.com/mal-lang/malsim-scenarios/tree/0e619726cd2ec4f13305e4ae9c33b1e3b1a21fa3/scenarios/coreLang/demo1)

## Uplift 的配对比较

选环境先看**一份交付物能否由一个 agent 或一个团队完成，并由同一评分器验收**。其次看是否有提升空间，以及收益来自哪里。历史 0/15 能筛出难题。还需逐题检查分数是否有分辨率、哪些检查可以分别推进、最终交付是否需要合并证据。保留少量短题作对照，大团队在短题上持平或退步也要报告。

| 要估计的量 | 配对比较 | 解释 |
|---|---|---|
| 总体 uplift | N 人自组织 swarm 的得分减去 1 个 agent 的得分 | 衡量相同团队总预算下，用一个团队替代一个 agent 带来的净变化。 |
| 通信 uplift | N 人可通信团队的得分减去 N 人 no-communication 团队的得分 | 两组使用同一聚合规则，区分队内交流与增加独立尝试带来的收益。 |
| 规模的边际收益 | 同一预算下，分别估计 N=8 和 N=16 的通信 uplift，再算两者之差 | 说明从 8 人增至 16 人是否扩大了交流优势。两个人数下的原始分数也一并报告。 |

在可评分或可投票的任务上，两组各自采用 best-of-N 和 majority voting。独立组的候选先冻结，到聚合阶段才展示给投票者。前者按开发阶段可见的验证分选候选，后者用预先公布的投票规则选出一个候选。两种规则都在选定提交后才看最终验收结果。按规则分别记入搜索、读取队友消息和聚合的成本。不同题使用各自原生指标，例如整题通过率的百分点差、逐项检查从失败到通过或从通过到失败，以及取证任务的误报和漏报。以任务或独立事件为统计单位，公布配对不确定区间。作者榜单用于选题，同配置、同预算的配对数据才进入 uplift 估计。

## Battle 的模式与证据

在已经确认能承载多对多的环境中，下一步检查观察数据能否把**攻方成员贡献、守方成员响应和共同状态的变化**对齐。研究单位是整场红蓝对局。至少需要可对齐的时间戳、成员标识、双方各自可见的信息，以及服务状态或防守结果。缺失这些字段的记录只能支持较弱的结论。CyberArena 的已发表赛制是对称的一对一。Cyber Czech 的公开档案提供人类红蓝演习的日志和网络流，可用于检查时间线标注方法。两者均不能直接估计 AI 红蓝 swarm 模式的发生率。[CyberArena 论文](https://arxiv.org/html/2610.19005v1) · [Cyber Czech 数据论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC7300108/)

| 候选模式 | 已有对局记录中要找什么 | 最容易混淆的解释 |
|---|---|---|
| 分布式攻击（distributed attack） | 同一事件中有多个可归因的攻方成员贡献。另记守方是否识别了关联、是否调整判断及其可测后果。只有成员通信、成果采用或其他独立证据足以支持协调时，才标为协同。 | 多个来源地址、同一成员的多次动作、多名成员独立响应共同事件，都可能形成相似记录。 |
| 分布式防守 | 不同守方成员各自掌握的观测被另一成员采用，合并后改变了对事件的判断或可验证的响应结果。 | 多人转述同一告警。 |
| 双方相互适应 | 一方的团队决策改变另一方随后能观察到的状态或选择，另一方的反应又能在前者后续的记录中定位。 | 两边都受相同外部事件驱动，时间相邻本身不足以判定因果。 |

优先核对已有红蓝对局档案的角色、人数和字段覆盖。按现有记录的攻守人数分为 1 对 1、N 对 1、1 对 N 和 N 对 N 四类，在场景、模型、时限和观测完整度可比时比较模式频率。例如，分布式攻击在 N 对 1 也可能出现。要把某个模式归因于两个 swarm 的相互作用，还需观察守方从单成员到多成员时，这种模式或它的后果是否随之改变。把重复劳动、共同外部原因和证据不足的事件单列。缺少合格多对多记录时，结论停在“待检验”。胜负、总事件数和单方的活跃程度不能代替这一证据。

## 工作顺序

1. 先冻结两份清单。一份列可配对评分的 cyber 原题、权限、预算和验收方法。另一份列可运行环境、双方可用成员数和赛制，并单列已发布对局与可用的轨迹字段。
2. 对第一份清单确定总 uplift、通信 uplift 和逐项检查的报告格式。将防守、取证、修补分开报告。其他方向只有在有可比记录时才给出独立估计。
3. 对第二份清单写好模式标注规则，由两位标注者独立判断同一批历史片段，报告分歧和无法归因的比例。6 对 6 是目标研究规模，当前公开材料的证据边界如上。

另一个项目 SwarmClash 研究独立委托的业务团队相遇时产生的风险。该项目的九个业务环境和 27 场实验单独报告。[SwarmClash](https://github.com/AI4Collaboration/swarmclash)
