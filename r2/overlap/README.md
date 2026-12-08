# 每个原色最多移出四个旧成员

对种子给定颜色标签。把第 c 个颜色初始组记为 S，目标组记为 R，本实验约束每色 `|S \ R| ≤ r`，新点 82 自由取色。它允许不同组同时改动，不同于第一轮总 Hamming 改色 ≤8。用作者种子的原方向和 x↦82−x 的反射方向分别试验。对最终三种形状 `11²10⁶`、`11³10⁴9`、`11⁴10²9²`，在 r=4，两种方向均穷尽，无见证。结合全部其他形状的结构排除，任一解在这两个定向种子中的每一个都须有至少一个旧组丢掉至少五个原成员。旧组与目标组可作任意一一配对，分支本身没有固定目标组大小。此结论限定到这两份种子，不能推出全域无解。

[逐色生成器](overlap.py) 枚举保留的全部旧成员，依次尝试添加任意非成员；新增正差必须互异且不与已用差相交。[完整搜索](rare.py) 先试所有满足标签/不交约束的 11 元行，再为余标签分配大小，逐层精确覆盖。互不相交且总大小为 82 的行必覆盖整个区间。初版仅按最少可选行数分支，在 r=3 达节点预算；稀有行优先版本随后做完 r=3 和 r=4，日志保留两者。局部范围未采用端点约束。

[独立重算器](check_overlap.py) 不导入生成器，先指定每色保留的最小 h=|S|−r 个原成员，再用包含对角项的等和表扩展，独立枚举行目录。三个形状共 728 个有标签大小指派；对每个指派，按可选行最少的剩余标签分支。两种方向分别 18.3/18.7 s 重算通过。[原方向记录](log/checked-direct-4.json)；[反射记录](log/checked-ref-4.json)。支持自行重跑，不是全局 DRAT。

另读取 [Xiu、Fan、Liang 的表 I](https://ar5iv.labs.arxiv.org/html/1405.4535#S4.T1)（I=8 行），保存和核验 [80 点原始分组](xiu80.json)。8 组各 10 点、440 个组内数对均通过。试把 [80] 平移 0、1、2 嵌入 [82]，余下两个点任意上色；3 种形状、每色移出 ≤4 的 9 个子问题全部穷尽，无见证。[日志](log/xiu4.json)。这也涵盖反射旧种子后在互为反射的区间嵌入，因为整个 [82] 可反射。作者亦曾用这份 [80] 热启动，本轮采用的是有边界的精确覆盖。

在 `sidon82` 根目录，用 Python 3.10 以上标准库重放：

```sh
python r2/overlap/test_overlap.py
python r2/overlap/rare.py --radius 4 --seconds-per-type 50 --cap-per-type 250000 --out replay-direct.json
python r2/overlap/check_overlap.py sources/paper81.json 4 --reflect --log replay-check-reflection.json
python r2/overlap/oldseed.py --radius 4 --seconds-per-type 30 --cap-per-type 125000 --out replay-xiu.json
```
