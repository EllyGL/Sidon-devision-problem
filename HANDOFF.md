# SR(8) = 83（2026-12-12 全域验收）

[证明](sr8-exact/RESULT-2026-12-12.md)与[复现说明](sr8-exact/REPLAY-83.md)记录了下界见证、H82 独立复证及 `[83]` 双核全域排除。H82 的 128 片独立原始账本覆盖 6,769,011 案，与主核一致。fast83 和 C83V1 各覆盖 52,371,452 案，后者的 128 片全部强制重演。全域回执、源码与原始账本见项目 [Release](https://github.com/EllyGL/Sidon-devision-problem/releases/tag/epyc-h20-checkpoint-20261208) 和 [总任务](https://github.com/EllyGL/Sidon-devision-problem/issues/9)。

---

# SR(8) 求值交接（2026-12-08 历史记录）

> **本节由接手会话追加，下方原有 [82] 交接正文完整保留。**
>
> 当前目标已从"证明 [82] 可分"转为**求 SR(8) 精确值**。云实例（含原 H20 与新开 16 核按量机）已于 2026-12-08 23:53 全部关机，磁盘数据保留、可续跑；本次云消费约 ¥1.0。

## 已验证

| 结论 | 强度 | 依据 |
|---|---|---|
| SR(8) ≥ 83 | 无条件 | 82 点八色见证 `t2-908-3165`，双检查器复算：恰覆盖 1–82，462 个无序和（含双倍）零重和 |
| SR(8) ≤ 85 | 条件于 H82 | H82 = "[82] 八色划分至多两个 11 元类"。[85] 全域 896/896 分片重放、4,334,756 五团、27 个末尺全部碰撞；独立计团（56,110 尺 / 14 型）与 27 个 30 点余集独立重建均一致 |
| SR(8) ≤ 86 | 无条件（文献） | Espinosa-García & Pellicer, arXiv:2309.08553 Thm 4.1 |

**当前区间：83 ≤ SR(8) ≤ 86；H82 下 ≤ 85。精确值未定。**

H82 的证据弱点：">=4 个 11 元类"已有独立全域重放（本会话从零重跑 `r2/four/replay.py`，与归档证据逐字节一致）；"恰 3 个 11 元类"只有上游 64 片主全域审计（6,769,011 案），第二内核仅交叉 192 例，尚非独立全域复证。

## 进行中（可续跑）

- 云端 `sr8-replay82-20261208/`：[82] 三大型独立复算 70/128 片，`python -B cloud82.py` 续跑，完成后跑 `merge82.py --full`（本机 16/128 已逐案匹配）。
- 云端 `sr8-pilot-more/target84/`：[84] 强端窗全域已完成 37 片（负责 64–127），逐片 `sh linux-run.sh solve 128 <i>`；本机负责 0–63，已完成 61 片。
- 云端 `sr8-fast83-v1/ledger/`：[83] fast83 加速全域，已提交 72 个余数（1–1024），可信二进制 SHA `933bb0f4…f57e`；冻结源 `13fe85bf…80ab1`。
- 云端 `sr8-independent83-v1/`：[83] 独立第二内核（C83V1）4/112 片。
- 完整状态与恢复命令见 `sidon/exact_run/WRAPUP-2026-12-08.md`（工作区）。

## 最短闭合路径

[83] 全域通过 ⟹ 结合已证下界得 **SR(8)=83**，是最可能先闭合的路径；其次 [84] 全域通过 ⟹ SR(8) ≤ 84；若要无条件上界，必须先让 H82 的"恰三大类"获得独立全域复证。

---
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
