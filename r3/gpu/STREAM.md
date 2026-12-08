# 按 case 提交流式 GPU 独立证书复核

初版八例 H20 实测：20,576 个四十点叶，56,411,753 个候选出现，0 解，纯 kernel 0.0469 s；CPU 文件导出 2.484 s，含控制与 GPU 的完整进程 2.173 s（其中批处理、传输、排序与读盘 1.328 s）。旧版导出约 451.5 MB 的叶文件。下述独立流式版用于衡量真正可摊销的成本，不把 0.0469 s 用作端到端外推。

## 设计

- [生成器](make_stream.py)仅复制独立 [CPU 核验器](../twoedge/check.cpp)和已测 [CUDA核](gpu.cu)，不改线上生产搜索；原 CPU 前缀源固定 SHA-256。一个 C++ 进程读取小端十尺目录、建立独立 24 位索引，只建一次。证书必须是 `T2CUT001`、深度恰好 2；价格/支点阈值、同层顺序、支持数、完整记录数及 11 尺均由独立核验器检查。
- 前缀到叶时直接调用 `leaf_add`，将该叶完整行表拷入可复用 **pinned host memory**；按约 1M 条行或 4,096 叶 flush 到一个持续存活的 GPU 池。每个 case 强制排空后才可落账；无磁盘前沿文件、无逐批 `cudaMalloc`。若单叶超过原缓冲，安全扩容。
- [流式子核](stream.inc)沿用穷举强制 A / B / C，D 唯一互补。为消除主机排序，对 D 改查 `A` 相容的完整共享行表；若共享容量 2048 被超出，另走全局行表精确穷举，不丢任务，并计 `global_fallback_tasks`。每个计算进程先过内置正、负控。设备报告命中将以主机核验四行、立即终止，不记做排除；不得把收到的紧凑掩码自行当 82 点见证。
- [case 驱动与审计](audit_chunk.py)读取已经结束的 chunk 的原始尝试证书和对应 run TSV；只有与 `exhausted` 逐块相符且覆盖整个目标清单的输入能启动。对同一案的重试证书取第一份合法记录，不将单次超时算排除。原始证明汇成 `source.cert` 和 `source.tsv`，可用**未经变动的 CPU checker** 直接复核。
- SQLite 按 case 独立 `synchronous=FULL` 提交：须 GPU 已同步、所有叶无命中、前缀核验完成后才写入。重跑使用相同输入、逻辑、二进制及同一输出目录；按 `campaign.json` 的哈希拒绝不兼容续跑。不应在同一输出目录跑两个驱动。若证书本身发现无效，必须保留错误记录并调查，不要把失败当临时中断。

## 运行

```sh
bash stream_build.sh /absolute/sidon82/r3/twoedge/check.cpp /fresh/stream-build
python3 audit_chunk.py \
  --exe /fresh/stream-build/streamcheck --ten /absolute/sidon82/r2/four/ten82.bin \
  --manifest /absolute/full-two/part0000.txt --out /new/part0000-gpu-audit \
  --cpu-checker /fresh/stream-build/cpucheck --cpu-sample 8 --cpu-timeout 120
```

使用 Python 标准库、GNU C++17、nvcc 11.8+。输入尝试目录默认为清单去扩展名后的同路径。`--cpu-sample` 按固定哈希次序抽样，CPU 独立重算原始深度二证明及其下的所有尾部，不复用 GPU 尾逻辑；`INCOMPLETE_TIMEOUT` 不能宣称 CPU 样本交叉通过。主驱动的 `driver_wall_before_cpu_s` 含输入、索引建立、进程启动、落盘；`sum_case_wall_s` 含每例前缀及 GPU 叶处理；`kernel_s` 为纯设备操作，三者不要混同。中断后重试时 `driver_wall_before_cpu_s` 只统计该次调用，`sum_case_wall_s` 保留所有已提交 case 的实际核验时间。

需回收：`complete.json`、`verified.tsv`、`campaign.json`、`native.log`、`cpu.log`、`source.cert` 和 `source.tsv`（可 gzip），另保存编译出的 `build.sha256`。完整 CPU 复核命令：

```sh
/fresh/stream-build/cpucheck ten82.bin source.tsv source.cert --full-manifest
```

基准是已完成的固定一个真实 chunk，不据此自动开启全族第二遍。若需要外推，用该片 `cases` 和实际流水全时，并说明首片非随机、不同片可能秩序/难度倾斜。`source.cert` 只含前两层截断证书，它的数学含义是给出了确定的穷举边界，不等同于无需计算的形式 UNSAT 证书。
