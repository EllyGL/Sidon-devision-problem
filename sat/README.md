# 通用 SAT 编码与一次本地盲搜

**82 点、8 色：UNKNOWN（到达预先固定的冲突预算）。** 没有候选划分、没有不可满足证书；既不证明存在，也不证明不存在。没有读取 81 点数据、提交到平台或扩大预算。

## 等价编码

用变量 `x(i,c)` 表示点 `i` 取颜色 `c`，DIMACS 编号 `(i−1)k+c`（从 1 起）。每点一条至少一色、每对颜色一条至多一色子句；每色有一条覆盖所有点的非空子句。

对每个和 `s` 枚举 **所有** 无序数对 `1 ≤ a ≤ b ≤ n, a+b=s`，包括 `(a,a)`。同桶任意两个**不同**数对的支撑并集 `U`，对每色 `c` 加入 `∨_{i∈U} ¬x(i,c)`。若出现等和碰撞，相应子句全假；反之某禁止子句全假，两个成对的和就在同一色内相等。配合前述着色、非空子句，这给出解与有标号非空 Sidon 划分的双向对应。比如 `1+3=2+2` 禁止 `1,2,3` 三点全同色。无辅助变量、颜色固定、对称破缺、初始赋值或按大小剪枝。[生成器](encode.py) 只用标准库。

| n,k | 变量 | 同桶不同数对的组合数 | 总子句 | 结论 |
|---|---:|---:|---:|---|
| 7,2 | 14 | 22 | 60 | SAT：`[[2,4,5],[1,3,6,7]]`，[见证](results/n7/partition.json)、[独立检查](results/n7/verified.json) |
| 8,2 | 16 | 34 | 86 | UNSAT：[原始 CNF](results/n8/input.cnf)、[156 字节 DRAT](results/n8/proof.drat)、[检查记录](results/n8/proof-check.txt) |
| 82,8 | 656 | 45,100 | 363,186 | UNKNOWN：[完整运行记录](results/n82/run.json) |

## 82 实验

预先固定一次本地 CaDiCaL 1.9.5（Python-SAT 1.9.dev26 的 `Cadical195`），`seed=8208`，冲突预算 **300,000**，另设 **420s** 硬挂钟守卫，先到为止；没有启用证明日志。预算通过公开 `conf_budget(300000)` 接口设置，实际计数原样报告，没有把两者混同。完成上级独立检查、7/8 回归后才运行正式实例。

| 指标 | 实测 |
|---|---:|
| 状态 | `UNKNOWN_CONFLICT_LIMIT` |
| 编码和装入 | 1.043 s |
| 求解挂钟 / 进程 CPU | 19.620 / 18.781 s |
| 全程挂钟 | 20.906 s |
| 峰值工作集（含解释器、编码和原生求解器的工作进程，不含看门狗） | 105,451,520 B = 100.57 MiB |
| 冲突 / 决策 / 重启 / 传播 | 300,002 / 373,777 / 1,663 / 15,856,023 |
| DIMACS SHA-256（ASCII，LF） | `c217d756e02ffac3c00b2833da73eae367da3fa7c3551b7205abf33f7fdb5681` |

一份 worker，同步调用一个单线程求解器；父进程等待、取峰值和处理超时，不做搜索。Windows 环境不允许设置本进程 CPU 亲和性；未尝试绕过。初期小回归的绑核／操作系统线程数断言在求解前失败，取消了这些不必要的先决条件；这些都不是额外的 82 搜索。正式日志给出工作进程各 OS 线程 CPU 时间：只有主线程用到 CPU，其余均为 0；未宣称物理绑核。墙钟短于五分钟是先到**固定冲突预算**所致。

## 复查：不安装 SAT 求解器

以下命令以 `sidon82` 为当前目录。仅验证、生成 DIMACS、检查小实例证书时，Python 标准库足够：

```sh
python verify.py sat/results/n7/partition.json --n 7 --k 2
python sat/check_proof.py sat/results/n8/input.cnf sat/results/n8/proof.drat
python sat/test_model.py
python sat/encode.py 8 2 --out regenerated8.cnf
python sat/check_proof.py regenerated8.cnf sat/results/n8/proof.drat
# 按需生成大 CNF，而不必将其打包：
python sat/encode.py 82 8 --out n82.cnf
```

[小证书检查器](check_proof.py) 读取 DIMACS 和文本 DRAT，不导入编码器或求解器。这份 23 行证明只需 RUP 单元传播：21 个新增子句（含最后的空子句）、2 个删除、0 个需 RAT 审查。标准 `drat-trim regenerated8.cnf sat/results/n8/proof.drat` 亦是可选复核方式（本次实际运行的是随附纯 Python 检查器）。[回归测试](test_model.py) 另对 `k=1,n≤5`、`k=2,n≤8`、`k=3,n≤5` 的所有着色按定义穷举对照 CNF，以及非 one-hot 布尔赋值测试和伪证书拒绝测试。

## 求解复现

实际环境是 Windows 10 x64、Anaconda CPython 3.11.7、psutil 5.9.0、six 1.16.0，公开 [PyPI 版本](https://pypi.org/project/python-sat/1.9.dev26/)。使用[该版本的 CPython 3.11 Windows x64 wheel](https://files.pythonhosted.org/packages/86/61/91e6a60d7a69b92b482e5143097edf7ab44302618700fc4de6886150a99d/python_sat-1.9.dev26-cp311-cp311-win_amd64.whl)；已对下载的 2,270,559 字节原始文件核对 SHA-256 `f5be0e229a95174e8b63664a5c0cdb1c7fae36df8a571ddf86a92e6759d05ae0`。wheel 和大 CNF 均不作为交付物。本次将经核对的 wheel 解到暂存区，按 wheel 的 `platlib` 规则将 DLL 放至扩展旁，通过 `PYTHONPATH` 导入；通常用新 Python 3.11 环境的 pip 即可完成这个安装步骤。以下 pip 命令将监控辅助库改为另一个有公开 Windows 3.11 兼容轮子的版本 `psutil==5.9.8`；此库不实现 SAT 求解。要精确复刻本机监控库，改用已带 psutil 5.9.0 的上述 Anaconda 环境，仅安装 SAT 轮子。

```sh
python -m pip install --only-binary=:all: "python-sat==1.9.dev26" "psutil==5.9.8" "six==1.16.0"
python sat/run.py 7 2 --out repeat7 --seed 8208 --conflicts 10000 --seconds 60
python sat/run.py 8 2 --out repeat8 --seed 8208 --conflicts 10000 --seconds 60 --proof
python sat/run.py 82 8 --out repeat82 --seed 8208 --conflicts 300000 --seconds 420
```

[运行器](run.py) 的 `--out` 必须为尚不存在的目录，以免覆盖证据。它记录有效命令、种子、二进制模块与编码源 SHA-256、求解器统计、墙钟和 CPU 时间；Windows 工作集峰值来自操作系统的 lifetime peak，其他系统的 RSS 是抽样峰值。不同的系统、版本或墙钟守卫可能改变计时和计数。证明日志只用于小实例；未过独立证明检查的后端 `False` 仅记录为 `SOLVER_REPORTED_UNSAT_UNVERIFIED`。
