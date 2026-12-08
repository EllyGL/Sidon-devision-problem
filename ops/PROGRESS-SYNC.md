# 云机到 GitHub 的进度记录

云机继续运行，不依赖本地 agent。仓库是私有的；不需要把 GitHub 个人令牌拷贝到计算节点。部署已使用本仓库的单独 deploy key，仅由后台进度镜像使用。不要把这个 key 或实例的 SSH 登录 key 加入任何归档。

- [GitHub Project](https://github.com/users/EllyGL/projects/8) 有 8 项任务。计算主账在 [Issue #6](https://github.com/EllyGL/Sidon-devision-problem/issues/6)，独立核验在 [Issue #7](https://github.com/EllyGL/Sidon-devision-problem/issues/7)。
- [cloud-progress/status.json](https://github.com/EllyGL/Sidon-devision-problem/blob/cloud-progress/status.json) 是**带 UTC 时间戳的观测，不是实时流**。成功启动后，云端 `cloud_reporter.py` 每 900 秒向独立 `cloud-progress` 分支追加快照；[GitHub Action](../.github/workflows/cloud-progress.yml) 读这个分支，在 #6 维护带时间戳的状态评论，不修改主分支文件。若无人处理 `budget`、核验器失败、GitHub 不可达，要分别检查。GitHub 镜像中断不会暂停求解。
- `captured_utc`、`search.t2_exhausted_unique`、`gpu.verified_cases`、`gpu.errors` 应一起看。`witness_present=true` 时取回那份原始见证并独立验；`all_gpu_verified=true` 和 `strict_audit_present=true` 也只是进入最终审核的条件。
- 归档是**静态**的，不会自动上传新增的几 GB 证明。新一轮从计算目录运行 `python3 archive_snapshot.py NEW_PREFIX`（使用唯一前缀，在有空间时执行），仅复制关闭的分块。检查并回收输出 `*-inventory.json` 中逐名列出的归档，验证 SHA-256 后发布新 Release，不覆盖已有证据。大附件分卷的顺序/拼接哈希见 `multipart-index.json`。

云端只读检查（先进入 HANDOFF.md 给出的运行目录）：

```bash
export PATH=/root/miniconda3/bin:$PATH
cat cloud-reporter.pid
ps -p "$(cat cloud-reporter.pid)" -o pid,stat,etime,args
tail -20 cloud-reporter.log
python3 status_remote.py --root .
cat gpu-casechecks/summary.json
```

镜像确认退出后，若现有专用 key 和 GitHub 主机指纹校验仍正常：`bash launch-reporter.sh`。**只恢复镜像，无须重启 CPU 或 GPU。** 不可仅凭进度评论不刷新而重建分片。云端 `github-progress-checkout` 是机器的独立状态分支工作树，不在里面提交实验源码。仓库访问权限变化、删 key 或更新 GitHub 主机指纹时需重新授权；勿改用明文令牌。
