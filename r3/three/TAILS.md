# 九尾旁路证据（不改变正在运行的内核）

原版内核 SHA-256 `835eea18169fb501c4ee7abd25fa327478713458a9a9876778bfd3fc1fe947b8`。**下列是第二遍重放，不是已完成的全体计算。** 只有主运行所有分片结束、无见证且成功通过覆盖检查后，由主调度者另行执行。代码、命令和 192 个样本的实际证据已备妥。

## 平台命令

在包含 `three.cpp`、`tails_build.py`、`tails.py`、`tails_batch.py`、`merge_evidence.py`、`audit.py` 和 `triple_map.cpp` 的目录，使用 Python 3.10+：

```sh
python3 tails_build.py cpp three.cpp tail_export.cpp
g++ -O3 -march=native -std=c++17 tail_export.cpp -o tail_export
g++ -O3 -march=native -std=c++17 triple_map.cpp -o triple_map
./triple_map /path/r82.bin ordinals.bin
sha256sum ordinals.bin
# 应为 644728e54ba5150bfae977a09c849e656c6ce68115c24bdd4f0a76435bbf48c2
python3 tails_batch.py --exe ./tail_export --ten /path/ten82.bin --eleven /path/r82.bin \
  --ordmap ordinals.bin --logs /path/complete-original-shards --out /new/evidence-dir \
  --shards 64 --workers 16
```

每个原日志应是 `0.tsv` 至 `63.tsv`；如果原分片数不是 64，调整 `--shards`。工作进程数不得超过剩余配额。输出目录必须未存在。大型流不必复制进源代码库；保存散列、摘要和生成命令。若整体旁路半途断开，保留已有分片，只重跑未完成步骤到新路径；未完成的输出目录不作完整证据。必要时直接用 `tails.py prepare`、`tail_export` 和 `tails.py check` 手工重跑一片，参数顺序可看 `tails_batch.py`。若原内核出现见证，应另交独立验证；负结果旁路会拒绝该日志。

## 哪些是独立、哪些不是

- [三元组序数映射器](triple_map.cpp)不导入原 C++ 代码，用单独的直接数对和校验、邻接**位集相交**、反射 min/max/中位数，生成每一个规范 ordinal 对应的三条十一尺编号。6,769,011 组三个小端 `uint16` 共 40,614,066 B；每条主日志按 ordinal 取 6 字节逐一核对，而不只是核对总数。实跑全体 `raw=13538022, fixed=0`；另对 C# Atlas 的模 65,536 余 17 的 104 个规范序数逐案一致。
- [旁路生成器](tails_build.py)复制而非覆盖生产内核，仅增加事件输出；拒绝未知原版源码 SHA。它**没有独立重做原 C++ 搜索逻辑**。每个满足互斥的四十尺组记录一条：三个小端 `uint32` 十一尺编号 + 四个十尺掩码 + 一个 9 点尾掩码（每掩码 `<uint64 low, uint32 high>`），共 72 字节。按案保留完整多重集；同案十尺顺序无关、相同四元组不许重复。
- [检查器](tails.py)不用 C++ Sidon 或分组逻辑；对实际交付的每条记录以无序数对和（包括重复点）复查三组十一尺、四组十尺，集合不交、完整覆盖、九尾的明确反例；若九尾有效则报错并输出八组候选。每片只重放主日志 `candidate_tails>0` 的 case，逐案重算根数、key-quads 和尾数，尾流必须正好读尽。主日志零尾案**并未在此步骤被另一套完整算法重新排除**，因此不能把旁路误称为独立 UNSAT 证明。增加信心可对零尾案按哈希分层抽样，同时考虑耗时、根十尺数、端点、分片，交给独立 C#/另一内核。
- 每片 `absolute-counts.bin` 为按原绝对九尾 82 位掩码升序的 `<QIQ`（low64, high32, multiplicity64）；`shapes.tsv` 对平移到以 0 起始的掩码按反射取最小者、记录出现次数和四个证实等和的点。`check.json` 记录检查数/散列/筛选统计；[流式合并器](merge_evidence.py)不用把全部数百万对象放进内存，即可核对各片散列、得到全体唯一数和分布，并再次验证每个规范形状的等和反例。`complete.json` 在所有这些检查成功后才生成。

## 实测的三重交叉

[原 C++ 的 192 案日志](wide3-local.tsv)中 11 案非零、67 个四十尺组。C++ 仅重放 11 案：[二进制证据](tails-wide3.bin)。对这些案所来自的 **全部 192 行**，独立 C# `Batch` 依原来的按行回溯逻辑直接遍历全实例（无端点限制、无截断），旁路导出[独立二进制证据](tails-wide3-cs.bin)。按 case 和四个十尺排序后两个多重集完全相同；不是只比较每例尾数。[检查及结构统计](tail-control/check.json)和[全局合并对照](tail-control/merged.json)。67 次、67 个不同的绝对尾、67 个规范形状、0 个有效九尾、0 个尾含端点。原始文件因行内十尺排列不同可以具有不同 SHA；排序后见证全多重集 SHA-256 为 `ad50745f26e2cbf80e946199101dfd12d54bbcd2b1114a435c2592341b4d8b54`。

单片样本复查：

```sh
python3 tails.py check wide3-local.tsv tails-wide3-replay.tsv tails-wide3.bin \
  /path/r82.bin fresh-shapes.tsv fresh-summary.json \
  --compare tails-wide3-cs.bin --counts fresh-absolute-counts.bin
```

## 能否把九尾判定减到少数？

**不需任何文献结论**的充分失败条件：`x[0]<…<x[8]`，对 `t=1,…,8` 取所有 `1≤j−i≤t` 的正差，数目 `m = 9t−t(t+1)/2`。若这批差两两不同，其和至少是 `m(m+1)/2`。因此出现严格反向不等式即必失败。增量算差和：从 t−1 到 t 加上最后 t 项之和减去最前 t 项之和；不需枚举所有 36 个差。`t=1` 即跨度至少 36。这是充分的去除条件，不是充分 Sidon 条件；通过该筛不等于找到见证。

本次 67 个尾中首次被上述不等式淘汰的 `t=1,2,3,4,5` 个数依次为 **26、32、4、3、2**；另全部 67 个尾都含 3 项等差，可用 `a+c=2b` 单步见证。全族是否也能全部/大部分被这两个条件淘汰**尚待广域实测**；旁路在不提前丢弃任何事件的前提下，分别记录成功条数和 `gap_filter_first_t[0]`（通过所有不等式、仍需完整验算的个数），以便准确推断。平移/反射去重后，理论上每种形状只需一条可直接检查的等和冲突证书。
