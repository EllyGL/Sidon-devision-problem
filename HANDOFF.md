# Sidon [82] 计算交接

> **已完成肯定判定。** 云端在 `full-two/part0505/run1.tsv` 的 `t2-908-3165` 找到八色划分；原始文件为 `full-two/VERIFIED-WITNESS.json`。请先阅读[完整结果和独立复核](results/README.md)。无需再跑负搜索、穷尽 GPU 核验或重开分片。下文是发现前的运行交接记录。保留数据和用户的云端实例，不擅自关机。

**当前任务是完成并独立核验最后一个大小型 `11² 10⁶`。** 目标是把 `[1,82]` 恰分为 8 个 Sidon 类。每类所有无序二元和（含 `a+a`）必须互不相同。有效见证推出 `SR(8) ≥ 83`。只有成功核验整域不可分，才可结合已核验的 81 点构造推出 `SR(8) = 82`。本手册不宣告其中任一结果。2026-12-08 16:39（北京时间）已排除 117,409 / 1,142,922 个两大型切片，GPU 独立核验 26,112 个。这两个数字仅代表该时刻，最新进度用下面的云端只读命令获取。用户要求云端持续运行，交接、验收或回收数据均不触发关机。

## 环境与连接

- 本地 Git 根目录就是 `sidon82`。在该目录运行 `git rev-parse --show-toplevel` 确认，源码相对路径是 `verify.py`、`r3/…`。无需在仓库内再建一层 `sidon82`。
- 云端是已授权的 Ubuntu EPYC/H20 实例。运行目录为 `/root/autodl-tmp/sidon82-run-f606e3955611`。这个目录的 `sidon82/` 是部署进去的源码副本，同级还有调度器、可执行文件和结果目录。现有脚本中的这些相对路径依赖云端运行目录。
- 用经用户安全授权的 SSH 登录方式或已配好的本机任务私钥。下面只用用户已配置的 SSH 主机别名作占位。用可信渠道确认主机指纹。不要在命令、文档、聊天、日志或打包文件里写密码、令牌、私钥内容，也不要把本机 SSH 配置随成果回收。以下命令只供获授权的接手人执行。

```sh
ssh "$SIDON82_SSH_HOST"  # 先将变量设为已授权的本机 SSH 配置别名
cd /root/autodl-tmp/sidon82-run-f606e3955611
export PATH=/root/miniconda3/bin:$PATH
pwd
```

## 第一件事是只读确认现况

在云端运行目录执行。已有任务时等现有进程推进，按需要取间隔足够的两个状态快照。`status_remote.py` 对正在写入的日志仅给进度估计。最终验收使用下节的覆盖审计与证书。

```bash
cd /root/autodl-tmp/sidon82-run-f606e3955611 || exit 1
export PATH=/root/miniconda3/bin:$PATH

date -u +'%Y-%m-%dT%H:%M:%SZ'
python3 ./status_remote.py --root .
for f in gpu-casechecks/summary.json full-three-sidecar/complete.json \
         full-two/sweep-audit.json full-two/final-ledger-audit.json \
         gpu-casechecks/FULLY_VERIFIED; do
  if test -s "$f"; then printf '\n%s\n' "$f"; cat -- "$f"; printf '\n';
  else printf '尚无非空文件 %s\n' "$f"; fi
done

for f in dispatch-two.pid finish-two.pid verify-campaign.pid; do
  if ! test -s "$f"; then printf '缺少 %s\n' "$f"; continue; fi
  printf '\n%s\n' "$f"; cat -- "$f"
  pid=$(tr -d '[:space:]' < "$f")
  case "$pid" in ''|*[!0-9]*) printf '无法解析 PID，核对记录\n'; continue ;; esac
  if ps -p "$pid" -o pid,ppid,stat,etime,args; then
    printf 'cwd: '; readlink "/proc/$pid/cwd" || true
    ps --ppid "$pid" -o pid,ppid,stat,etime,args || true
    command -v pstree >/dev/null && pstree -p "$pid" || true
  else
    printf 'PID 未运行，继续检查遗留子进程和日志\n'
  fi
done
pgrep -af 'dispatch\.sh|run_full_two_cert\.py|finish_sweep\.py|price-cert|verify_campaign\.py|audit_chunk\.py|streamcheck|tails_batch\.py|tail_export' || true
for f in dispatch-two.log finish-two.log verify-campaign.log full-two/queue-*.log; do
  if test -f "$f"; then printf '\n%s\n' "$f"; tail -n 5 -- "$f"; fi
done
```

若部署把 `status_remote.py` 放在运行目录顶层，使用 `python3 ./status_remote.py --root .`。PID 文件可能陈旧、PID 可能复用，子进程也可能在父进程退出后继续写。用命令行、工作目录及进程树共同判断是否属于本次运行。只看 PID 或看到 `status.json` 无法判断是否应重启。需要排查长时间无进展时，再看 `df -h .`、`nvidia-smi`、`cat /sys/fs/cgroup/cpu.max` 和对应日志，不要仅按墙钟推断故障。

