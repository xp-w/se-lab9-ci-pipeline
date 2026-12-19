# 原始运行证据索引

采集对象：`https://github.com/xp-w/se-lab9-ci-pipeline` 的 GitHub Actions。采集方式：只读 GitHub REST API（`/actions/runs`、`/actions/runs/{id}/jobs`、`/actions/jobs/{id}/logs`、`/pulls/{n}`、`/branches/main/protection`）及 merge API 的实际回执。采集截至 2026-12-19 run `50458336839`（UTC 07:10:48–07:11:04）；之后只新增文档提交，不改变任何代码/测试/config结论。

## 文件

| 文件 | 内容 |
|---|---|
| `runs.json` | 本快照包含的 24 次 run（15 次 push、9 次 pull_request；20 success、4 failure）；每次含 event/head sha/status/conclusion/created/updated/wall_sec/html_url、每 job id/起止/秒、每 step 起止/秒、对应原始日志路径 |
| `runs.csv` | 与 runs.json 同源的扁平墙钟/结论概览，便于排序复算 |
| `pulls.json` | PR #1–#5 的 head SHA、merged_at、merge commit SHA、URL、状态/合并结果 |
| `protection.json` | 最终 `main` 保护规则回读：必需检查 `ci-gate`，strict、enforce_admins 等 |
| `merge-attempts.json` | 四次真实 merge API 回执：PR#1 真缺陷红405→绿200；PR#5 最终门禁错误探针红405→绿200 |
| `configurations/test-v1-serial-nocache.yml` | 首版串行、无缓存（真实失败红→真缺陷修复后在 run50457636777 计基线18s） |
| `configurations/test-v2-parallel-nocache.yml` | B1 并行两 job 无缓存（PR#2；35/32s，更慢） |
| `configurations/test-v3-parallel-cache.yml` | B2 并行两 job、各自 pip cache（PR#3；冷18/18s，热20/16s） |
| `configurations/test-v4-serial-cache-final.yml` | C 最终采用、当前主干 `.github/workflows/test.yml` 的精确快照 |
| `raw/run-<run>-job-<job>-<name>.log` | 32份逐job原始日志，从 API 响应字节直接写盘不改写；含UTF-8 BOM/ANSI控制符/GitHub时间戳均为原样 |

## 证据边界

- Actions API 的时间戳是秒级；共享托管 runner 的排队/分配存在波动，性能表列所有关键样本，不把一次最好样本当稳定均值，详见 `runs.md` §3。
- 原始日志多数含`##[error]Process completed with exit code 1.`等真实标记；`runs.md`的摘录只去掉时间戳/颜色码/省略上下文，断言数值保留。不要直接编辑`raw/`当新证据；新运行请重新导出并记录ID/时间。
- PR#5 的临时探针已在 `fc075a2` 删除，最终 main 树没有它；真实缺陷修复只在本仓库 `lab5` 副本，原归档 lab5 保持原样。
- 本目录没有凭据/token；不包含 GitHub 登录 cookie 等。
