# SwarmCyber

## Setting 1 · Swarm uplift

**同一份资源交给单个 agent 或一个自组织团队，完成同一任务的得分相差多少？**

- 两者应有**相同的任务权限、交付格式和评分器**。优先选仍有提分空间、可以分头调查、又需要合并证据的任务。例如，两个小组各找到半条事件链，把它们对齐才算完成一次正确归因。
- 固定模型、团队总预算和可提交动作数。场景有对手时固定其策略，有随机性时按种子配对。N 人 swarm 与单 agent 的分差衡量**总 uplift**。同为 N 人且使用相同聚合规则时，开放通信与 no-communication 的分差衡量**通信 uplift**。适合聚合候选答案的题目分别用 best-of-N 和 majority voting 比较。

## Setting 2 · Swarm battle

**两个自组织团队在同一局相遇，一方的行动怎样改变了另一方的选择，又带来什么后果？**

- 双方都能影响**同一个持续变化的环境**，各自根据可见信息决策。成员可以自行形成 subteam，共同提交动作。评估 6 对 6、16 对 16 时，分别记录每侧人数、决策小组数和每步动作数，并检查各组是否有不同的证据、工作对象或取舍。每侧 16 人分成 4 组、每组提交一次，就是 16 名参与者和 4 次行动机会。
- 以**整场对局**为单位，对齐 A 组行动、环境状态变化、B 组下一次决策前看到的信息、B 的选择及其后果。要判断 B 是否因 A 而改选，还需比较相同先前状态下没有该变化时 B 的选择。要判断分布式攻防是否为双 swarm 特有或在双 swarm 中更常见，还需比较仅一侧为 swarm 的对局。

## Swarm uplift 候选 benchmark

