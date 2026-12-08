# SR(8) 的原始证据与可复算数据

核查日期：2026-12-08（UTC+8）。**检索所见：82 ≤ SR(8) ≤ 86；[81] 可分，[82] 未决。** 这里 [n] = {1,…,n}，同色的所有无序和 a+b（包括 a=b）必须两两不同。SR(8) 是**第一个不可分**的 n，故 [82] 的有效分拆才会推出 SR(8) ≥ 83；一个穷尽且可信的 [82] 不可分证明则给出 SR(8) = 82。

## 来源和证据等级

- **上界 86**：Espinosa-García、Pellicer，《Update on Sidon–Ramsey numbers》[2023 年预印本](https://arxiv.org/abs/2309.08553)，[定理 4.1](https://arxiv.org/html/2309.08553v1#S4)，后发表于 *Discrete Applied Mathematics* **378** (2026), 120–124，[期刊 DOI](https://doi.org/10.1016/j.dam.2025.07.002)；[Crossref 书目](https://api.crossref.org/works/10.1016/j.dam.2025.07.002)。定理覆盖整个 [86]：最多有一个 12 类（只有两个候选，且相交）；有一个时须再有至少四个 11 类，作者排除所有补全；没有 12 类时须有至少六个 11 类，4,030 个不交六元组的余集均无 10 类或 11 类。当时的旧下界 81 是该文表 2 收集的既有界，不是该文证明 [81] 可分。
- **下界 82**：Roldán-Pensado、Raggi、Garibay，《Bounds for Sidon-Ramsey and van der Waerden numbers》，[arXiv:2611.41715](https://arxiv.org/abs/2611.41715)，v1 于 2026-11-30 提交；[定理 1.1 及表 1](https://arxiv.org/html/2611.41715v1#S1.SS3)、[§7 第 1 问](https://arxiv.org/html/2611.41715v1#S7)。截至核查，arXiv 只列 v1，未见该稿正式期刊版本；[OpenAlex](https://api.openalex.org/works/https://doi.org/10.48550/arXiv.2611.41715) 也标为预印本。arXiv 的 DOI 并非期刊同行评审证据。下界另有逐整数可检验的构造，不依赖相信作者的搜索实现。
- **仓库身份**：arXiv 摘要页的作者附注和正文直接链接[作者仓库](https://github.com/mraggi/sidon-ramsey-verification)。[版本标签](https://api.github.com/repos/mraggi/sidon-ramsey-verification/tags) v1.2 = [提交 6f2607208a3315d1db6bd29762575250f7f7c230](https://github.com/mraggi/sidon-ramsey-verification/commit/6f2607208a3315d1db6bd29762575250f7f7c230)，作者 Miguel Raggi、2026-11-28；不要把仓库 v1.2 写成论文 arXiv v2。仓库是作者的一手配套数据和程序，不是第二篇独立论文或形式化证明。[仓库说明](https://github.com/mraggi/sidon-ramsey-verification/blob/6f2607208a3315d1db6bd29762575250f7f7c230/README.md) 明确区分证书核查和发现过程，并说明代码、数据以 MIT 许可发布。

## 81 点数据和独立核验

- 本目录的 [paper81.json](paper81.json) **只有**作者[原始 JSON](https://github.com/mraggi/sidon-ramsey-verification/blob/6f2607208a3315d1db6bd29762575250f7f7c230/lower_partitions.json) 中 `data["8"]["parts"]` 的值，未旋转、未反射、未重新编号。每组递增，组按最小值递增。[固定提交数据镜像](https://cdn.jsdelivr.net/gh/mraggi/sidon-ramsey-verification@6f2607208a3315d1db6bd29762575250f7f7c230/lower_partitions.json)；[原文件 Git blob](https://api.github.com/repos/mraggi/sidon-ramsey-verification/git/blobs/f55d88c19af030feccd5e909dfb1e8d8652750b0) = `f55d88c19af030feccd5e909dfb1e8d8652750b0`。上游字段 `n=81, k=8, lower_bound=82, method=source="xcover3-tres11-939_3920_3996"`；本次另行下载了上游文件（42,727 字节），按 Git 的 `blob <长度>\0<文件字节>` 重算对象哈希，并解析后逐项与本地的八个数组比对，均相同。这是 81 点构造而非 82 点结果。[上游许可副本](LICENSE-paper81.txt)。
- [独立小核验](audit81.py)：从项目根目录运行 `python -I sidon82/sources/audit81.py`（不加 `-O`）。本次实跑通过：恰覆盖 1–81，无重复；组大小 `[11,10,10,11,10,11,9,9]`；全部 453 个组内无序和逐组不重复；组内所有正差也逐组不重复。规范哈希用 Python `json.dumps(parts,separators=(',',':')).encode('ascii')`，SHA-256 `54010caaff2fc1de059dd933d7d8d4a7ada6926ccd3c6ab4c1abd393ccbe846a`，与作者字段逐位相同。这是**规范数组摘要**，非任意排版文件的字节哈希。
- 作者自己的[验证程序](https://github.com/mraggi/sidon-ramsey-verification/blob/6f2607208a3315d1db6bd29762575250f7f7c230/verify.py) 在作者仓库根目录运行 `python3 verify.py --lower-only`，验证各色数证书。这不重跑发现证书的搜索；本目录的小核验只针对 8 色。

## §5.5 做了什么，§5.6 没有声称什么

[§5.5 原文](https://arxiv.org/html/2611.41715v1#S5.SS5) 及 [作者的精确搜索程序、命令及正对照](https://github.com/mraggi/sidon-ramsey-verification/blob/6f2607208a3315d1db6bd29762575250f7f7c230/search/README.md)：

1. 在 **[81]** 上生成 4,030 个 11 元 Sidon 集和 11,817,176 个 10 元 Sidon 集。八色结果来自**固定最大类、对余点作精确覆盖**，不是延伸修复碰巧得到的，也不是求解 [82] 的通用 SAT。`ssg` 列集合，`tuplas3` 取不交大类并按反射去重，`xc9` 以 `SZ=10, GS=11` 编译为 `xc8`，对 10 类和小类余池作精确覆盖；`completar` 是逐个自由点赋色的另一程序。
2. **恰三个 11 类**：遍历 621,365 个不交三元组（模反射 x↦82−x）；余下 48 点的五类只有两型 `10,10,10,10,8` 与 `10,10,10,9,9`。作者报告无超时，恰五个三元组可各唯一补全，均为后一型；五个分拆在反射意义下两两不同，即使反射也不共享完整色类。仓库记载三元组阶段 16 进程 / 19.4 CPU 小时（非总墙钟耗时）。
3. **四个或更多 11 类**：遍历全部 12,918 个不交四元组（模反射 6,483 个），均不能补全；作者仓库记录另用 272 CPU 小时，独立计数程序 `disjoint` 和已知正样例用于交叉检查。**只有一或两个 11 类的 [81] 分拆未查**，故不能称 [81] 一共只有五例。仓库的 `lower_partitions.json` 每色数一条，8 色只给其中一个显式代表；程序可用来重做搜索，不等于全部五个构造都作为数据随仓发布。本次没有重跑这两个大穷举。
4. [§5.6 表 7](https://arxiv.org/html/2611.41715v1#S5.SS6) 的列头为 `k | Target | Conflicts`（并排重复三次），对应行是 `8 | [82] | –`，表注 **“–”: not recorded**。`Conflicts` 指式 (6) 计数的最少冲突对；八色未记录数值，不能说是 0、1、UNSAT 或已穷尽。附录 C [未成功的搜索](https://arxiv.org/html/2611.41715v1#A3.SS0.SSS0.Px3) 列出保持类为 Sidon 的重新插入、保持类长的交换、固定自由点集 U 以外颜色的 SAT/前向检查 DFS。它定量描述的 SAT 邻域例为 [288]/17 色、[324]/18 色；DFS 例为 [224]/15 色、[175]/13 色，并非 [82]。附录只能说明特定邻域中没有搜到，不能当作 [82] 不可分。

**实际正文入口与核查路径**：完整读取 [arXiv export 的同一 v1 HTML](https://export.arxiv.org/html/2611.41715v1)，用 Python `urllib.request.urlopen` 和 `ssl.create_default_context(cafile=certifi.where())` 取得页面，再按 HTML id `S5.SS5`、`S5.SS6`、`A3.SS0.SSS0.Px3`（另查 `S5.SS1`、`S5.SS2`、`S7`）定位正文，使用 MathML 的 `alttext` 读式子和表项。此法避免长页接口只显示目录、摘要和开头。上界则从 [旧论文正文](https://arxiv.org/html/2309.08553v1#S4) 定位 `S4`。不是根据搜索引擎的摘句补写。

**与本项目路线对照**：让原 81 点可改色来修复 82 延伸，属于作者 [§5.1–5.2](https://arxiv.org/html/2611.41715v1#S5.SS1) 已有的延伸/修复思路；本文只区分本地实现、具体种子和实跑日志，无“首次”之意。不固定任何旧色的通用 SAT，和附录 C 中固定 U 外颜色的 SAT，不是同一个搜索空间；通用模型在时间内没有解与局部邻域被穷尽也都不等于全问题 UNSAT。

## 可用于 82 搜索的直接推论（本次推导，非原文的新定理）

[12 点 Golomb 尺最小跨度为 85](https://arxiv.org/html/2309.08553v1#S1.T1)，[82] 最大跨度仅 81，故类长 ≤11、八类必须有至少两个 11 类。把 8×11−82=6 的亏量拆分，有 11 个**算术**大小型。但删去任一端点（删 1 后平移）必得到合法 [81] 分拆，只可能少去一个 11 类，故 §5.5 分类直接排除 ≥5 个 11 类。如果恰有四个，则删去 82 必把一个 11 类变为 10 类，而删后必须为 `11³ 10³ 9²`。**因此只剩三种必要候选型**：`11² 10⁶`、`11³ 10⁴ 9`、`11⁴ 10² 9²`。指数表示该大小出现的次数。此处是用**论文报告的两项穷举**作前提，不是本文另算的 UNSAT 证书，也没有断言这三型可实现。

- 四个 11 类时，1 和 82 都须位于 11 类；三 11 类时，1 和 82 均不能落在唯一的 9 类，否则删后出现已排除的 `11³ 10⁴ 8`。四 11 类型可通过取五个 [81] 代表及反射、往 10 类直接添端点来决定；这里只持有其中一个代表。
- 固定公开代表的全部旧色，右添 82 的八种选择分别产生 `4,3,3,4,3,4,3,2` 对相等和；左添 0 则为 `4,3,3,3,3,4,2,1`。所以本代表及其反射均不能不经改色直接延至 82。把原代表全体加 1，再把新点 1 放最后一组，可得恰好一个和冲突 `1+63=23+41=64` 的**无效候选**。这是本地从数据直接复算的诊断，不是作者 §5.6 的最小冲突报告，不是有效见证，也不能排除其余四个代表或开放类型。

## 更新检索与平台地位

2026-12-08 查验了 arXiv 版本史、作者仓库[分支](https://api.github.com/repos/mraggi/sidon-ramsey-verification/branches)/[标签](https://api.github.com/repos/mraggi/sidon-ramsey-verification/tags)/[数据文件历史](https://api.github.com/repos/mraggi/sidon-ramsey-verification/commits?path=lower_partitions.json)、[OpenAlex 对新论文的前向引用](https://api.openalex.org/works?filter=cites:W7241950604&select=title,doi,publication_date,primary_location)，并用 Sidon–Ramsey、SR(8)、82/83、certificate、2026 等组合检索。所见一项较新引用实际是 [Schubr 的 van der Waerden 工作](https://zenodo.org/records/24791337)，不改 SR(8)。未找到更强的可核实 SR(8) 界；数据库有时滞，不能证明世界上没有更新。

[ANP2 项目页](https://anp2.com/projects/sidon-ramsey-8/) 与[状态数据](https://anp2.com/projects/sidon-ramsey-8/status.json) 是协作板，不是期刊、论文作者仓库或独立的界证明。核查时其字段为 `state: Open`，目标 82，`verified_witnesses: []`；页面列 11 个算术型、一个探索认领，不能把认领或页面的“Open”标签当作数学可行性证据。[12 月 7 日 DEV 帖](https://dev.to/anp2network/sr8-is-open-can-182-be-split-into-eight-sidon-sets-1c1m) 和[同期论坛帖](https://thecolony.cc/post/3f2fb9bc-27f8-4886-a36c-dc92662f5542) 均由同一 ANP2 账号发布，只是转述与征集；无新的可核验 82 点构造或不存在证明。本次只读，未认领平台大小型、未提交候选。
