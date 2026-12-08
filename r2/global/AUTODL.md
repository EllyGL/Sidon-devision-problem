# AutoDL 16 核 CPU 试跑

截图所示 H20-NVLink 单卡实例分配 16 核 AMD EPYC 9K84、150 GB RAM、50 GB 免费数据盘。搜索只用 CPU。镜像选 Ubuntu 上的 Miniconda + Python 3.10 或 3.11，有同样 Python 的 PyTorch 镜像也可；CUDA/显存不参与本算法。系统依赖是 Mono（mcs 编译器和 mono 运行时）。如已装，可跳过安装。

## 手动准备和启动

只有预算确定、实例已由你开机后才运行。从 AutoDL 网页上传 `sidon82-autodl.zip` 到数据盘（通常 `/root/autodl-tmp`），打开终端：

```bash
cd /root/autodl-tmp
unzip -q sidon82-autodl.zip
cd sidon82
command -v mcs && command -v mono
# 仅在缺 Mono 时：
# apt-get update && apt-get install -y mono-mcs mono-runtime
bash r2/global/autodl.sh
```

如平台容器不允许 apt，使用已配 Mono 和 Python 的 Ubuntu 镜像，或把 apt 的错误回传。不需要安装 python-sat、PyTorch 或额外 Python 包。脚本以新解压目录为工作位置；第二次重放指定另一输出路径，例如 `OUT=autodl-pilot-2 bash r2/global/autodl.sh`。脚本编译源码、正控、生成并核对 11/10 尺目录，默认对三大类型分片采样，最多 16 个工人，按可见 CPU 和内存下调。整项计算（含建表）限 600 秒，搜索部分限 480 秒；安装、上传和返回日志所花的时间不在脚本限时内。每个工人按分片产生互不相交的 256 个样本，每样本上限 300 万节点，超时不算结论。CPU 并发数可用 `WORKERS=4` 等手工减少，`RAM_MIB` 是此作业允许使用的可用内存额，用于核算进程数（每工人预算 1 GiB 加总预留 512 MiB），不是对单个进程的操作系统硬限制。可按平台提供的资源限制再设置 cgroup。

结束后请打包完整的 `autodl-pilot/`（各分片有 `cases.tsv`、`results.tsv`、`manifest.log`、`search.log` 和可能的 `witness.json`、`verified.json`；根有 `summary.json`）。若被外层 timeout 截止，汇总可能不存在，保留所有已产生的分片即可：

```bash
tar -czf ../sidon82-autodl-logs.tgz autodl-pilot
```

在网页回传日志后，从实例控制台关机。进程结束不会停止实例计费。按页面 ¥10.50/小时简单折算，10 分钟是 ¥1.75、15 分钟是 ¥2.625；安装和开机空置时间、平台计费粒度均会影响账单。本地验证过 Windows 下的两工人自动分片、目录哈希和求解逻辑；Linux/Mono/AutoDL 部署由首次试跑验证，未在你的实例上运行。
