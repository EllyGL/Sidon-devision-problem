# [83] 精确覆盖计算的复核说明

[83] 的搜索域由 H82 和十二点 Golomb 尺最小跨度 85 共同限定。若 [82] 的每个八色强 Sidon 划分均为 `11²10⁶`，则从 [83] 划分删除任一端点都要求该端点属于十一元类，原大小型必为 `11³10⁵`。两端可以同类。枚举三把不交十一尺、涵盖两端并按全区间反射去重，得到 52,371,452 个三元组。每案穷举五把十尺对剩余 50 点的精确覆盖。

从项目 [源码包](https://github.com/EllyGL/Sidon-devision-problem/blob/main/sr8-src-20261208.tgz) 解出 `sidon/target83`，进入该目录并生成三份小端目录。两个程序使用相同输入，目录完备性另由生成器和独立枚举验证。

```sh
mkdir -p data
g++ -O3 -std=c++17 -DNDEBUG s83.cpp -o s83
./s83 gen 83 11 data/eleven.bin
./s83 gen 81 10 data/ten81.bin
./s83 census data/eleven.bin data/triples.bin
```

核对三个文件的 SHA‑256，规格列在 `catalog.json` 和 fast83 账本的 `trusted.json`。`check_manifest.py --data data` 可逐行验证三元组，运行需要 NumPy。

## fast83

从 [Release](https://github.com/EllyGL/Sidon-devision-problem/releases/tag/epyc-h20-checkpoint-20261208) 下载 `fast83-receipt.tgz`、`fast83-ledger.tgz.parts.json` 及清单所列的账本分卷。将清单和分卷放入同一目录，运行 `python3 -B join-evidence.py fast83-ledger.tgz.parts.json` 核对每卷与整包的 SHA‑256 并还原账本。解开回执和账本至同一目录。`fast83/ledger` 包含 1,024 个余数的压缩逐案记录和全域审计结果。归档包含运行时的 Linux 二进制、编译记录与对照输出。审计会检查每块的序号、三尺编号、状态、SHA‑256 和全域覆盖。

```sh
D=/absolute/path/to/target83/data
cd fast83
B=$(sha256sum hybrid | cut -d ' ' -f 1)
python3 -B fleet83.py --data "$D" --out ledger --exe hybrid --trusted "$B" \
  --workers 1 --first 0 --stop 1024 --max-hours 1 --audit --require-complete
```

重编时从 `hybrid.cpp` 构建，参见 `build-info.txt` 中的编译器。使用新账本目录重做搜索，旧账本绑定发布的 ELF 二进制。fast83 中逾越节点预算的案例返回未决，未决会阻止完整覆盖验收。

## C83V1

解开 `c83-independent.tgz`。`independent83/runs` 包含 128 份数据库，`independent83/verified` 包含逐片强制重演后的回执。`evidence/c83-structure.jsonl` 是独立只读结构审计。两份结果应按片逐一匹配，每片回执标为 `PARTIAL_REPLAY`，合并覆盖全部范围。Linux 上可执行如下全量强制重演，每一案重新计算并核对逐批摘要。

```sh
cd independent83
python3 -B replay.py --data "$D" audit --parts 128 --require-full runs/p*.db
```

`--require-full` 完成后状态为 `FULL_UNDER_M_REPLAYED`，覆盖 128/128 片。若归档的 Linux 二进制和本机不兼容，应以新编译内核生成新账本并重演。仅检查结构时移除 `--require-full`，结果状态为 `STRUCTURE_ONLY`。

两路证据为可重放的程序穷举。数学结论还依赖输入目录完备、搜索规则正确和 H82 分类成立。哈希用于核对输入、逐块完整性和重演一致性。
