# 不使用 81 点分组的分片、求解与平台试跑

全体 82 点 Sidon 类最大为 11。`Span.cs` 从最小点 0 枚举 12 点尺，只用整数差和未用正差对相邻间距和的下界。在 14,820,013 个节点后，跨度 ≤81 的尺数为 0。平移不改变跨度或差；任何 13 点及更大的尺都含 12 点尺。正控 `Span 4 6` 给出恰两把从 0 开始的尺。

[Atlas.cs](Atlas.cs) 读取 [Gen.cs](../four/Gen.cs) 生成的 8,214 个 11 元尺。它复核每条的差，构造不交图，递增索引枚举所有边或三角形，最后取反射轨道字典序较小代表（自反只算一次）。两元组原始 2,285,136，反射后 1,142,922，其中 708 个自反；三元组原始 13,538,022，反射后 6,769,011，无自反。八色无标号划分的所有 11 元类确定唯一这种分片，模反射后也如此。`Atlas` 以 `id % shards` 选取分片，参数 `sample=0` 输出整个选定分片，否则用固定 xorshift32 种子的蓄水池抽样。流顺序取决于输入尺的顺序，重放需用相同输入摘要。抽样不证明总体无解。

[Batch.cs](Batch.cs) 完整性规则：在分片的余集中找所有 10 尺；索引按 14 个左端点和 14 个右端点组成的位模式分桶，只需遍历余集边缘掩码的子掩码，之后仍作全域子集检查。对于 `11²10⁶`，每步选当前相容行支撑最少的剩余点，逐一尝试覆盖该点的 10 元行，六行恰好填满。对于 `11³10⁴9`，按目录顺序选 4 个两两不交的 10 元行，余下 9 点用正差唯一性直接检验。正式三大类清单的端点标志为 1，即排除 9 元组含 1 或 82，此处只引用论文 §5.5 的 [81] 分类：若删去 9 元组的端点，将得到作者已穷尽排除的 `11³10⁴8`。如需去除这一文献依赖，将清单末列改为 0 并重新运行。预算返回 `budget` 与 `exhausted` 分开，每个 case 的行数、节点、时间均落盘。

## 本机实测

- 唯一固定的抽样三元组 192 个（种子 826209），分片根部有 565 至 17,867 个相容十尺。初次 189 个完成，3 个达到 200 万节点；后对这 3 个用 3000 万节点逐个完成。合起来 192 个全部搜索完，无见证。按一次完成的计时合计 12.217 s（中位 0.0255 s、最大 1.366 s），不含一次性读索引，详见 [初跑](wide3-results.tsv) 和 [补跑](wide3-tail.tsv)。按这个样本均值向 6,769,011 个轨道外推，约 120 单核小时；长尾、机器和实现都会改变这个数，**不是运行上界或证明**。
- 8 个两元组（种子 828203），根部有 77,324–300,508 个十尺；每片 300 万节点，实耗 9.99–13.31 s，8 个都未完成。[逐片日志](deep2.tsv)。这是更难的一型，外推 300 万节点预算的成本也不能当作穷尽成本。
- [首版通用覆盖对照日志](sample3.log)直接枚举余集尺，未用十元尺全域索引。两型共同比较的根十尺数都吻合；早期版本三元分片还显式生成 9 元尺。交付的最终 [Guided.cs](../guided/Guided.cs) 已能延迟验证 9 元尺，勿期望重放早期日志会得到完全相同的内部节点数。`Batch --selftest` 核对跨越 64 位边界的 65,536 个子集的和/差等价，以及填得满/缺一行的对照。

## 本地或平台重放

从解压的 `sidon82` 根目录运行。以下 Linux 命令需要 Mono（`mcs`、`mono`）和 Python 3.10+。本轮实测的是 Windows x64 .NET Framework / Microsoft C# 5。Linux/Slurm 命令是迁移模板，未在实际平台测试，不需 PyTorch/CUDA。

```sh
mcs -optimize+ -out:r2/four/Gen.exe r2/four/Gen.cs
mcs -optimize+ -out:r2/global/Atlas.exe r2/global/Atlas.cs
mcs -optimize+ -out:r2/global/Batch.exe r2/global/Batch.cs
mono r2/global/Batch.exe --selftest
mono r2/four/Gen.exe 82 11 r2/four/r82.bin
mono r2/four/Gen.exe 82 10 r2/four/ten82.bin
mono r2/global/Atlas.exe 82 r2/four/r82.bin 3 1 0 192 826209 r2/global/replay-cases.tsv
mono r2/global/Batch.exe 82 r2/four/ten82.bin r2/global/replay-cases.tsv r2/global/replay-results.tsv r2/global/new-witness.json 150 2000000
```

十尺目录有 17,249,580 条，206,994,960 字节，只生成一次，默认不打包；单个工作进程实际峰值约 410 MiB，预留至少 1 GiB/工人。生成目录要用写得下它的磁盘。`Batch` 输出路径必须未被占用；相同目录可安全读共享，结果不要写到同一文件。`seconds` 是整批时限，`node-limit` 按 case；只有逐行写为 `exhausted` 的 case 可以放入完成清单，截断与缺失的 ID 均须重试。

Windows 的编译可进入对应源码目录执行 `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /optimize+ /out:Batch.exe Batch.cs`，其他文件同理；用 `.\Batch.exe` 代替 `mono ...`。不重复正式实验时，仅运行项目的两轮审计即可。

已准备 [手动提交 Slurm 模板](pilot.slurm)，默认 1 CPU、2 GiB、15 分钟安排 64 个样本，每任务求解守卫 600 s。从项目根手动 `sbatch r2/global/pilot.slurm`。只在用户明确队列、资源、最长时长、费用和提交授权后使用；本项目未实际提交。回传每个输出目录（含 manifest.log、cases.tsv、results.tsv、run.log、可能的 witness.json 和 verification.json）及 `slurm-*.out`。SSH 或网页平台可直接使用上面的命令。全覆盖需另定分片设计、去重、断点重试及证书检查预算。
