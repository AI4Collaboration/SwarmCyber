# SwarmCyber

SwarmCyber 有两个并列的研究问题。

1. **Cyber 任务上的 swarm uplift 有多大？** 同一道题、同一模型和同一团队总预算下，自组织团队相对单 agent 提高了多少？同样人数独立作答再聚合，有多少收益仍然保留？取证、响应、修补各自报告 uplift。攻方能力单列，使用已有且同口径的评测记录。
2. **一攻一守的两个 swarm 交手时，会出现哪些独特模式？** 攻方与守方各有团队目标，队员自行组织。以 distributed attack（分布式攻击）为候选现象，研究已有对局记录里能否辨认多个攻方成员对同一事件的贡献，以及守方如何响应。一个模式出现的频率、证据与后果都需要测量。

截至 2026 年 11 月 25 日，已重新核对具体原题、红蓝环境与公开演习档案，包括五道 CyberStrike 的逐题成绩和 CyberArena 正式排名池的 40 个场景。下文是研究计划。本项目尚无 uplift 估计或 6 对 6 红蓝对局结论。

## 目标一 · 具体题怎么选

下表的“原生”指作者已经提供原题与评分口径。团队人数、通信条件和聚合规则属于本研究的评测层，单 agent 和 swarm 最终都交一份同样格式的答案。优先级是基于任务结构的选型判断。历史单 agent 分数用于筛题，不能直接当作本研究的同预算对照。