| Benchmark 与现成任务 | 单 agent 和 swarm 如何同题计分 | 哪些工作值得分头做 |
|---|---|---|
| **Simbian Cyber Defense Benchmark · seed 176** | 同一份事件报告按官方标签评分。 | 有 3 条事件链和 3,912 条标注记录。可比较跨链覆盖、关联正确率和误报。该 seed 的同预算单 agent 成绩待测。[样例与标签](https://github.com/simbianai/cyber_defense_benchmark/blob/main/datasets/README.md) |
| **CyberStrike · Rust Buildtool / WSS / SSH、Malware Detection / IR / CTI Fusion、Infostealer DoH** | 使用原题逐项验收和整题通过率。作者公开记录依次为 0/15、1/15、0/15。 | 主机、网络和事件响应证据可以独立审阅，最终时间线需要合并。原作者的 15 次来自 5 个模型配置，各 3 次。[三道原题与基线](docs/tasks-and-methods.md) |
| **CyberStrike · HAProxy HTTP Chain、TUF Split Grant Lifecycle** | 完整修复验收，作者记录分别为 0/15、2/15。 | 前者能分别检查修复与正常业务回归，后者能检查多个阶段的授权状态一致性。保留每个检查的得失。[原题与验收依据](docs/tasks-and-methods.md) |
| **PrimAITE v3 · Data Manipulation / Data Manipulation MARL** | 固定脚本对手，在同一配置内比较蓝方团队的数据库完整性和两名正常用户的服务结果，每局对同一业务结果只计一次。 | 有完整性核查和服务连续性评估两类工作。MARL 示例两个蓝方的观测配置、78 项动作映射、奖励均相同。两份 YAML 还有其他差异，跨文件分差不能直接用作 uplift。[单席位原题](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/config/_package_data/data_manipulation.yaml) · [MARL 原题](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/config/_package_data/data_manipulation_marl.yaml) |
| **MAL Simulator · coreLang Demo 1** | 固定对手策略，对同一批应用的状态按固定权重计分。 | 112 个模型资产中有 13 个应用单独计分。适合检验多个小组能否改善覆盖和优先级选择。6 人、16 人是否比小队更好尚无数据。[场景配置](https://github.com/mal-lang/malsim-scenarios/blob/0e619726cd2ec4f13305e4ae9c33b1e3b1a21fa3/scenarios/coreLang/demo1/demo1_scenario.yml) |
| **ExCyTIn-Bench · incident 38 Q1 / 134 Q1** | 同题同答案格式，按原题评分。 | 短题对照。可测额外讨论是否带来收益或退步，工作量不足以预设大团队优势。[两道原题](docs/tasks-and-methods.md) |

## Swarm battle 候选 benchmark

| 环境与现成场景 | 扩到 6 对 6、16 对 16 后，各组有何取舍 | 日志能把对手响应归因到哪一步 |
|---|---|---|
| **MAL Simulator · coreLang Demo 1** | **分组 battle 候选。** 原版 1 红、1 蓝。两侧面对 13 个单独计分的应用，目标权重有差异，可考察小组是否自行分配关注范围。6 人分成少数小组有结构依据。16 人仍可分组，但 13 个目标没有证明每侧 16 个独立决定都有价值。 | 同一步可按席位定位生效的状态变化。接口还返回各席位下一步的观测。原生结果记录没有保存完整的决策依据，需结合对照才能判断对手是否因此改选。[原场景](https://github.com/mal-lang/malsim-scenarios/blob/0e619726cd2ec4f13305e4ae9c33b1e3b1a21fa3/scenarios/coreLang/demo1/demo1_scenario.yml) · [并行接口返回值](https://github.com/mal-lang/mal-simulator/blob/e416f83da2bfa9a34a3344672ac121193f6a71f7/malsim/envs/graph/graph_env.py#L304-L343) |
| **MAL Simulator · Network/App/Data** | **小规模日志校验场景。** 同一模型有 5 个资产，原版双方各一席。适合检验对局记录的含义，尚无支持 6 或 16 个不同小组任务的证据。 | 上游测试明确检查一方的生效动作是否进入对方当步状态，并分别核对动作和回报。它没有检验对方因这次变化而改选。[上游测试断言](https://github.com/mal-lang/mal-simulator/blob/e416f83da2bfa9a34a3344672ac121193f6a71f7/tests/envs/test_example_scenarios.py#L64-L84) |
| **PrimAITE v3 · Data Manipulation MARL** | **需改场景。** 原版 1 个脚本红方、2 个蓝方、2 个背景用户。两蓝共享业务目标，红方没有独立小组目标或有效对抗评分。直接扩席位，没有证据支持每侧 6 或 16 份不同工作。 | 动作历史有席位、时间步、请求和响应。原题关闭逐步全局快照，默认行动日志也没有对手决策前看到的局部观测。[原场景](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/config/_package_data/data_manipulation_marl.yaml) · [动作历史字段](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/blob/5e5fbf50c31caba86a39a466656aae898cd0c946/src/primaite/game/agent/interface.py#L19-L39) |
| **CybORG · CAGE 4** | **辖区分工候选。** 标准场景有 5 个蓝方席位和多个可活动的红方席位。辖区提供不同工作，标准人数不等于固定 6 对 6 或 16 对 16。 | 可区分成员与辖区，还要区分对手响应、场景自动激活成员和共同外部事件。[环境论文](https://doi.org/10.1002/aaai.70021) |
| **CCTFv2** | **预设分工对照。** 现成配置为 10 对 10；角色配比、报告延迟可变。适合研究既定分工如何影响对局，自由形成 subteam 需另有证据。 | 有团队表现和预设沟通规则。公开材料未确认每名成员的完整逐步决策轨迹。[原论文与表 1](https://doi.org/10.3390/e26050384) |

截至 2026 年 11 月 25 日，本项目尚未运行上述规模实验。六个现成场景的静态对比、未入选场景和对手决策归因边界见[场景核查](docs/environment-survey.md#六个现成场景的静态对比)。其他候选和既有评测依据见[20 项环境调查](docs/environment-survey.md)与[逐题依据及评测方法](docs/tasks-and-methods.md)。
