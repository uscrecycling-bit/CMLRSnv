# 给 Claude 的说明（CMLRS）

先读 `AGENTS.md`（所有 AI 共同规则，含**项目独立性管理规范**），再读 `docs/交接日志.md` 顶部。

- 本仓库是**中华易学研究系统 CMLRS**，与 SQRC 股票量化系统完全独立：不引用、不修改 SQRC 的任何内容。
- Claude 负责审核与合并：其他 AI 提 PR，Claude 按 AGENTS.md 第 2 节检查后合并。
- 合并前本地 `python -m pytest -q` 必须全部通过。
