# 81 → 82 热启动修复基线

目标为区间 `[1,82]` 的八色分拆；每组内**含对角线**的无序二元和两两不同。给定[论文的 81 点证书](../sources/paper81.json)后直接添 82，或先对旧区间反射 `x ↦ 82−x` 再添 82。**任何旧点都可移动**；没有冻结完整色类、没有硬编码目标分组大小、没有提交到外部平台。算法是本次的启发式实现，不是复现作者的精确覆盖，不是不可行性证明。[论文 §5.5](https://arxiv.org/html/2611.41715v1#S5.SS5)找到了 81 点见证；[§5.6 表 7](https://arxiv.org/html/2611.41715v1#S5.SS6)未记录 82 点最小冲突数。[81 数据及固定上游版本](../sources/README.md#L11-L15)。

## 82 点实跑结果（2026-12-08）

**本轮没有发现见证**。两条运行的最好完整着色均停留在各自的第 0 步（直接插入）；不是“搜索将 2 改善为 1”。两个候选的覆盖和组数均正确，但独立程序确认为无效。表中的步数、CPU 秒和峰值为实际值；同一轮约 6 分钟墙钟。

| 起点 / 策略 | 随机种子 | 实际步数 | 墙钟秒 / CPU 秒 | 峰值工作集（字节） | 旧点最大变动数 | 最好碰撞对 |
|---|---:|---:|---:|---:|---:|---:|
| 直接 / tabu | 820081 | 19,617,024 | 360.0043 / 338.7344 | 17,137,664 | 80 | 2 |
| 反射 / eject | 819782 | 39,223,040 | 360.0007 / 339.0781 | 22,069,248 | 81（含未着色点） | 1 |

两种方法均在搜索过程中移动/驱逐过全部 81 个旧点。直接法实际交换了 2,647,961 次；反射法实际观察到 1–11 洞，单步最多驱逐 3 点。距离和计数描述实际走过的状态，不是覆盖证明。[直接候选](direct-tabu.json)的第 8 组有 `22+82=40+64=104` 和 `36+82=56+62=118`；[反射候选](reflected-eject.json)仅有第 8 组 `20+82=42+60=102`。机器可读的[碰撞、各组大小、资源、源码/种子/结果哈希](summary.json)均已留存。仅经过有限时间的启发式未找到解，不能推出 `[82]` 不可分。

## 评分、邻域与候选

[单线程求解器](Repair.cs)维护每色每个和的计数 `m`；完整分拆的代价是对颜色及和值求 `Σ binom(m,2)`，并非有冲突和值的个数、也不是违规点数。零代价 + 恰好覆盖区间才是候选解。完整分拆按 JSON 数组的数组写盘；只在严格改进时替换，所以保存的可能是**初始**着色。

- **tabu**：从把 82 放入最低代价的颜色开始。每步从参与当前碰撞的点随机取至多 9 个，评估各点至其余 7 色的精确改单点增量。每 5 步另遍历该点与每个异色点的换色增量；平手随机打破，逆移受短期禁忌罚分。停滞约 180–202 步时，可回到最优状态或初始旧点，或就地扰动；1–6 次任意点换色，不要求立刻改善。可经过多冲突状态。
- **eject**：八色始终无冲突的**部分分拆**，空位初始为 82，任意旧点均可被驱逐。尝试把洞 `x` 填入颜色 `C` 时，新增的和 `x+y`（含 `y=x`）各不相同。如果它恰等于原有和 `a+b`，本次须从 `C` 移走 `a,b` 中至少一个，或者（`y` 是旧点时）移走 `y`。因此驱逐集是这些约束的击中集。枚举有界击中集，平手随机、给快速撤销加罚，优先最少驱逐。每步考察全部洞和通常全部颜色（概率 1/31 仅考察一个色）；通常至多驱逐 2 或 3 点，无候选再尝试至多 4 点。另设随机开洞、重启；不等价于穷尽所有 4 点邻域。洞数 ≤3 时每步尝试临时贪心补全，洞多时每 128 步一次；只保存完整候选。部分状态的 0 碰撞**不是解**。

`max_old_hamming` 是一个实际步末与本配置原色不同的旧点数的最大值，不是已穷尽半径。eject 的留空也计作不同，反射配置对比的是反射后的种子。`changed_distinct_old` 是跨整场曾被移动/驱逐的不同旧点总数。`single_moves/double_moves` 在 tabu 是单点/交换步数，在 eject 是驱逐 1/2 个旧点的步数。`evaluations` 在 tabu 计受评动作，在 eject 计带约束的击中集搜索所到达的成功叶（可以重复）；均不等同于互异分拆数。`committed_point_changes` 不计重启整状态替换，eject 也不计 kick 及临时贪心补全。峰值是本体进程 Windows `PeakWorkingSet64`，不含 shell、编译、独立证书核验；CPU 是本体累计处理器时间。每个配置只有一个搜索线程。

## 命令与回归

在本目录下使用 Windows PowerShell。编译器是 Microsoft C# 5 `4.8.4084.0`，运行时为 x64 .NET Framework CLR `4.0.30319.42000`，Windows 10.0.19045，处理器为 Intel Core i5-9500 @ 3.00 GHz（系统可见 6 个逻辑处理器）；无 `supportedOS` 清单的进程自报 OS 版本为 6.2.9200，这是兼容性版本。核验使用 Python 3.9.7 标准库。自定义 xorshift32 种子，固定**步数**与同源二进制可复现路径；墙钟限时会使总步数因机器负载变化，见日志结束行。代码每 256 步检查一次时间；本次每配置 360 秒后结束。两次正式搜索并行，未运行其他热启动搜索线程。

```powershell
& C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /optimize+ /platform:x64 /r:System.Web.Extensions.dll /out:Repair.exe Repair.cs
& .\Repair.exe --selftest
& .\Repair.exe .\toy6.json tabu 111 20000 3 toy-tabu | Tee-Object -FilePath toy-tabu.log
& .\Repair.exe .\toy6.json eject 222 20000 3 toy-eject | Tee-Object -FilePath toy-eject.log

& .\Repair.exe ..\sources\paper81.json tabu 820081 2147483000 360 direct-tabu | Tee-Object -FilePath direct-tabu.log
& .\Repair.exe ..\sources\paper81.json eject 819782 2147483000 360 reflected-eject --reflect | Tee-Object -FilePath reflected-eject.log

python -B report.py
python -B ..\verify.py direct-tabu.json --n 82 --k 8
python -B ..\verify.py reflected-eject.json --n 82 --k 8
```

实测：`--selftest` 穷举 `[8]` 的全部 6,561 个三色着色，逐个与直接枚举各组数对所得能量比较，并穷举 104,976 个单点换色增量；另对随机部分分拆的 5,748 次插入与穷举该小色类所有驱逐子集所得最小基数对照，通过。单独覆盖 `1+3=2+2` 和非法输入种子。在[六点种子](toy6.json)上，直接添 7 分数为 `[1,2]`，必须移动旧点。两种方法均第 3 步找到无冲突完整着色，并有 2 个旧点改色；[tabu 小例](toy-tabu.json)及 [eject 小例](toy-eject.json)均通过[独立验证器](../verify.py)。

审计入口：[汇总程序](report.py)、[搜索原始日志（直接）](direct-tabu.log)、[搜索原始日志（反射）](reflected-eject.log)。日志为 Windows PowerShell `Tee-Object` 原始 UTF-16，[直接 UTF-8 版](direct-tabu.utf8.txt)、[反射 UTF-8 版](reflected-eject.utf8.txt) 由汇总程序无损转码。不要把被独立验证器拒绝的非零候选当作见证。
