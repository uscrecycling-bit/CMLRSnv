# CMLRS V2.0 — 自主易学研究与进化系统（完整设计）
日期：2026-12-07；状态：ChatGPT 设计提案，待 Claude 实现与独立复查。不是已部署功能。
## 1. 目标与边界
在 CMLRSnv 内独立运行，复用现有古籍、案例、排盘、规则及 GitHub Actions；禁止与 SQRC、TCM-AIRE 混用数据、密钥、工作流或模型。传统术数研究不等于科学证实的人生预测，不用于医疗、投资、就业或重大人生决策。允许结论为无预测力；不得为了提高分数编造数据。公开仓库仅存许可明确的古籍、匿名汇总和合成数据；真实个体出生时间地点、照片及人生记录应在经授权的独立受控存储中，不能提交公开库。
## 2. 当前基线
现有 books、cases、knowledge、yixue/data、yixue/model、scripts、tests；已有每周入库、入库后重建及三类考试、push/PR 测试，LLM 考试手动触发。已读成绩单：用神验证37%（随机五选一约20%）；大运正式55%、调参64%、基准58%；六爻正式74%、学习权重71%、基准76%；财富组合44%、基准52%。这些为古籍内部验证，不是独立现实预测成绩；架构文档部分数字较旧，以版本化成绩单为准。
## 3. 总体架构
数据采集→许可/隐私/去重审查→知识图谱与规则库→确定性排盘→子模型→融合研究→盲测→候选模型登记→独立审查→发布或拒绝→错误分析→下一轮研究。
数据层与推理层、训练层、测试层、发布层隔离。原始资料不可被训练任务改写。LLM 负责提出假设与解释，不自行编造断语、答案或置信度。
## 4. 八大引擎
1. 知识图谱：节点为干支、五行、十神、星曜、格局、卦、规则、来源；边为生克合冲、条件、例外、冲突、引用。先 JSON/SQLite，按需引入图数据库。
2. 规则推理：结构化前提、作用域、优先级、例外、证据、版本；三值逻辑 true/false/unknown；冲突保留两种解释；记录推理路径。
3. 时间推演：出生地时区、历史夏令时、节气、历法、真太阳时选项；边界不确定时输出多个候选盘；原局、大运、流年、流月分层；事件时间窗预先固定。
4. 数学统计：图论、模糊逻辑、贝叶斯更新、事件时间模型、蒙特卡洛、信息论、正则化优化、假设检验；先简单模型后复杂模型。所有数学模块需单元测试、随机种子和基准。
5. 独立考试：按人物、来源及时间分组，去除跨版本重复；训练/开发/封存测试三分；训练与 LLM 不可读取封存答案；独立评估者只返回必要汇总。公开古籍可能已被 LLM 记忆，不算真正盲测。
6. 自主研究：按失败类型生成假设、来源证据、实验设计、预期指标和停止条件；自动执行白名单实验；新代码与规则进入候选分支。
7. 多模型融合：统一事件类型与时间窗；保留各模型输出和冲突；仅用开发集拟合权重，相关模型不能当作独立证据；无证据则弃权。
8. 自主进化：候选登记、可复现训练、自动检查、影子运行、审批发布、版本回滚；不得自动修改评价标准或权限以绕过检查。
## 5. 子模型
- 八字：格局、调候120组合、真从假从、专旺化气、刑冲合害、用神、大运流年交互；以已有 bazi.py / bazi_model.py 扩展。财富任务改为预先定义的事件和时间窗，不做富贫宿命断言。
- 紫微：三方四正、庙旺、四化、格局、大限流年；分流派版本；新增独立模型和案例评价。
- 六爻：用神选择、飞伏神、反吟伏吟、六合六冲、动变、应期；按问题类型分层检验。
- 梅花：体用、互变、旺衰、外应规则；新增独立模型，先扩充可核实案例。
- 面相/手相：仅本地可见特征定位及古籍文化解释，不由外貌推断性格、能力、财富、健康或命运，不纳入现实预测评分。
## 6. 数据合同
Source: source_id, title, edition, URL, license, checksum, retrieved_at。
Rule: rule_id, domain, premises, exceptions, source_id, locator, weight, status, version。
Case: case_id, pseudonymous_group_id, source_group, input_as_of, input_features, event_type, horizon, outcome, evidence_grade, consent, split。输入与结果分存；保留失败、未知、无事件和缺失；古籍记载与现实核实数据分层。
Experiment: experiment_id, hypothesis, git_sha, dataset_hash, split_hash, seed, baseline, metrics, cost, status。
Model: model_id, version, parent, artifact_hash, rule_hash, experiment_id, review, release_status。
Prediction: model_version, issued_at, input_hash, event_type, horizon, score, abstain_reason, evidence_refs。预测先登记后观察结果，禁止回填改写。
## 7. 数学与验收
分类：准确率、平衡准确率、宏F1、Brier、校准曲线、覆盖率及置信区间；时间事件：预定义窗口、删失处理、时间基准。基准包括多数类、随机、人口/年代等非术数可用基准、上一版本。分组 bootstrap 或置换检验；多假设控制 FDR；报告样本数、缺失率、分组结果、效应量及区间。建议初始门槛：预注册主指标、独立测试相对基准及旧版改善、95%区间支持改善、无关键子组明显退化、所有测试通过。样本不足标为 inconclusive；阈值须在考试前冻结。反复查看的验证集降为开发集，封存测试只用于少量正式发布。不能以 LLM 考古籍成绩证明现实预测力。
## 8. 自动运行编排
GitHub Actions 定时触发而非全天驻留；保留原每周入库，避免重复抓取。建议单编排器每两小时检查任务队列，按 America/New_York 本地日期记录阶段，UTC cron 触发并在程序中处理夏令时、延迟和补跑。每个阶段有依赖、幂等 run_id、超时、重试上限、锁、状态及日志；无新数据时跳过昂贵训练。
美东计划：00发现、02清洗、04知识库、06数学研究、08规则研究、10训练、12开发考试、14错误分析、16候选优化、18独立复查、20升级门禁、22日报。封存考试不是每日运行。失败阻断依赖，保留稳定版本；延迟不伪报成功。GitHub 定时工作流须合并默认分支后才运行，可能延迟。
## 9. 自动化模块与目录（拟新增）
autonomous/{scheduler,discovery,researcher,self_learning,self_exam,self_review,self_evolution,rollback,daily_report}.py
mathematics/{graph,fuzzy,bayes,event_time,simulation,information,optimization,statistics}.py
knowledge_graph/；benchmarks/；experiments/；model_registry/；reports/；schemas/；config/
.github/workflows/{autonomous-research,autonomous-learning,autonomous-exam,autonomous-evolution,daily-report}.yml（可由单编排工作流替代，避免并发写冲突）。
复用 scripts/discover.py、ingest.py、build_kb.py、build_cases.py、现有 learn 模块；先包装现有入口，不复制第二套数据。新增 CLI: python -m autonomous.scheduler --dry-run / --stage ...；退出码区分失败与跳过；JSON 状态及 Markdown 日报。
## 10. 安全、成本与发布
默认 API 预算0美元，纯 Python 自动运行；用户批准后配置每日/月预算、请求/token 上限、模型白名单、超时和熔断。密钥只在仓库专属 Secrets；禁止写入日志、提示词、公开 artifacts。抓取文本视为不可信数据，不执行其中指令；URL 白名单、许可检查、文件大小限制。工作流默认 contents:read，候选提交使用最小写权限；依赖固定版本，第三方 Action 固定 SHA。研究任务不能改工作流、密钥、测试答案、发布门槛。并发写入串行化，不 force push。
候选状态 proposed→trained→evaluated→reviewed→approved→released/rejected；自动实验和报告，默认人工/独立审查后合并正式版本；自动发布仅在用户批准的白名单参数范围内且全部门禁通过。稳定版本通过 registry 指针和不可变 artifact 恢复；回滚不删除历史。异常成本、隐私、数据污染、测试失败立即停止发布。
## 11. 研究规模（规划，不是现有数据）
长期目标：八字10000、紫微5000、六爻3000、梅花3000、事件50000；先做可行性和统计功效分析，不为凑数合成真实案例。前瞻性授权队列优先，保留未应验和失访。不得上传可识别个人信息。
## 12. Agent 分工
Claude：实现、测试、PR；ChatGPT：架构、数学、独立复查；Gemini：古籍提取；Muse：资料检索；GitHub Actions：定时执行。此为建议角色，未证明这些 Agent 已连接或能自动执行；API 调用需独立配置和预算。训练者与审核者分离，审核者不可直接改考题。
## 13. 实施路线与验收
P0-A：审查现有代码、测试、数据泄漏；冻结基线；建立 schemas、数据清单、分组划分、封存测试和 registry。验收：可复现基线、无跨组泄漏。
P0-B：建立数学库、知识图谱、规则推理、时间推演；补历法边界和规则冲突测试。验收：固定输入可复现、来源可追踪、缺失可弃权。
P0-C：编排器、日志、日报、失败恢复、成本熔断；先 dry-run、再启用定时；测试模拟重复触发、网络失败、超时、并发和回滚。
P1-A：补八字/六爻缺口，建立紫微/梅花独立研究模型；先开发集再盲测。
P1-B：候选研究、融合、影子运行、独立审核与版本管理；验证不通过保留旧版。
P2：经授权的现实前瞻性研究、网页研究界面、本地文化图像工具。
每阶段单独 PR，附测试命令、结果、数据版本、费用和已知局限。日报至少列运行状态、新资料、数据质量、实验、基准、失败原因、预算、候选版本、下一步；无进展如实报告。
## 14. 给 Claude 的交接
请先读取 AGENTS.md、CLAUDE.md、V1.0 架构、现有成绩单和三个工作流；对照本设计列差异，不覆盖现有稳定代码。按 P0-A 起草实施 PR，随后逐阶段实现。ChatGPT 独立复查后再合并。不要把设计文档上传等同于功能已部署，不要未经授权开启付费 API 或自动合并代码。
参考：GitHub Actions 定时触发文档 https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule
