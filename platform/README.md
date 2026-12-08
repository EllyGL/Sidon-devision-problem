# 平台不是本轮依赖

本次工作只用了本地 CPU，H800 没有使用。没有向平台提交作业、拉取付费镜像或运行 GPU 代码。验证与检查已保存证明只需 Python 标准库。不建议为此配置 PyTorch/CUDA。

**如以后只想手动重放这个盲 SAT**，一个 Linux x86-64 CPU 环境即可，例如 Python 3.11 的基础系统或 `python:3.11-slim`。事先安装 `python-sat==1.9.dev26`、`psutil==5.9.8`（本机已装 5.9.0；仅用于监控）；Linux 镜像/Slurm 未在本机验证，不保证不同原生构建得到逐位相同的搜索轨迹。可先按项目 README 运行小实例。项目根下可运行以下命令（本轮未执行任何一条平台命令）：

```
python3 sat/run.py 82 8 --out platform/manual-replay --seed 8208 --conflicts 300000 --seconds 420
# 或仅在确有 Slurm、已确认队列及费用预算时手动提交：
sbatch platform/replay.slurm
```

Slurm 模板显式请求一个 CPU、1 GiB、10 分钟，不申请 GPU、不自动重试、作业内不联网安装。请按本地集群选择 CPU 队列/账户；如果 H800 节点只能整卡计费，不要为了这个 CPU 重放占用它。可回传输出目录的 `run.json`、`worker.json`、`console.txt`、调度器 stdout，以及（若有）`partition.json` 和 `verification.json`。这只是同配置复现，不是下一轮策略或对扩大预算的请求。本地这次未得到全局 UNSAT；若将来目标改为无解证明，须另设带证明输出和独立检查的配置及存储预算。