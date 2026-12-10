# 紫微排盘准确性考试（MVE · 排盘）

对照程序：iztro 2.6.5（MIT，npm），只在本地考试时安装，不进仓库依赖。

```
mkdir -p benchmarks/ziwei_paipan/out
python benchmarks/ziwei_paipan/gen.py                       # 3000 个虚拟生辰（固定种子）
(cd /tmp && npm install iztro) && NODE_PATH=/tmp/node_modules node benchmarks/ziwei_paipan/iz.js benchmarks/ziwei_paipan/out
python benchmarks/ziwei_paipan/cmp.py
```
结果见 `docs/考试-紫微排盘.md`。out/ 不提交。
