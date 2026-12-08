# 从 [81] 的 11 尺三元组恢复五个代表

[求解器](recover.cpp) 以恰三个 11 元类、三个 10 元类和两个 9 元类为目标。从 621,365 个模反射的 11 尺三元组枚举每个合法补全。这个范围来自[论文 §5.5](https://arxiv.org/html/2611.41715v1#S5.SS5)。另一种三大类型（四个 10、一个 8）未在此程序内搜索。

Linux x86-64、G++ 7+，从所在目录运行。需要第一轮生成的两份目录：`r82.bin`、`ten82.bin`，可用 `r2/four` 的生成器在 0…81 上分别生成 11 尺和 10 尺。每条目录记录是小端 64 位低字加 32 位高字（每尺 12 字节）。程序筛去包含 82 的尺，要求恰 4,030 个 11 尺及 11,817,176 个 10 尺。

```sh
g++ -std=c++17 -O3 -march=native recover.cpp -o recover
./recover r82.bin ten82.bin probe
mkdir -p control results
./recover r82.bin ten82.bin positive >control/seed.jsonl 2>control/seed.log
python3 audit.py control --require-known --paper ../../sources/paper81.json
./recover r82.bin ten82.bin 0 621365 500 >sample.jsonl 2>sample.log
```

`probe` 枚举所有规范三元组，检查数目并报告公开代表的 case 编号。`positive` 只用该代表的三根 11 尺，没有固定其他颜色。程序输出每个成功补全。`START STOP STEP` 处理 `START, START+STEP, …` 且严格小于 STOP 的三元组编号。`STEP` 默认 1。对固定的正整数分片数 S，调度下列命令的 s=0,…,S−1 即覆盖全部编号：

```sh
./recover r82.bin ten82.bin "$s" 621365 "$S" >"results/$s.jsonl" 2>"results/$s.log"
python3 audit.py results --full --paper ../../sources/paper81.json
python3 representatives.py results representatives81.json
```

完整核验命令应在所有退出码均为 0 的分片结束后运行。每片 stdout 是 JSONL，成功解一行，含 `case` 和八个整数数组 `parts`。stderr 最后一行 `complete` 记录范围、case 数、相容十尺 / 不交十尺对 / 三元组 / 解数和搜索墙钟秒数（不含索引构建）。断点续跑时用新的互不相交片段，避免把失败进程的部分输出混入审计目录。[核验器](audit.py) 消除颜色置换和反射，逐组显式枚举所有无序和，检查输出计数和分片覆盖、是否重现文献五个代表及公开的那一例。

## 正对照与吞吐

在授权 EPYC Linux 平台完成编译和正对照。独立 Python 枚举与 C++ 都得到公开代表在本排序中的编号 80734（11 尺编号 33、109、3090）。[返回的分拆](positive81.jsonl) 经逐和检验覆盖 [81]，模换色与反射等于作者公开例。从区间每隔 500 取一个三元组的 1,243 案例样本，在单核上处理 2,801,240 个十尺、51,897,423 个不交对、1,692,019 个三元组，耗时 7.454 秒，平均 6.00 毫秒/案例。

[代表整理与直接扩展核验](representatives.py) 在 `audit.py` 完成全覆盖检查后使用，输出规范数组、哈希、每侧端点加到八组各自造成的具体重复和值。公开代表的十六次均有冲突，见[正对照扩展记录](positive-attachments.json)。

## 完整性

以 `0` 表示原点 `1`，反射为 `p→80−p`。11 尺按 81 位掩码数值排序。遍历序号 `i<j<k` 的不交三元组，且只保留三元组与反射三元组中字典序较小者或两者相等者。无序十尺组合也按递增下标枚举。对每个 case，十尺索引的键为最低和最高各 12 位的点占用模式，枚举余点在这些位上的**全部子掩码**，并作完整 81 位相容检验。不交十尺构成图，三角形恰对应三个不交的十尺。余 18 点从小到大分给两个容量 9 的颜色，同一颜色下全部正差必须互异；第一点固定给第一组消除交换重数。最小九尺跨度为 44，可检查两个端点与次端点的必要距离。程序枚举所有符合条件的赋色。对反射不变的三元组，最终解的反射仍可能多报，审计时再次规范化全部八类。