| 状态来源 | 要看的内容 |
|---|---|
| `status_remote.py` | `t2_exhausted_unique` 向 **1,142,922** 推进。`t2_budget_records` 是历史预算行，重试后仍可非零。`t2_closed_chunks` 只数 `status.json`，某块的 `done < total` 表示仍未完成。`t2_candidate_ids` 有值时立刻核验相应候选。 |
| `dispatch-two.pid` | 主 sweep。部署脚本分 8 个相互独立队列，每队列 2 个 CPU 工人。每例首轮 120 秒，保留各自分块日志。 |
| `finish-two.pid` | 等主 sweep 的审计文件出现，再以每例 600 秒、1,800 秒做未完成项续跑。可在大批工人尚忙时显示为等待。 |
| `verify-campaign.pid` | 独立 CPU 前缀与 GPU 尾部证书核验。仅拾取 `status.json` 中 `done == total` 的分块。`summary.json` 中关注 `verified_cases`、`verified_chunks` 与 `errors`。有错误保留现场诊断。 |
| `full-three-sidecar/complete.json` | 三大型九尾旁路完成记录。旁路对主日志中非零尾项重放并记录明确碰撞；[独立全域复核器](r3/threecheck/README.md)另具包括零尾的全域重算能力。 |

## 研究状态与可信边界

- 已知 [81] 可分。五个恰三 11 类代表已复现并逐个验证，两端直接扩展均未得 82 点见证。[来源](sources/README.md) · [五代表复现](r3/recover81/README.md)
- 大小上界、大小型覆盖及四大型排除见 [四大型证据](r2/four/README.md) 和 [轮次说明](r2/README.md)。最终声明必须带这些论证，不能仅援引“两大型完成”。
- 三大型 `11³ 10⁴ 9` 的 64 个主分片已完成。**6,769,011** 个规范三元组、**30,075,449,689** 个按案累加相容十尺、**1,357,176** 个四尺尾选法、零见证。主搜索无端点限制。旁路只重放有尾的主日志切片，独立内核已逐案匹配 192 个样本，目前仅将有完整台账支持的结果写入结论。[三大型主程序和审计](r3/three/README.md) · [九尾旁路](r3/three/TAILS.md)
- 两大型进行中。生产的深度二切割证书与独立证书核验是不同环节。发现端的 `exhausted` 行证明运行宣告某案完成，仍需检查证书的分支覆盖与所有叶子。历史快照不会自动更新。[整数定价及证书](r3/twoedge/README.md) · [平台上下文](r3/README.md)

## 异常与断点续跑

**在重启前确认同一角色的旧进程和所有子进程均已退出，再确认没有其他调度者正在操作。** 首先照上节检查进程、日志和标记。已有运行时无需再次启动脚本。生产队列与续跑写同一批 `full-two/partNNNN`，两者不得并发写同一分块。GPU 证书核验可与生产并行，但同一块只能有一个核验写入者。

1. **主 sweep 仍活跃**。等待现有队列，不动 PID、日志、尝试编号、结束标记或 `status.json`。`finish_sweep.py` 可能正等 `full-two/sweep-audit.json`。如果主 sweep 无法正常结束，续跑的等待进程即使尚无工人也仍是活跃角色。
2. **主 sweep 确认已结束，且无其他生产写入者**。先运行 `python3 run_full_two_cert.py --mode audit --root full-two` 做快速盘点，再运行下面的严格清单审计（不带 `--require-full`）确定未决量。预算行、缺失行、半行和孤立 `.cert` 都要检查，不能补写 `exhausted`。保留 `part*.txt`、`inN.txt`、`runN.tsv`、`runN.cert`、`runN.log` 和候选。中断可能在 TSV、证书和状态提交之间发生，尤其要检查同一 `runN` 的 TSV 与证书是否一一对应。若存在截断或不匹配的尝试，由调度者在保留原始文件后选择一致的恢复快照，再重算受影响案例。不要清理生产原件来使脚本通过。
3. **有完整主 sweep 标记、续跑未活跃而仍有未决项**。核实原有 `finish_sweep.py` 的路径与命令后，由同一调度者续跑。通用的手动恢复入口（仅在确认无写入者、现有输入和尝试一致之后）是 `python3 run_full_two_cert.py --mode run --root full-two --exe ./price-cert --workers 16 --per-case 600 --passes 10`。命令从原分块清单读已完成 ID，并以新尝试文件处理尚未完成的案。不要运行 `--mode prepare` 重新生成运行中的清单。若仍有 `budget`，由调度者确定更高的单案预算，不自动无限重试。
4. **独立核验退出而主搜索仍进行**。先读 `gpu-casechecks/summary.json` 的 `errors`、相应 `partNNNN.log` 和 `native.log`，确认没有 `verify_campaign.py`、`audit_chunk.py` 或 `streamcheck` 残留写入。同样的输入、选定分支块、十尺目录和二进制摘要才能复用 `campaign.json` 与 `cases.sqlite`。由调度者使用 `python3 verify_campaign.py --workers 3 --expected 1142922` 续跑已部署的核验脚本；它重用完成块并按 SQLite 中成功提交的案跳过。摘要失配、部分 JSON 或证明块截断时需保留原件并从一致副本或新输出重新复算，不能改摘要或人工补 `FULLY_VERIFIED`。
5. **九尾旁路残留**。先确认没有旁路子进程。保留完成分片，按 [旁路手册](r3/three/TAILS.md) 检查每片并在新路径重跑未完成步骤。原批处理要求新输出目录，不能直接指向旧的 `full-three-sidecar/`。

