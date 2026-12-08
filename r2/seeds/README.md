# seeds：找回其余四个 [81] 代表的尝试（task-5）

日期 2026-12-08。单核运行，没有在外部平台上跑，也没有联系作者。**本目录没有 82 候选，也没有找回新的 [81] 代表。**

## 公开来源检查（结论：四个代表都没有公开）

- arXiv:2611.41715 v1 源码包已下载到 `src/`（`sidon_ramsey.tex` 等）。第 814 行只说"恰五个三元组可补全，大小型 11³10³9²，互不共享色类"，没有列出元素。TeX、bbl、表格文件里都没有其余四个分拆或它们的三元组索引。第 1060 行给出 19.4 CPU 小时 / 16 进程。
- 作者仓库 `mraggi/sidon-ramsey-verification` 核查了可见提交历史（包括 d6e6cab、8801b6a、d32c0e2、6f26072 = v1.2）。`lower_partitions.json` 的历史（d6e6cab 和 8801b6a）中，8 色项始终是同一个分拆，`source="xcover3-tres11-939_3920_3996"`。树中没有搜索日志、`t3.txt`、`out*`、`err*` 或 FOUND 列表，`search/README.md` 也只给出命令。
- 结论：不重跑三元组穷举，就不能从免费公开资料中恢复其余四个代表。

## 本地程序与正控

`Four11.cs`（用 .NET 4 的 `csc` 编译为 `Four11.exe`）是一个独立的整数 Sidon 补全器，没有任何取模运算。它固定 T 个互不相交的 11 元类，枚举余点上最大的类，再按大小型对余点做 DFS。

- **正控**：运行 `Four11.exe control`，固定公开 [81] 分拆的三个 11 类和一个 10 类后，0.10 s 补全回原分拆（FOUND，361 个节点）。
- **[82]、T=4 抽样**：200 个分片中的第 0 片共 2,582 个四元组，用时 204 s，0 个可补全（`t82_shard0of200.txt`）。四元组总数 516,227，五元组只有 10 个。T=4 这一型已由 four 穷尽，本程序只算交叉抽查，不是证明。
- **[81]、T=3 恢复尝试**：每个有序三元组都计入，总数 1,242,730，相当于作者 621,365 个规范三元组的约 2 倍。在 15 分钟上限内只跑完约 1,000 个，平均约 0.7 s/个，外推需要约 240 CPU 小时，不可行，已停止。慢的原因是本程序每个三元组都现场枚举 10 元集；作者的 xc8 用预生成的 1,181 万个 10 元集做精确覆盖，约 0.1 s/个。

## 推荐的复现路线（作者原生命令，Linux/gcc）

```
gcc -O3 -march=native -fopenmp -o ssg ssg.c
gcc -O3 -march=native -o tuplas3 tuplas3.c
gcc -O3 -march=native -DSZ=10 -DGS=11 -o xc8 xc9.c -lm
./ssg 81 11; ./ssg 81 10                 # 4,030 / 11,817,176 个集合
tolines ss11_81.bin 11 > ss11_81.txt     # tolines 的定义见 search/README.md
./tuplas3 81 ss11_81.txt 3 t3.txt        # 621,365 个规范三元组
# 正控：固定公开分拆的三个 11 类，0.6 s 内 FOUND，3:9,9
# 分片 r=0..P-1，单核逐片执行：
awk -v P=$P -v r=$r 'NR%P==r' t3.txt | python3 mkl_stream.py ss11_81.txt \
  | ./xc8 81 ss10_81.bin batch "3:9,9" 600 > out_$r 2> err_$r
grep -h SOL err_*                        # 预期共 5 行
```

只跑已知可行的 `3:9,9` 型（不加 `4:8`），可以低于 19.4 CPU 小时。照作者的速度估计约 17 CPU 小时，例如 60 片、每片约 17 分钟。这条路线未在本机实跑：本机没有 gcc/WSL，curl 和 Invoke-WebRequest 的 TLS 也失败，源码只能通过 web_fetch 读取。xc8 的 FOUND 结果仍须用 `../../verify.py` 独立核验整数 Sidon 性质。

## 文件

`Four11.cs`/`Four11.exe`：程序。`t82_shard0of200.txt`、`t82_ends.txt`：[82] T=4 的日志（`t82_ends` 跑到一半被中止）。`src/`：arXiv 源码。
