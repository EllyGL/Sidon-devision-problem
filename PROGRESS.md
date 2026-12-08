# 计算进度与证据位置

[项目看板](https://github.com/users/EllyGL/projects/8) · [最新运行记录 / Issue #6](https://github.com/EllyGL/Sidon-devision-problem/issues/6) · [云端实时快照分支](https://github.com/EllyGL/Sidon-devision-problem/tree/cloud-progress) · [阶段数据和校验和](https://github.com/EllyGL/Sidon-devision-problem/releases/tag/epyc-h20-checkpoint-20261208) · [接手手册](HANDOFF.md)

**最终状态：在 `t2-908-3165` 发现并独立验证了 [82 点八色见证](results/README.md)。因此 `SR(8) ≥ 83`。** 下表是发现以前打包的阶段性历史记录，而非当前结论；`cloud-progress` 是带 UTC 时间戳的云机观测。

|工作|状态|证据|
|---|---|---|
|至少 4 个 11 元类|已完整排除|[四大型证书、独立枚举与双 9 重放](r2/four/README.md)|
|81 点论文五代表|621,365 个规范三元组完整重现五个代表；两端共 80 种添法无一有效|[五代表与冲突](r3/recover81/representatives81.json)|
|`11³ 10⁴ 9` 主搜索|6,769,011 个规范分片全部完成，无解|[审计摘要](r3/three/full-audit.txt)；原始 64 个分片 TSV 见 Release|
|三大型非零尾旁路|已逐项核验：325,578 个有尾 case，1,357,176 次九尾出现，1,354,215 个绝对余集，全部有重和|[旁路说明](r3/three/TAILS.md)；完整回放证据见 Release|
|三大型独立零尾重算|第二个 K4 内核已通过 192 案及正负对照，**此快照未完成第二套全域独立重放**|[独立内核](r3/threecheck/README.md)|
|`11² 10⁶`|搜索中，共 1,142,922 个二元组反射轨道。该 Release 快照已收回 **139,776** 个完整分片的搜索账本/分支证书，及 **46,848** 个分片独立复核证据；云端继续推进|[精确覆盖和证书](r3/twoedge/README.md) · [归档实收清单及 SHA256](r3/cloud-archive-inventory.json)|

## 怎样判断结束

发现满足条件的分组时，必须由 `verify.py` 验证 1–82 恰覆盖一次、8 组非空且每组所有无序和（含双倍）唯一。在没有见证时，主搜索的 `exhausted` 行、GPU 的已核验证书、`budget` 行与尚未处理的分片须分别计数。没有完成全部证书核验前不能宣布 `SR(8)=82`。三大类型旁路并未用第二套算法对所有零尾案重新搜索，这一区别见上表。

云机上有持续运行的调度器、尾部重试及独立验算器；不要在未查现有进程时重开第二份。进度分支与 Project 中的状态用于交接，不替代最终证书。Release 的输入和归档有摘要，可独立复核；原始运行目录保留后续新增的全部证书。
