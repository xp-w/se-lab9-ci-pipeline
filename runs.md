# 运行链接与原始日志摘录

> 公开仓库：<https://github.com/xp-w/se-lab9-ci-pipeline>  
> 本文件所有时间戳为 GitHub API 返回的 UTC；北京时间 = UTC+8。  
> 元数据由 Actions API 只读采集，存于 [`evidence/runs.json`](evidence/runs.json)（24 次运行、32 份 job 日志，采集截至 run `50458336839`）；逐次墙钟见 [`evidence/runs.csv`](evidence/runs.csv)。`evidence/raw/` 是 API 下载的原始 job 日志，保留时间戳；下面引用时只去掉时间戳前缀/终端颜色码并用 `…` 标出省略，不改写断言、数值或结论。

## 1. 先看哪一次

| 阶段 | 事件 / 提交 | 运行链接 | 结论 |
|---|---|---|---|
| 真实缺陷：首推，未修 | push `fix/lab5-rounding` @ `c956736` | [run 50457385806](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457385806) | **failure**，lab5 金额断言 `0.12 == 0.13` |
| 真实缺陷：PR #1 红灯 | pull_request，同一提交 | [run 50457487738](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457487738) | **failure**，合并被 GitHub 拒绝 405 |
| 修复后首次转绿 | push `fix/lab5-rounding` @ `7fd1c0e` | [run 50457554691](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457554691) | **success**，19 / 14 / 11+1 deselected / 21 passed |
| 同一修复的 PR 绿灯 | pull_request @ `7fd1c0e` | [run 50457559502](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457559502) | **success**；随后 PR #1 合并成功 200 |
| 性能基线：单 job、无 cache | push main @ `a4724ec` | [run 50457636777](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457636777) | **success**，墙钟 18s |
| 最终门禁受控红灯（错误断言探针） | pull_request @ `97f6899` | [run 50458193245](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50458193245) | **failure**，`101.7 == 101.71`；合并被拒绝 405 |
| 移除错误探针后最终门禁转绿 | pull_request @ `fc075a2` | [run 50458273806](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50458273806) | **success**；随后 PR #5 合并成功 200 |
| 合并后的主干绿灯 | push main @ `8377733` | [run 50458336839](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50458336839) | **success**，墙钟 16s；缓存 primary key hit |