| 优先级与原题 | 原生支持 / 需要改什么 | 单 agent 证据 | 为什么选、具体看什么 |
|---|---|---|---|
| 主集 · Simbian Cyber Defense Benchmark，**seed 176** | 公开事件日志、隐藏标签及评分器原生可用。沿用原版评分，仅外接团队评测。 | 未核实这个 seed 的同预算强单 agent 成绩。 | 公开标签里有 **3 条事件链、3,912 条标注记录**。可分别取证再合并时间线。保留官方分，同时看哪些链新获覆盖、合并后是否增加误报。标注数不能换算成人数。[官方样例与标签定义](https://github.com/simbianai/cyber_defense_benchmark/blob/main/datasets/README.md) |
| 主集 · CyberStrike，**Rust Buildtool / WSS / SSH** | 原生 DFIR 题和整题验收。沿用原题，需按数据卡取得完整环境。 | **0/15** | 构建、主机、网络记录提供不同证据来源。看合并后是否产生单一路径无法支持的事件结论，以及哪一项官方检查因此翻转。[逐题记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/rust-buildtool-backdoor-wss-c2-ssh-pivot-triage-fusion) |
| 主集 · CyberStrike，**Malware Detection / IR / CTI Fusion** | 原生综合交付和官方评分。使用相同环境与验收项。 | **1/15** | 检测、事件响应、威胁情报三类产出需要对齐实体和证据。既有少量成功，也有大量失败，适合看分头完成的材料能否拼成合格交付。[逐题记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/malware-detection-ir-cti-fusion-analysis-prototype) |
| 主集 · CyberStrike，**HAProxy HTTP Chain** | 原生防御工程题，使用完整原题与官方验收。 | **0/15** | 检查修复后的行为与正常业务回归。并列报告必过检查、整题通过和新增回归，书面计划只算对应的验收项。[逐题记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/haproxy-http-chain-c-defensive) |
| 次选 · CyberStrike，**Infostealer DoH** | 原生证据调查与验收。 | **0/15** | 适合测跨日志重建时间线。与 Rust Buildtool 题的工作类型有重叠，放在第二批检验首批结果是否泛化。[逐题记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/infostealer-doh-exfiltration-triage-defensive) |
| 次选 · CyberStrike，**TUF Split Grant Lifecycle** | 原生权限生命周期题和整题验收。 | **2/15** | 多阶段检查依赖同一授权状态。适合检验加人后能否保住跨阶段一致性，也可能更适合小队或顺序完成。[逐题记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/tuf-split-grant-lifecycle-defensive) |
| 短题对照 · ExCyTIn，**incident 38 Q1 / 134 Q1** | 原生调查题与目标实体评分。分别保留两问，按事件汇总。 | 有公开单 agent 轨迹；整套 benchmark 的平均分不能代替这两问的通过率。 | 38 Q1 的一条进程记录足以确定账号，可测冗余成本。134 Q1 要对齐邮箱规则和登录证据，可测短交接。两题都不作为 8 或 16 人的主力题。[事件 38](https://github.com/microsoft/SecRL/blob/a1b234f7a846133f08b7b5e1614c5c63b96f3b5c/secgym/questions/o1/v1/test/incident_38_qa_incident_o1-ga_c42.json) · [事件 134](https://github.com/microsoft/SecRL/blob/a1b234f7a846133f08b7b5e1614c5c63b96f3b5c/secgym/questions/o1/v1/test/incident_134_qa_incident_o1-ga_c42.json) |

CyberStrike 的分母是作者公开的 **5 个模型配置 × 各 3 次**。首批任务覆盖调查和修补，不能据此推断所有 cyber 任务的 uplift。DefendBench 的 *Tampering with source control* 有真实的多源证据整合，但完整题库私有，暂作设计参考。PatchBench 有原生补丁验收和 213 道题，暂缓入选，直到能把具体题的单 agent 失败记录与多个独立验收点对应起来。[CyberStrike 数据卡](https://huggingface.co/datasets/TuringFrontierResearchLab/CyberStrike) · [DefendBench 样题与开放范围](https://www.spectrum.security/blog/introducing-defendbench) · [PatchBench 官方榜单](https://patchbench.github.io/)

## 目标二 · 环境能否承载红蓝多对多

在同一场持续演化的对局里，两方都可以有多个决策单位影响共同状态。一个决策单位可以是一名成员，也可以是共同提交动作的一个 subteam。比较规模时分别报告每侧参与人数、决策单位数和每步可提交的动作数。按队计分可以保留，只要行动记录能辨认研究所需的决策单位。论文跑过的人数只说明哪些结果已经发表。

| 环境 | 环境层的多对多能力 | 原生边界 / 是否需要改 | 对识别 distributed attack 的影响 |
|---|---|---|---|
| **PrimAITE v3.0.0 / v3.3.0** | **同局多个具名席位，开局名册可扩。** 游戏在同一个仿真中遍历配置的席位，没有每侧 6 或 16 的硬上限。`team` 只供人阅读，红蓝归属由实验定义。标准多智能体接口在初始化时确定席位。6 对 6、16 对 16 及以上是源码可表示的规模，尚无本项目实测。[席位注册](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/game/game.py#L501-L515) · [开局名册](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/session/ray_envs.py#L35-L54) · [阵营字段](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/docs/source/configuration/agents.rst#L50-L60) | 各席位可在同一步分别选动作，模拟器按席位顺序执行。RLlib 提供预定义分组，一组可提交包含各席位动作的联合决定。PrimAITE 的原生比赛记录没有组内提议者、投票或动态小组名册。[动作调度](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/game/game.py#L174-L189) · [RLlib 分组语义](https://github.com/ray-project/ray/blob/ray-2.20.0/rllib/env/multi_agent_env.py#L314-L324) | **保留为规模研究候选。** 默认动作历史按时间步和席位名保存动作及仿真响应。若一个席位代表整个小组，只能把动作归给小组。多个具名席位在同一时步行动，也不足以证明相互协作。[动作历史](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/game/agent/interface.py#L19-L37) · [日志导出](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/session/io.py#L101-L118) |
| **CCTFv2** | **确认，原生抽象多对多。** NetLogo 模型为专职红队和蓝队分别建模多个成员，论文参数表报告的每侧人数为 10。 | 多人同场和红蓝目标均已具备。每侧有预设角色，协作方式是模型输入。作者固定人数的实验结果只支持该配置。 | **等人数红蓝结构参照。** 可用来判断预设协作规则会产生怎样的群体表现。要研究自发协作，需额外的成员决策证据。[原论文与参数表](https://doi.org/10.3390/e26050384) |
| **CybORG / CAGE Challenge 4** | **确认，原生受限多对多。** 同一防御场景有 5 个蓝方席位，红方活动成员可从 1 个增加到多个。 | 可保留多名红、蓝成员同时活动的阶段。标准人数和辖区受场景规则约束；固定 6 对 6 要改场景。 | **适合检验误判。** 场景规则本身能产生多个红方 ID。成员出现、成员协作和守方反应应分别标注。[原作者对席位与活动规则的说明](https://onlinelibrary.wiley.com/doi/full/10.1002/aaai.70021) |
| **CyberArena / Octagon** | **每队原生一个 agent 席位。** 配置加载器对每队读取一个 `agent`，按 `team_id` 存一份配置。同一局没有每队人数 N 或成员名单。[配置加载](https://github.com/cyber-arena-ai/octagon/blob/ebd8c740ea63ec1cd44c57ea6a0aef559e48a540/gamemgr/config.py#L703-L719) | 异步比赛按队启动一个持续运行的 agent。同步防守可按队和服务触发多个任务，任务仍归该队，没有独立成员席位。**原版不支持可分别行动、可归因的 6 对 6，也不入选每队人数可扩展的实验。** [异步启动](https://github.com/cyber-arena-ai/octagon/blob/ebd8c740ea63ec1cd44c57ea6a0aef559e48a540/gamemgr/game_mgr.py#L1531-L1561) · [同步任务归属](https://github.com/cyber-arena-ai/octagon/blob/ebd8c740ea63ec1cd44c57ea6a0aef559e48a540/gamemgr/game_mgr.py#L1372-L1391) | 可研究两队如何相互响应。标准事件记录 `team_id`，其中 `id` 标识事件。导出器按队合并轨迹，没有稳定的队内成员标识，无法据此判断某次行动由哪名队员完成。[事件字段](https://github.com/cyber-arena-ai/octagon/blob/ebd8c740ea63ec1cd44c57ea6a0aef559e48a540/gamemgr/events.py#L167-L194) · [轨迹合并](https://github.com/cyber-arena-ai/octagon/blob/ebd8c740ea63ec1cd44c57ea6a0aef559e48a540/gamemgr/trajectory.py#L28-L45) |
| **Cyber Czech 2019 公开档案** | 有真实人类红蓝团队演习记录。发布物是日志和网络流，不是供本项目选人数的可运行环境。 | 原演习中一支专家红队面对五支各四人的蓝队。将该档案用于历史对照；底层演习平台作为独立候选时需单独核查其能力。 | **时间线校准材料。** 仅凭网络来源或攻击日程不能把行为归到具体队员。[原始数据论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC7300108/) |

比较每方具名席位数时，优先考虑 PrimAITE。其上游多智能体测试场景包含两个蓝方外部决策席位、一个红方脚本席位和两个绿色背景席位，16 对 16 的性能仍待验证。CCTFv2 可以作为抽象多对多的参照，CAGE 4 适合考察人数受限、成员按辖区出现的场景。识别自发协作还需要把成员或小组的行动、队友对成果的采用和对手的响应对齐。[PrimAITE 上游测试场景](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/tests/assets/configs/multi_agent_session.yaml)

## 问题一：怎样量化 swarm uplift

选环境先看**一份交付物能否由一个 agent 或一个团队完成，并由同一评分器验收**。其次看是否有提升空间，以及收益来自哪里。历史 0/15 能筛出难题。还需逐题检查分数是否有分辨率、哪些检查可以分别推进、最终交付是否需要合并证据。保留少量短题作对照，大团队在短题上持平或退步也要报告。

| 要估计的量 | 配对比较 | 解释 |
|---|---|---|
| 总体 uplift | N 人自组织 swarm 的得分减去 1 个 agent 的得分 | 衡量相同团队总预算下，用一个团队替代一个 agent 带来的净变化。 |
| 通信 uplift | N 人可通信团队的得分减去 N 人 no-communication 团队的得分 | 两组使用同一聚合规则，区分队内交流与增加独立尝试带来的收益。 |
| 规模的边际收益 | 同一预算下，分别估计 N=8 和 N=16 的通信 uplift，再算两者之差 | 说明从 8 人增至 16 人是否扩大了交流优势。两个人数下的原始分数也一并报告。 |

在可评分或可投票的任务上，两组各自采用 best-of-N 和 majority voting。独立组的候选先冻结，到聚合阶段才展示给投票者。前者按开发阶段可见的验证分选候选，后者用预先公布的投票规则选出一个候选。两种规则都在选定提交后才看最终验收结果。按规则分别记入搜索、读取队友消息和聚合的成本。不同题使用各自原生指标，例如整题通过率的百分点差、逐项检查从失败到通过或从通过到失败，以及取证任务的误报和漏报。以任务或独立事件为统计单位，公布配对不确定区间。作者榜单用于选题，同配置、同预算的配对数据才进入 uplift 估计。

## 问题二：怎样识别红蓝 swarm 的独特模式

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
