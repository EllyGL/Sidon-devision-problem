# 三 11 类独立全域复核

本目录对 `[82]` 上的 `11³ 10⁴ 9` 大小型做独立重算，允许端点在任意组。每个规范三元组先独立查询完整十尺目录，随后精确计数全部四条两两不交十尺的选法，并逐个检验唯一 9 点补集。零尾切片同样重新枚举并落盘。正式结论需要完整的输入目录及全域重放日志。

## 构建与对照

从 `sidon82` 根目录运行。无需第三方库，每进程一条计算线程。Linux 工人对两份索引使用只读文件映射，可共享文件页。

```sh
g++ -O3 -march=native -std=c++17 r3/threecheck/check.cpp -o threecheck
g++ -O3 -march=native -std=c++17 r3/three/triple_map.cpp -o triple_map
./threecheck --selftest
sha256sum r2/four/ten82.bin r2/four/r82.bin
./triple_map r2/four/r82.bin ordinal.bin
./threecheck build r2/four/ten82.bin check.index
sha256sum ordinal.bin check.index
./threecheck manifest check.index r2/four/r82.bin r2/global/wide3.tsv check-wide3.tsv sample-witness.json
python3 -B r3/threecheck/audit.py check-wide3.tsv --reference r3/three/wide3-local.tsv
```

[原始目录的格式及摘要](../three/README.md#L3-L8)。`ordinal.bin` 是 [独立三元组枚举器](../three/triple_map.cpp) 的 6,769,011 条 `<HHH` 记录，顺序和主日志的全域 ordinal 相同。`check.index` 从目录逐条构建，键由目标区间最左和最右各 15 点构成，而主搜索使用各 14 点。每个键存剩余 52 点掩码，索引按键和桶内掩码排序并拒绝重复项。逐桶余额检查保证只保留余集中的十尺。`build` 检查十尺记录位宽、组长、边键非空及无重项，完整性取决于已核验的目录。Windows 普通读取索引，Linux 共享映射。

## 完备性与计数

1. 固定三个互不相交的 11 类后剩余 49 点。余集内的每把十尺的边键一定是可用边位的子掩码，并通过对 52 个中点的子集检查。所有边键非空，这在构建时对完整目录检查。
2. 将相容十尺按边键分组。互不相交的尺边键必须两两不交，且非空，故属于不同组。只有两个边键不交且存在真实相容的中点掩码对，组之间才连边。用定向邻接位图求交，按组编号递增枚举全部四阶团。这个两两可行条件可排除边键组合，但不能保证四尺同时可行。
3. 每个四阶团固定一种配对，分别列出两组内两尺互不相交的选择。逐一连接两个集合，只要中点并集不交就恰对应一组完整四尺。即使不同选法得到相同的两尺并集，也保留每条记录和计数。四尺的组编号与输入行唯一确定，任何四尺选法恰数一次。
4. 四尺占 40 点，余下恰 9 点。对其直接枚举含对角线的无序二元和，任意重复就排除。即便找到有效尾集也继续该运行的计数，并持久化第一个完整见证。见证可另交 [项目验证器](../../verify.py) 核查。日志 `pair_edges`、`realized_cliques` 是独立算法中间量，只有根 `root_tens`、末端 `candidate_tails` 及三元组编号应与主程序逐行相同。

## 实测

- [192 个 wide3 样本](wide3-check.tsv) 与主搜索逐行一致，包含 181 个零尾切片。重算 908,783 个相容十尺和 67 个四尺选法，9 点补集全部有重复和。Windows i5-9500、Zig 0.14.0 开发版的样本秒数为启动 0.365、总计 1.070；生成十尺索引 2.004 秒，278,406 个桶。同一清单在 EPYC 上也通过逐行对照。[EPYC 日志](epyc-wide3.tsv)
- [同余 ordinal 抽查](map-check.tsv) 对 136 个三元组重算了 615,140 个相容十尺及 76 个四尺选法，129 个零尾切片，无有效尾集。这次运行验证了 ordinal 映射、同余覆盖和台账格式。主搜索的全域日志未在此步骤逐案复算。
- C++ 小控将 400 个跨位宽小实例的四尺数和有效尾数逐案与显式枚举对照，其中 54 个无尾、346 个有有效尾。原尺寸 49 点另有一个正控（恰一组通过）及删行负控（零尾）。Python 审计器的四项回归含篡改零尾、缺 ordinal 和截断文件。

按固定目录生成的 `ordinal.bin` SHA-256 为 `644728e54ba5150bfae977a09c849e656c6ce68115c24bdd4f0a76435bbf48c2`。`check.index` SHA-256 为 `9418812a2dd5bb19a662092c119644771de35255bfdcd954f7c27657da90df76`。全域独立复核未部署；主搜索全域对照目标为 6,769,011 个切片，30,075,449,689 个相容十尺及 1,357,176 个四尺选法，后者所有 9 点补集均失败。

## 分片及覆盖审计

`FIRST STOP STRIDE` 表示从 `FIRST` 开始，每步加 `STRIDE`，严格小于 `STOP`。使用区间分片或与主运行相同的同余分片。下例以主运行分片数 128 示意，请使用实际分片数。

```sh
./threecheck map check.index r2/four/r82.bin ordinal.bin 17 6769011 128 check17.tsv check17-witness.json
python3 -B r3/threecheck/audit.py check17.tsv --map ordinal.bin --reference full-three/17.tsv
# 完整范围审计。两组日志必须按同一分片顺序传入，允许统一 shell 通配。
python3 -B r3/threecheck/audit.py checked/*.tsv --map ordinal.bin --reference primary/*.tsv --full
```

每个工作进程使用新日志和新见证路径。中断后同参数向新路径重跑。本工具验收 `# COMPLETE`、精确 ordinal 串、每行的三元组和计数、输入映射、分片并集及已知全域总数；未写出 footer 的日志不能作为完成证据。脚本要求无重叠无空洞的连续区间，或步长统一且覆盖全部余数的同余分片。`--reference` 可选；同时传入时进行逐行检查，包括双方零尾记录。独立程序的运行和目录校验是排除证据，日志及其总计本身不能替代重算。
