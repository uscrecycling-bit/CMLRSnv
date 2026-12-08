# CLPM P0-A：现状审查、差异清单与冻结基线

2026-12-07 · Claude 实施 · 待 ChatGPT 独立复查
依据：`docs/CMLRS-V2.0-自主研究与进化完整设计.md` §13 P0-A、`docs/CLPM-核心模型架构-V1.0.md`「分阶段交付」P0。

## 1. 本阶段交付

| 设计要求 | 交付 | 位置 |
|---|---|---|
| 冻结现有成绩与数据版本 | 数据清单（26 个文件 sha256）+ 基线成绩 + 封存考试记录 | `datasets/manifest.json`、`benchmarks/baseline-v1.json`、`benchmarks/sealed-log.jsonl` |
| 模型接口、注册表 | 7 个模型版本（4 个已发布、1 个待考、2 个已拒绝），每任务 stable 指针，产物哈希校验 | `model_registry/registry.json`、`clpm/core/registry.py` |
| 规则 schema 与数据合同 | Source / Rule / Case / Experiment / Model / Prediction 六种 | `schemas/*.schema.json`、`clpm/core/schema.py` |
| 分组验证、防泄漏 | 按人（同一四柱）与任铁樵同组评语合并分组；train 60 / dev 20 / sealed 20 | `datasets/splits-v1.json`、`clpm/core/splits.py` |
| 封存测试 | 训练 / 调参代码读封存集直接报错；只有 `clpm.benchmarks.sealed` 能读，只出汇总，每次留记录并计数 | `clpm/core/data.py`、`clpm/benchmarks/sealed.py` |
| 测试 | 8 个新测试（无跨划分泄漏、封存拦截、注册表哈希、合同校验、基线不含封存、与其他系统无交叉） | `tests/test_clpm_p0a.py` |

包名说明：设计写 `models/CLPM/`，Python 包名惯用小写，这里是 `clpm/`，作用相同。`yixue/` 原样保留为排盘与规则层，CLPM 不复制第二套排盘。

## 2. 泄漏审查结果

1. **同一命例重复出现**：824 条八字命例中有 24 个四柱出现不止一次（其中 1 个跨任铁樵与书本两个文件）。已按四柱合并成组，同组只进一份。测试 `test_no_same_chart_across_splits` 守住。
2. **共用评语**：任铁樵常用一段评语讲同组几个命，拆开会让考试集看到训练集的评语。已按 `group` 字段并组。
3. **标签是否漏进模型**：标签是从评语原文用规则抽出来的；已核对 `bazi_model.py`、`liuyao_model.py`、`hunyin.py`、`liunian.py` 都不读案例文件和评语，只读四柱 / 卦。没有文本泄漏。
4. **旧划分已被反复查看**：「单号发现 / 双号验证」在 V0.1–V0.3 调参中多次查看，按设计 §7 **降为开发参考**；旧成绩单数字保留作历史，不再作为正式考试。
5. **外部考试的局限**：Celebrity 50 多数时辰是 12:00 占位；MingLi-Bench 比赛题已公开，大模型可能见过；古籍命例同理——都不算真正盲测（设计 §4.5）。
6. **公开仓库**：封存答案在 `cases/` 里本来就公开，封存保护是「程序上不许读」，防的是训练代码误用，不是保密。

## 3. 冻结基线（新划分）

开发集（dev），稳定版对多数类基准；题少，95% 区间很宽：

| 任务 | 题数 | 多数类基准 | 稳定版 | 稳定版 95% 区间 |
|---|---|---|---|---|
| 八字定用神 | 7 | 29% | 43% | 16%–75% |
| 八字大运吉凶 | 21 | 62% | 76% | 55%–89% |
| 八字财富富贫 | 27 | 44% | （无发布模型） | — |
| 六爻吉凶 | 21 | 71% | 62% | 41%–79% |

封存集成绩见 `benchmarks/sealed-log.jsonl`（每个稳定版只考了这一次，作为以后候选版本要超过的门槛）。

## 4. 与设计的差距（后续阶段）

| 设计项 | 现状 | 阶段 |
|---|---|---|
| 数学库（统计检验、校准、FDR、贝叶斯、事件时间、蒙特卡洛、信息论、优化） | 只有零散实现（置换检验、符号检验、Wilson 区间） | P0-B |
| 规则推理（三值逻辑、优先级、例外、推理路径） | 规则在 JSON 里有出处和权重，但无前提 / 例外结构、无 unknown | P0-B |
| 知识图谱 | topics.json / chapters.jsonl 为检索用，无节点边结构 | P0-B |
| 时间推演（时区、历史夏令时、多候选盘） | 只有真太阳时修正；不处理夏令时与时辰边界 | P0-B |
| 编排器、日志、日报、熔断、补跑 | 只有每周入库工作流 | P0-C |
| 紫微独立模型（流年、小限、四化入限） | 只排到大限；出处已查齐，未写代码 | P1-A |
| 梅花独立模型 | 只有起卦 | P1-A |
| 奇门、六壬 | 各 1 部古籍，无排盘 | P2 |
| 融合、弃权、影子运行 | 无 | P1-B |
| 预测先登记后观察 | 合同已定（prediction schema），未接入 | P1-B |

## 5. 安全与成本

本阶段不调用任何付费 API，不改密钥，不新增定时任务。每周入库工作流只多了一步 `python -m clpm.core.splits --extend`（新案例跟随已有组的划分，老案例不动；遇到新链接把两个不同划分的老组连起来时，以非零码退出，交人工处理）。

## 6. 复现

```
python -m clpm.core.splits            # 重建划分（只在 v1 初始化时用；平时用 --extend）
python -m clpm.core.manifest          # 写数据清单；--check 只看漂移
python -m clpm.benchmarks.baseline    # train / dev 基线
python -m clpm.benchmarks.sealed --task bazi_yun --reason "…"   # 正式发布时才用
python -m pytest -q
```