以上是同一已授权实例内的恢复命令。重新开实例、扩大资源、运行独立三大型全域重放或新增长期任务由负责调度的人决定。

## 发现见证时

先保存候选原件，识别对应切片和尝试。若根标记尚未生成，先核验 `full-two/partNNNN/candidateN.json` 或三大型分片的真实输出路径。标记存在也要再用独立验证器验证确切字节。

```sh
# 云端运行目录。必要时换成实际候选绝对路径。
candidate=full-two/VERIFIED-WITNESS.json
sha256sum "$candidate"
python3 -B sidon82/verify.py "$candidate" --n 82 --k 8
```

必须得到退出码 0、`valid: true`、覆盖 1–82 恰一次、8 个非空类、同组 `collision_count: 0`。留存验证 JSON、退出码、候选哈希、发现日志与清单条目，交调度者确认后结束进一步负结果计算。若核验失败，保留反例及报错，不发布、不以候选状态代替完成记录。

## 无见证时的完成验收

在写入停止且快照一致后执行。11 尺和 10 尺目录要与核验过的原始目录逐字节相同，复跑应核对摘要。独立 T2 清单审计重新枚举规范二元组，逐条核对原清单并去重检查尝试。它不会验证搜索树的每个分支。

```bash
cd /root/autodl-tmp/sidon82-run-f606e3955611 || exit 1
export PATH=/root/miniconda3/bin:$PATH
sha256sum sidon82/r2/four/r82.bin sidon82/r2/four/ten82.bin
python3 -B ./audit_campaign.py sidon82/r2/four/r82.bin full-two --require-full
logs=()
for i in $(seq 0 63); do logs+=("full-three/$i.tsv"); done
python3 -B ./three-proof/audit.py --full --total 6769011 "${logs[@]}"
cat full-three-sidecar/complete.json
cat gpu-casechecks/summary.json gpu-casechecks/FULLY_VERIFIED
```

- 两大型审计应显示 `canonical_cases == exhausted_unique == 1142922`、`remaining == 0`、`witness_rows_needing_verifier == 0`。证书核验 `verified_cases == total_cases == 1142922`、`errors` 为空、`FULLY_VERIFIED` 存在且逐块 `complete.json`、`verified.tsv`、证书清单一致。独立核验必须复核所有切割节点及完整余叶；超时、失败、缺片和孤立完成标志都留作未决。
- 三大型审计要求 64 个完整分片、精确覆盖、零有效候选，并核对上节三个总数。旁路核对全部有尾候选的冲突与摘要。若报告另做了完整独立三大型重算，还要有 [threecheck](r3/threecheck/README.md) 的全域逐行审计输出。
- 四大型及更大类型的排除、算术大小型分类及目录完整性也纳入同一份论证。要发布的结论依赖所有必要范围合并成立。独立证书核验能重放搜索过程，报告中如未生成 SAT DRAT/LRAT，不将账本称为这一类格式的证书。[四大型及目录证据](r2/four/README.md)

## 回收和交付

先汇总，只下载明确列出的成果；已经发布过的小检查点压缩包不能替代全量证据。

1. 保留版本、编译/调用命令、目录摘要、日志 UTC 时间、资源记录。候选若存在，优先回收见证、独立核验与来源。负结果则回收 `full-two` 的原始分块清单与尝试日志/证书、严格清单审计，`gpu-casechecks` 的总摘要、逐块验证台账与选定证书快照、`full-three` 的 64 个主日志及 `full-three-sidecar` 中的完成清单、计数、等和记录和必要证据流。完整独立重放若另做也单独回收。大目录可留重生命令及哈希，大日志可存独立归档。
2. 打包前盘点大小和目标空间。显式列出路径，不归档整个云端 HOME 或全工作目录。稳定文件生成 SHA-256 清单。用已获授权的 SSH/SCP/SFTP 传回，解包重算哈希并本地复跑关键验收后，才把云端运行视为可回收。审查归档成员名与内容，凭据、连接信息和临时构建件不进入发布包。原始证据保留一份独立副本。
3. 把验收结论、证据位置、摘要及尚未完成的步骤交给发布负责人。发布审批与外部上传由当前发布负责人处理。按用户持续运行要求保留云端实例与原始数据，接手人不得关机、释放实例或删除原始证据。