对应 PR：[#1 真实缺陷修复](https://github.com/xp-w/se-lab9-ci-pipeline/pull/1) · [#2 并行无缓存](https://github.com/xp-w/se-lab9-ci-pipeline/pull/2) · [#3 并行加缓存](https://github.com/xp-w/se-lab9-ci-pipeline/pull/3) · [#4 串行加缓存](https://github.com/xp-w/se-lab9-ci-pipeline/pull/4) · [#5 最终门禁红灯演练](https://github.com/xp-w/se-lab9-ci-pipeline/pull/5)。

## 2. 真实失败：lab5 的金额断言不是“环境没起来”

### 2.1 原始摘录（run `50457385806`，job `155688904638`）

来源：[`evidence/raw/run-50457385806-job-155688904638-ci-gate.log`](evidence/raw/run-50457385806-job-155688904638-ci-gate.log) 第 230、247–260 行。该 step 的 GitHub 结论是 `failure`，job `ci-gate` 结论 `failure`，run 结论 `failure`。

```text
lab5 API ready (pid=2336); running contract tests
.....................                                                    [100%]
…
>       assert o["amount"] == pytest.approx(expected)   # 实际返回0.12 → 本条应红，是系统缺陷证据
E       assert 0.12 == 0.13 ± 1.3e-07
E         comparison failed
E         Obtained: 0.12
E         Expected: 0.13 ± 1.3e-07
…
lab5/tests/test_api.py:188: AssertionError
FAILED lab5/tests/test_api.py::test_create_order_amount_round_half_up - assert 0.12 == 0.13 ± 1.3e-07
…
##[error]Process completed with exit code 1.
```

> 上面省略号处原文是完整断言/报错分隔行。首个失败日志里 pytest 被仓库 `addopts=-q` 与本命令 `-q` 叠加成 `-qq`，没有打印最终计数行；点号串 `.....................` 是 21 个点中的 20 个通过 + 1 个 F。随后把脚本改为 `-o addopts= -q`（只改显示，不改断言），所以修复后的日志能看到 `21 passed` 和 `19/14/11 passed` 的明确计数。

### 2.2 这是哪条断言、错在实现哪里

- 失败测试：`lab5/tests/test_api.py::test_create_order_amount_round_half_up`，**第 188 行** `assert o["amount"] == pytest.approx(expected)`；前面第186–187行按规格算 `expected = 0.125 × 1 -> 0.13`，实际 HTTP JSON 返回 `amount = 0.12`。
- 规格依据：[`lab5/openapi.json`](lab5/openapi.json) 第120行 200 响应说明明确写“四舍五入保留 2 位小数，**ROUND_HALF_UP**”；同文件第271行 `Order.amount.description` 再写一次；[`lab5/facts.md`](lab5/facts.md) F-19 行给出该规格位置。因此期望 0.13 不是按实现倒推，也不是 AI 编造。
- 根因：修复前 `lab5/app/api.py` 用 `round(p["price"] * qty, 2)`；二进制浮点 + Python `round` 的半偶规则把 `0.125` 舍到 `0.12`，违反明示的十进制 HALF_UP。
- 修复（提交 `7fd1c0e`，只改 lab9 独立 CI 仓库副本）：

```diff
+    amount = (Decimal(str(p["price"])) * qty).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
-    order = {..., "amount": round(p["price"] * qty, 2), "state": "created"}
+    order = {..., "amount": float(amount), "state": "created"}
```

- **没有改这条断言来变绿，也没有改其他 20 条 lab5 测试或 lab1/3/4 的 app。** 原全量实验归档里的 lab5 仍保留 20 passed / 1 failed 的原始缺陷证据；修复只发生在本 lab9 仓库的 `lab5` 复制件。20 条先前通过的 lab5 用例在修复后仍通过，原来唯一 F 变绿，符合“修复实现、不放水断言”。

### 2.3 修复后真实转绿（run `50457554691` / `50457559502`）

来源：[`evidence/raw/run-50457554691-job-155689417579-ci-gate.log`](evidence/raw/run-50457554691-job-155689417579-ci-gate.log)（push）、[`run-50457559502-job-155689432619-ci-gate.log`](evidence/raw/run-50457559502-job-155689432619-ci-gate.log)（PR）。两个 run 的 `ci-gate` 均 `success`；PR run 的 job 链接：<https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457559502/job/155689432619>。

```text
19 passed in 0.02s
14 passed in 0.01s
11 passed, 1 deselected in 0.11s
lab5 API ready (pid=2153); running contract tests
21 passed in 0.12s
```

这是修复提交在云端 push 与 pull_request 两种事件上的真实输出；本地同一修复也实跑得到 `19 passed / 14 passed / 11 passed, 1 deselected / 21 passed`。报告不把本地和云端运行混写。

### 2.4 “阻断”不是口头警告：GitHub API 的实际合并回执

PR #1（head `7fd1c0e`）的 `ci-gate` 成功后，`mergeable_state = clean`；调用 `PUT /repos/xp-w/se-lab9-ci-pipeline/pulls/1/merge` 返回 **HTTP 200**、`merged: true`。而在未修复提交 `c956736` 的 PR #1 红灯期间，同一 API 返回：

```json
{"http_status":405,"response":{"message":"Required status check \"ci-gate\" is failing.","status":"405"}}
```

同一时刻 PR `mergeable_state = blocked`，失败 check-run 的详情指向 PR run `50457487738`。前后完整记录见 [`evidence/merge-attempts.json`](evidence/merge-attempts.json)、[`evidence/pulls.json`](evidence/pulls.json)、[`evidence/protection.json`](evidence/protection.json)。保护规则对 `main` 的设置：`required_status_checks.contexts=["ci-gate"]`、`strict=true`、`enforce_admins=true`、`allow_force_pushes=false`、`allow_deletions=false`。因此不是 `continue-on-error`、`|| true`、注释警告或“只给绿叉记录一下”。

## 3. 缓存 / 并行实测：全量数据与最终取舍

### 3.1 怎么计时

- `墙钟` = Actions run 的 `updated_at − created_at`，含 GitHub 排队、分配 runner、checkout/安装/测试/收尾。API 只到秒，因此是整数秒。
- `job 时长` = 该 job `completed_at − started_at`；`安装 step` 是 job 详情 steps 的时间。原始时间戳都在 [`evidence/runs.json`](evidence/runs.json)。
- 对照时测试集合不变：都是 65 条有效用例；每种配置都真实成功、各 job 计数均为 19 / 14 / 11+1 deselected / 21。托管 runner 是共享资源，样本少且调度有噪声；下表保留全部关键样本，不挑一个最好数字冒充稳定均值。

| 配置 | run（事件） | 结论 | 墙钟 | job 时长合计明细 | 安装依赖 step | 缓存实际回执 |
|---|---|---|---:|---|---|---|
| A 单 job，无 cache（基线） | `50457636777` push | success | **18s** | ci-gate 11s | pip **4s** | 未配置 |
| B1 两 job 并行，无 cache | `50457719679` push | success | **35s** | unit 11s + API 15s | unit **5s**，API **7s** | 未配置 |
| B1 两 job 并行，无 cache | `50457728256` PR | success | **32s** | unit 14s + API 14s | unit **5s**，API **6s** | 未配置 |
| B2 两 job 并行，各用独立 cache，primary 冷 | `50457836855` push | success | **18s** | API 10s + unit 8s | API restore1+install**3s**；unit restore0+install**2s** | 两个都 `Cache not found…` → `Cache saved`，`cache-hit` 空（未命中） |
| B2 同上，primary 冷 | `50457845091` PR | success | **18s** | unit 11s + API 11s | unit install**4s**；API install**5s** | 同上，两 key 都 miss 后 save |
| B2 同上，warm（同树一次空提交） | `50457904997` push | success | **20s** | unit 10s + API 12s | unit restore1+install**2s**；API restore2+install**3s** | 两个都 `pip cache-hit=true`，primary key hit |
| B2 同上，warm | `50457909278` PR | success | **16s** | unit 8s + API 9s | unit restore1+install**2s**；API restore1+install**3s** | 两个都 `pip cache-hit=true`，primary key hit |
| C 最终：单 job，组合 cache，primary 新 key 首跑 | `50458007200` push / `50458010573` PR | success | 18s / 20s | ci-gate 11s / 13s | restore1s + pip 4s（两次） | primary `hit=false`；restore-key 从前一次前缀恢复旧 cache，随后保存组合 key |
| C 最终：同树 warm，primary hit | `50458067457` push / `50458073041` PR | success | **17s / 19s** | ci-gate 9s / 11s | restore1s + pip **3s / 4s**；post 1s / 0s | 两个均 `pip cache-hit=true`、`Cache restored from key: …1245a23…` |
| C 最终：门禁演练绿灯样本 | `50458270211` push / `50458273806` PR | success | **21s / 20s** | ci-gate 13s / 12s | restore2s/1s + pip 3s/5s | 两个均 primary `cache-hit=true` |
| C 最终：合并后主干 | `50458336839` push main | success | **16s** | ci-gate 11s | restore1s + pip 4s | primary `cache-hit=true` |

### 3.2 数字说明什么（含与示例的大落差）

1. **并行不是自动加速。** 这套 65 条的测试本体非常快：最终日志里 44 条单测分三段只需约 0.44–0.65s（含 pytest 启动），21 条真实 HTTP 测试约 0.17–0.20s。耗时主要花在 runner 排队/启动和安装依赖，而不是断言。A 单 job 只要 18s；B1 拆成两个 job 后墙钟 **18s → 32–35s（+14～+17s，约 +78%～+94%）**，job 时长合计也从 11s 增加到 26s/28s，因为两套环境各 checkout、各 setup、各安装。虽然 PR 样本里两个 job 有约 7 秒重叠，仍远不划算。
2. **缓存对“并行支线”的实测前后：墙钟 35→20s（push，−15s，−42.9%）、32→16s（PR，−16s，−50.0%）；缓存命中的安装 step 从 5–7s 降到 2–3s。** 但冷 primary 的两次也恰好 18s，说明 GitHub 调度波动很大，不能把全部 −15/16s 都算作缓存纯收益。能确定的是：两 job 都明确打印 `cache-hit=true`、从 primary key 恢复，缓存确实生效；并行支线的作业总 compute 仍比单 job 多。
3. **最终选择 C：单 job + pip cache。** 热缓存 5 个 primary-hit 样本墙钟为 **17、19、21、20、16s**，排序 16/17/19/20/21，**中位 19s，范围 16–21s**；相对唯一无缓存单 job 基线 18s，最好样本 −2s（−11.1%），中位反而 +1s（+5.6%）。安装 step 4s → 热缓存 3–5s（中位 4s），提升很小且被约 1s 的恢复/保存开销抵消。**诚实结论是：本套件小到由平台固定开销主导，缓存没有带来示例 4m10s→1m35s 那种戏剧性收益；不能编一个漂亮均值。** 但单 job 没有并行的重复环境成本，缓存也不改变测试语义、配置复杂度低，依赖变多时稳定受益，所以最终保留它而不是更慢的并行支线。
4. 附加的并行+缓存主干 run `50457984889` 墙钟 39s：两个 job 启动相差约 15s、安装 step 分别 6s/3s，属于调度抖动/冷作用域的反例，也是“不能只看单个最好样本”的原因。基线、缓存冷启动等样本的完整值都在上表/CSV。

### 3.3 缓存键怎么定、为什么这样定

最终 [`.github/workflows/test.yml`](.github/workflows/test.yml)：

```yaml
- name: Restore pip download cache
  id: pip-cache
  uses: actions/cache@v6
  with:
    path: ~/.cache/pip
    key: ${{ runner.os }}-${{ runner.arch }}-pip-py3.12-${{ hashFiles('requirements-unit.txt', 'requirements-api.txt') }}
    restore-keys: ${{ runner.os }}-${{ runner.arch }}-pip-py3.12-
```

- 本次真实解析出的 primary key（日志原文，`Linux-X64-pip-py3.12-1245a23b8c55cb5275d5bfc408ed555a5850240f65d50ce0022c0407c321ebd9`）由 runner OS=`Linux`、arch=`X64`、Python=`3.12`、两个 requirements 文件的 `hashFiles` 摘要组成。`hashFiles` 的摘要不是随手取 commit SHA：**锁定的依赖声明变一个字就换 key**，从而不复用可能缺包的旧 wheel 缓存；只改测试/文档则仍复用。
- **OS + CPU 架构 + Python 次版本**参与 key，因为 wheel 是否可用/ABI 依平台与 Python 版本而变；runner 镜像升级不会直接碰巧拿错平台的二进制。补丁版本由 `setup-python` 的 `3.12` 解析（本次日志为 Python 3.12.16），pip wheel 对补丁版本一般兼容；若未来要求更严格可把补丁号或 lockfile 哈希纳入。
- `restore-keys` 只共享同 OS/arch/Python 的**前缀**：依赖变更导致 primary miss 时仍可恢复旧下载缓存作兜底，随后该次运行成功后保存新 primary；pip 会校验 wheel 完整性并按新 requirements 安装，旧缓存不会让错误版本通过测试。日志里 primary miss 时 `pip cache-hit=false`，命中时 `true`，两者都没被隐藏。
- 只缓存 `~/.cache/pip` 下载物，**不缓存 pytest 结果、不缓存 site-packages、不 `|| true`**；每次仍真实安装依赖、重新跑全部 65 条。缓存键不含 token/秘密；公开依赖名与哈希也不是凭据。
- B2 并行实验为每个 shard 用独立命名空间：unit=`Linux-X64-pip-py3.12-unit-a5eb3e1d…077b`（`hashFiles('requirements-unit.txt')`），API=`Linux-X64-pip-py3.12-api-ad0ae68a…dcc90`（`hashFiles('requirements-api.txt')`），避免不同依赖集的缓存互相覆盖。最终 C 安装两文件于同一环境，故用组合 key；具体配置演化保存在 `evidence/configurations/test-v1…v4`。

## 4. 最终工作流本身的失败→转绿演练（PR #5）

真实 lab5 缺陷已证明“失败因业务断言、修实现后转绿”。为了确认**优化后的最终 YAML** 仍真的能红灯拦住合并，而不是只停留在旧 v1 配置，PR #5 又从最终主干拉出 `demo/gate-red-then-green` 做一次可复原的受控故障注入：

1. commit `97f6899` 只临时加入 `lab1/tests/test_ci_gate_probe.py`，明确标注 `TEMPORARY gate drill`，故意把 `final_price(100,0.10,"general")` 的期望从规格的 101.70 写成 101.71。
2. push run [`50458186047`](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50458186047) 与 PR run [`50458193245`](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50458193245) 都是 **failure**。后者 `mergeable_state=blocked`，`PUT /pulls/5/merge` 返回 **HTTP 405**：`Required status check "ci-gate" is failing.`。这次只有错误探针失败，其他 19 条 lab1 用例通过；step 因非零立刻停止。
3. commit `fc075a2` 删除该临时探针（没有放宽任何原测试）。push [`50458270211`](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50458270211) 与 PR [`50458273806`](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50458273806) 均 **success**，随后同一个 PR merge API 返回 **HTTP 200 / merged:true**，合并提交 `8377733`。最终树没有该探针文件，测试仍为 65 条。

PR 红灯原始摘录（[`evidence/raw/run-50458193245-job-155691445843-ci-gate.log`](evidence/raw/run-50458193245-job-155691445843-ci-gate.log) 第265–279行，去时间戳）：

```text
E       assert 101.7 == 101.71 ± 1.0e-04
…
FAILED tests/test_ci_gate_probe.py::test_ci_gate_probe_wrong_expectation - assert 101.7 == 101.71 ± 1.0e-04
1 failed, 19 passed in 0.04s
##[error]Process completed with exit code 1.
```

这次是**断言本身写错**（期望101.71，规格答案是101.70）；第2节的 lab5 是**断言正确、实现错误**。两者合起来分别证明测试能失败、流水线会阻断、修错后能转绿，且最终配置也有效。

## 5. 最终绿灯与缓存命中原始输出

来源：[`evidence/raw/run-50458336839-job-155691888686-ci-gate.log`](evidence/raw/run-50458336839-job-155691888686-ci-gate.log)（合并后在 `main` 的 push，job `155691888686`，`success`）：

```text
Cache restored from key: Linux-X64-pip-py3.12-1245a23b8c55cb5275d5bfc408ed555a5850240f65d50ce0022c0407c321ebd9
pip cache-hit=true
19 passed in 0.02s
14 passed in 0.02s
11 passed, 1 deselected in 0.40s
lab5 API ready (pid=2183); running contract tests
21 passed in 0.17s
Cache hit occurred on the primary key Linux-X64-pip-py3.12-1245a23b8c55cb5275d5bfc408ed555a5850240f65d50ce0022c0407c321ebd9, not saving cache.
```

## 6. 证据边界

- 这些是真实 GitHub 托管 runner 的运行；链接为公开仓库的 Actions 页面。没有伪造截图、抄手册示例耗时或把 schedule 未运行的 lab6/7/8 写成已通过。
- 新建/推送/PR/保护规则/合并回执均由本机经已登录的 GitHub 凭据实际操作，HTTP 响应原样保存在 `evidence/`；`raw/` 为逐 job 原始日志。GitHub API 秒级时间精度有限，测试耗时随 runner 波动，本报告没有宣称统计显著。
- 公开仓库为保护隐私只放脱敏报告（学号不完整明文）；平台提交副本另行填完整信息。
