"""CLPM（Chinese Life Prediction Model）中华易学人生推演研究核心模型。

设计见 docs/CLPM-核心模型架构-V1.0.md、docs/CMLRS-V2.0-自主研究与进化完整设计.md。
本包只依赖本仓库（yixue/、cases/、knowledge/ 等），与 SQRC 股票量化系统、中医系统无任何代码、数据、密钥交叉。

设计里的 models/CLPM/ 在这里是 Python 包 clpm/（包名用小写）。现有 yixue/ 保留为排盘与规则层，CLPM 只做接口、
数据合同、划分、注册、考试和融合，不复制第二套排盘。
"""
VERSION = "0.1.0-p0a"
