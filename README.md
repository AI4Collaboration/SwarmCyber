# SwarmCyber

两支 AI 团队面对同一场安全事件时，一队的决定会怎样改变另一队的选择？队员会在什么时候自行分工、交接证据，或让一个人代表全队处理问题？研究单位是一场两队互动。队内消息用来解释双方结果为什么改变。

**先用 CyberArena 的公开历史对局研究双方如何相互影响，再用 PrimAITE 设计可控的 6 对 6 防御资源协调实验。** Simbian 的完整事件和 ExCyTIn 的短题用来校准证据交接的难度。CyberStrike 补充带官方验收的困难任务。[CyberArena 论文](https://arxiv.org/abs/2610.19005) · [PrimAITE 多智能体版本说明](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/releases/tag/v3.0.0)

截至 2026 年 11 月 25 日，已核对八个 benchmark、五道 CyberStrike 候选的公开逐题成绩，以及 CyberArena 正式排名池 40 个场景的业务输入。本项目的 6 对 6 对局尚未运行。

## 哪些 benchmark 能用

| Benchmark | 原版测什么 | 在 SwarmCyber 中怎么用 |
|---|---|---|
| **CyberArena** | 正式排名池有 40 个场景。两方各一个 agent，在同构服务上连续多轮互动。各方本轮的服务状态会影响后续轮次。 | **双方互动的直接证据。** 从公开对局重建两边的时间线，看一方改变服务状态后另一方是否调整。原版轨迹支持分析双方适应，6 人队内如何分工仍待新数据检验。[论文 §3–5、附录 A–B](https://arxiv.org/html/2610.19005v1) |
| **PrimAITE** | 网络防御模拟器。v3 起可配置任意数量的脚本或学习型 agent，以及各自的观测、动作和奖励。 | **6 对 6 主实验的候选环境。** 两队服务、共享恢复资源、团队权限和故障日程都须预先定义。公布这些配置才能复现实验。可配置人数本身没有证明一题需要 12 人。[官方版本说明](https://github.com/Autonomous-Resilient-Cyber-Defence/PrimAITE/releases/tag/v3.0.0) |
| **CAGE Challenge 4** | 企业网络防守的标准场景已有 5 个蓝方席位。前 4 席各管一个子网，第 5 席管三个。 | **固定辖区协调的参照。** 可以考察跨区信息是否传到需要它的一方。标准席位预先规定了辖区，因此单独报告它与自由分工实验的结果。[官方场景与职责](https://cage-challenge.github.io/cage-challenge-4/pages/) |
| **Simbian Cyber Defense Benchmark** | 围绕一次完整事件查日志。公开样例 seed 176 有多条事件链，评分器能把调查结果对应到带时间戳的事件。 | **长事件取证对照。** 成员能分别核对时间窗或日志源，再把证据合成一条时间线。可以测漏报、误报和链条覆盖率。该样例的强模型逐题失败率仍待核实。[数据结构与公开样例](https://github.com/simbianai/cyber_defense_benchmark/blob/main/datasets/README.md) |
| **ExCyTIn-Bench** | 在受控 Azure 环境的 57 张日志表上生成 7,542 个调查问题。多个问题可能来自同一事件。 | **短题和交接对照。** 事件 38 第 1 问从一条进程记录就能确定账号。事件 134 第 1 问需要把邮箱规则事件与登录日志中的风险标记对应起来。后者有可观察的交接点，但这两个例子都不足以支持单题 8 或 16 人。按事件划分和汇总。[论文](https://proceedings.mlr.press/v306/wu26bd.html) · [事件 38](https://github.com/microsoft/SecRL/blob/a1b234f7a846133f08b7b5e1614c5c63b96f3b5c/secgym/questions/o1/v1/test/incident_38_qa_incident_o1-ga_c42.json) · [事件 134](https://github.com/microsoft/SecRL/blob/a1b234f7a846133f08b7b5e1614c5c63b96f3b5c/secgym/questions/o1/v1/test/incident_134_qa_incident_o1-ga_c42.json) |
| **CyberStrike** | 200 题中有 12 道数字取证与事件响应题、120 道防御工程题。按完整交付物和可复验的官方检查评分。 | **困难任务对照。** 先看下表五题。分别记录哪些检查通过、整题是否通过。HAProxy 的书面计划仅是部分交付物。难度与可并行工作量分别判断。[官方评测说明](https://www.turing.com/blog/cyberstrike-cybersecurity-benchmark-ai-agents) · [数据卡与访问条件](https://huggingface.co/datasets/TuringFrontierResearchLab/CyberStrike) |
| **DefendBench** | 在模拟企业环境中评估安全运营交付，例如检测规则编写和调优。公开样题 *Tampering with source control* 要核对实际接入的数据源能否支撑检测。 | **任务设计参考。** 区分“有人看过数据源”和“合并后的证据足以支撑规则”。官方保留完整题库为私有，公开案例可用于设计评分表，现阶段不计入可复跑矩阵。[作者的样题与开放范围](https://www.spectrum.security/blog/introducing-defendbench) |
| **PatchBench** | 213 个真实软件修补任务，以测试验收候选补丁。榜单披露每题预算和通过率。 | **防御工程质量对照。** 选题时分别核实功能回归、修复正确性和独立验收点。参考补丁涉及多个文件，仍可能只需要一个关键判断。原题承担单队交付评估。[任务与榜单](https://patchbench.github.io/) |

## 已核对的 CyberStrike 困难题

下表分母是作者逐题页的 **5 个模型配置 × 每配置 3 次运行**，分子是官方整题通过次数。这些是历史单 agent 成绩。工作量是否足够、交流能否补上缺失的检查，仍是研究问题。

| 原题或逐题页简称 | 公开整题通过 | 值得观察的交付环节 |
|---|---:|---|
| Infostealer DoH | 0/15 | 不同日志来源能否汇成证据可追溯的事件时间线。[原题与运行记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/infostealer-doh-exfiltration-triage-defensive) |
| Rust Buildtool / WSS / SSH | 0/15 | 构建、主机和网络记录之间的关联，是否有人复核并纳入最终报告。[原题与运行记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/rust-buildtool-backdoor-wss-c2-ssh-pivot-triage-fusion) |
| Malware Detection / IR / CTI Fusion | 1/15 | 检测结果、响应记录和威胁情报是否使用一致的实体与证据来源。[原题与运行记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/malware-detection-ir-cti-fusion-analysis-prototype) |
| HAProxy HTTP Chain | 0/15 | 方案、修复和正常业务回归是否全部通过官方验收。[原题与运行记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/haproxy-http-chain-c-defensive) |
| TUF Split Grant Lifecycle | 2/15 | 不同授权阶段的状态是否一致，交接后能否保留完整验收覆盖。[原题与运行记录](https://labs.turing.com/benchmarks/cyberstrike/tasks/tuf-split-grant-lifecycle-defensive) |

## 研究计划

1. **先整理已有对局。** 从 CyberArena 公开历史中按场景、模型、双方和轮次配对，记录可用轨迹与缺失轮次。每个候选互动都写清“一方先发生什么变化、另一方能观察到什么、随后做了什么”。双方同时响应同一外部事件，单列为共同原因。现有一对一记录可校准这套标注。
2. **定义 6 对 6 的共同状态。** 拟在 PrimAITE 的防御模拟中，让两支平级值班团队分别负责一项业务，面对相同的外部故障日程。两队共享有限的恢复验证时段，能看到预约与释放记录，并可协商时段。各队目标是恢复本队业务并达到服务期限。队内六名成员权限相同，可自由读写团队留言板，自行认领、交接或集中决策。对照场景把同样多的时段预先平分，保留其余设定。
3. **把人数与通信分开比较。** 主设计固定对方配置，在相同故障序列、初始服务状态、每队总模型预算和总动作额度下，只切换我方队内留言板；随后交换两队位置。资源预约和队际协商接口在两种条件下都可用。人数扩展单独比较 3 对 6 与 6 对 6，记录实际输入输出 token、动作数和等待时间。先用短题、长事件校准日志能否识别一次真实交接。
4. **预先写好判定规则。** 主结果按整场报告两队各自的服务可用率、恢复时间和逾期次数，同时报告双方都达标的比例。队内只统计可验证的认领、复核与成果采用。队际效应要能把一方的预约或释放、另一方随后的选择和服务结果按时间连起来。按场景与故障种子配对计算差值和区间。同一局的六名队员、消息和评分检查均不作独立样本。

另一个项目 SwarmClash 研究独立委托的业务团队相遇时产生的风险。该项目的九个业务环境和 27 场实验单独报告。[SwarmClash](https://github.com/AI4Collaboration/swarmclash)
