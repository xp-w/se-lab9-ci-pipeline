# 实验九：把 lab1–lab5 测试接进 CI 流水线 实验报告

| 项 | 内容 |
|---|---|
| 姓名 / 学号 | 吴小鹏 / 3124****33（公开仓库版脱敏；平台提交副本为完整学号） |
| 班级 | 软件工程卓越班 |
| 实验环境 | 本机 Windows 11 10.0.22631 · Python 3.12.10 · pytest 9.2.0 · Flask 3.1.3 · requests 2.34.2 · Git 2.47.1；云端 GitHub 托管 runner（日志 `Image: ubuntu-26.04`）· Python 3.12.16 · Actions runner 2.338.2 |
| 仓库 | <https://github.com/xp-w/se-lab9-ci-pipeline>（public，默认分支 `main`） |
| 实验用时 | 约 20 分钟连续执行；GitHub 提交时间为 2026-12-19 15:00–15:11（北京时间） |
| 提交日期 | 2026-12-19 |
| AI 使用 | 用了；DeepSeek Harness 的 `deepseek-flash` 代理在本轮一次用户授权下实际写 workflow/脚本、执行与修复、采集原始日志并整理报告；见 §6，不伪造成多轮人类对话 |

> **交付索引**：截图要求 `.github/workflows/test.yml` + `pyramid.md` + run 链接/日志摘录 + `report.md`。本仓库对应为 [`.github/workflows/test.yml`](.github/workflows/test.yml)、[`pyramid.md`](pyramid.md)、[`runs.md`](runs.md)（链接与摘录，原始日志在 [`evidence/raw/`](evidence/raw/)）、本报告；原始元数据在 [`evidence/runs.json`](evidence/runs.json)，可上传的本地提交副本另整理为 `lab9_提交包/`。

## 1. 任务与我的理解

这次不是再给某个业务函数补测试，而是把已经完成的 lab1–lab5 测试变成**每次推送/提 PR 都真实执行、失败就拒绝合并、任何人都能点进去看原始结果**的反馈系统。截图的核心词是“能触发、能阻断、能看结果”：只写一份看起来正确的 YAML 不算，必须有一次由真实测试失败导致的红色运行、一条确实被保护的合并请求，以及修复后同一套测试变绿的证据；测试金字塔和耗时数字也必须从这个仓库实际数/实际测，不能用理想架构或手册示例替代。

我理解到的三个难点：

1. **绿色必须可信**：lab5 依赖一个真实监听的 Flask 服务且各用例共享库存；启动等待、`|| true`、`continue-on-error` 或只跑不连服务的 mock 都会制造假绿。我的门禁必须启动真实进程、等它就绪、每条前复位状态，并保留非零退出码。
2. **阻断是仓库规则与 job 结果的组合**：`on: [push, pull_request]` 只负责触发，不能自动阻止合并。要有失败即红的必需检查，还要在 `main` 上开启 branch protection；我会实际尝试红灯合并并保存 GitHub 的 405 回执。
3. **“接进去”不等于把数量凑成教科书**：lab1–lab5 切片本来没有 UI；lab5 还有一个归档中故意保留红的真实缺陷。前者要如实披露 0 UI 的缺口，后者要在不篡改断言的前提下给出可解释的修复/转绿路径。

### 任务包与截图的不一致（真实发现的规格缺口）

任务包 `lab9/README.md`、`audit_template.md`、`check_audit.py` 仍是旧的“审 AI 的 12 条接口用例、交 audit_table/conclusion/ai_log”，没有 lab1–lab5 源码；而截图明确要求 CI 流水线，并注明“以本页要求为准”。同机 V4.3 手册 §0 的差异表也明说平台实验九已改成 `.github/workflows/test.yml + pyramid.md + run 日志/链接 + report.md`。**我按截图和手册 §0 做 CI，没有拿旧审计题的 `check_audit.py` 验收冒充完成新题。** 同机全量归档有之前真实完成的 lab1–lab8，我从中复制 lab1、lab3、lab4、lab5 的 app/tests/spec 到独立仓库；没有重新发明被测程序，也没有把旧任务的 audit 文件复制进交付。

另一个口径缺口是“本仓库三层比例”没有说计原始收集还是有效断言。我两种都列出，但主口径取有效用例 44:21:0，并明确剔除哪一条无效 Mock 反例；这样既不隐瞒原始 `11 passed, 1 deselected`，也不拿假测试灌水。

## 2. 环境与准备

本机验证（原始命令输出的摘要；Git Bash 执行两个在 CI 也使用的脚本）：

```text
$ python --version
Python 3.12.10
$ python -c "import pytest, flask, requests; print(pytest.__version__, flask.__version__, requests.__version__)"
9.2.0 3.1.3 2.34.2

$ bash scripts/run_unit_tests.sh
lab1 price / tax unit tests:       19 passed in 0.03s
lab3 classify unit tests:          14 passed in 0.02s
lab4 Stub/Mock unit tests:         11 passed, 1 deselected in 0.07s
$ bash scripts/run_lab5_api_tests.sh
lab5 API ready (pid=408); running contract tests
21 passed in 0.87s
```

云端实际安装与测试版本在 Actions 日志 `Set up Python 3.12`/pip 段可见：Python `3.12.16`、pytest `9.2.0`、Flask `3.1.3`、requests `2.34.2`；runner 镜像 `ubuntu-26.04`。workflow 使用当前可解析的 `actions/checkout@v7`、`actions/setup-python@v7`、`actions/cache@v6`，不是只在本地模拟一个 `run_tests.sh`。

仓库准备：复制归档文件后在本地 `git init -b main`，提交者身份用 `xp-w <183222536+xp-w@users.noreply.github.com>`，经 GitHub API 新建 public 仓库 `xp-w/se-lab9-ci-pipeline` 后首次 push。原归档目录保持 clean、未被本实验改写；CI 仓库是独立工作副本。公开仓库不放完整学号；平台提交副本填完整信息。

## 3. 过程与数据（核心）

### 3.1 基线：先看见真实的红

把 lab1–lab5 放入独立仓库后，未改任何被测实现/断言的首个 push（run [`50457385806`](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457385806)）结果是 **failure**。这不是环境没装好：pip 安装成功，真实 Flask 已到 `lab5 API ready (pid=2336); running contract tests`，单元部分全部绿，lab5 输出 `....................F`，唯一失败是 `test_create_order_amount_round_half_up` 的 `assert 0.12 == 0.13`。首版只是串行、无缓存的 `ci-gate` job；这一红既是基线，也是后面第③项要解释的真实失败构建。

修复后在合并到主干的同一串行无缓存配置上（run [`50457636777`](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457636777)）首次得到全绿且可计数的基线：

```text
19 passed in 0.03s
14 passed in 0.03s
11 passed, 1 deselected in 0.24s
lab5 API ready (pid=2211); running contract tests
21 passed in 0.16s
```

基线判断：测试本体快、确定性好；lab5 原本唯一 F 是规格/实现不一致的真实系统缺陷，不是用例/环境问题。此后性能实验的比较对象固定为这 65 条有效用例。

### 3.2 实施轨迹（实际发生，有 commit/run 可查）

| 步骤 | 实际改/加什么 | 数字/结果 | 证据 |
|---:|---|---|---|
| 1 | 新建仓库；独立复制 lab1/3/4/5 的真实 app/tests/spec；写串行无缓存 workflow、依赖清单、启动真实 Flask 的脚本 | 首 push **failure**；PR #1 同提交也 **failure** | commit `c956736`；run 50457385806 / 50457487738 |
| 2 | 开启 main 保护 `ci-gate`；红灯时实际调用 merge API | HTTP **405** `Required status check "ci-gate" is failing.`；PR `blocked` | [`evidence/merge-attempts.json`](evidence/merge-attempts.json) |
| 3 | 提交 `7fd1c0e`：只在 CI 副本用 Decimal + ROUND_HALF_UP 修金额；pytest 命令改 `-o addopts= -q` 仅为显示计数 | push/PR 都 **success**：19/14/11+1 deselected/21 passed；merge API **200** | run 50457554691 / 50457559502；PR #1 merge `a4724ec` |
| 4 | 记串行无缓存基线；随后试 B1 两独立 job 并行无缓存（分支 `perf/parallel-nocache`） | 基线 18s；B1 push 35s、PR 32s，**更慢** | run 50457636777、50457719679、50457728256；PR #2 |
| 5 | 试 B2 两 job + 各自 pip cache，冷后同树空提交复测；合并实验分支 | 冷 18/18s miss；热 20/16s primary hit | run 50457836855、50457845091、50457904997、50457909278；PR #3 |
| 6 | 试 C 单 job + 组合 pip cache（分支 `perf/serial-cache`）；冷后同树复测，选定为最终；合并 | C primary 新首跑18/20s；热17/19s；后主干16s | run 50458007200、50458010573、50458067457、50458073041、50458336839；PR #4 merge `832e701` |
| 7 | 在最终配置上做受控红灯演练：PR #5 临时加错误断言101.71 → 红并被405拒绝 → 删除错误探针 → 绿并200合并 | 红日志 `1 failed,19 passed`；绿恢复 65 passed；最终树无探针 | commits `97f6899`→`fc075a2`；PR #5 merge `8377733`；run 50458186047/50458193245→50458270211/50458273806 |
| 8 | 归档 API 元数据、32 份原始 job 日志、保护规则/合并回执；写 `pyramid.md`、`runs.md`、README、本报告 | 文档不影响测试集合；证据快照截至 run 50458336839 | [`evidence/`](evidence/)；本文档提交 |

### 3.3 关键数据表

#### ① 测试金字塔：实际 44 : 21 : 0（详见独立 [`pyramid.md`](pyramid.md)）

| 层 | 实例构成（pytest 收集并参与门禁） | 有效数 | 占比 |
|---|---|---:|---:|
| 单测 | lab1 19（test_price 13 + 审计后 test_ai 6）；lab3 14（含 6 个参数化边界）；lab4 Stub 7 + Mock 有效4（原始5，剔除1反例） | **44** | **67.7%** |
| 接口/服务内集成 | lab5 真实 HTTP 到真实 Flask，21 条 | **21** | **32.3%** |
| UI/E2E | 本仓库/主干 0 | **0** | **0.0%** |
| 合计 | 原始收集66，1 deselected 的反例不计有效 | **65** | 100% |

- 对账来源：最终主干日志 `19 passed`、`14 passed`、`11 passed, 1 deselected`、`21 passed`；有效合计 19+14+11+21=**65**，`44/65=67.7%`、`21/65=32.3%`。若按原始收集不剔除反例是 45:21:0（68.2%:31.8%:0%），但那条 `test_overmocked_example_documented` 只调用 Mock 自己，没执行真实 `OrderService`，不配当测试证据。
- **比例为什么不合理/为什么如此**：67.7% 单测、32.3% 接口对这批纯函数+JSON 合约的小服务是可解释的；lab1/3/4 本来就按单元测试方法出题，lab5 按接口规格出题。缺 UI 层是真缺口：没有浏览器走通登录/列表/慢刷新，所以它是课程 lab1–lab5 切片，不是健康完整产品的金字塔。lab8 的 6 条 Playwright 测试是另一份产物（归档实测6 passed in7.14s，需真浏览器和站点，含异步慢渲染），本次按范围不放主门禁，也不伪造 UI 覆盖。数量也不等于质量；主门禁保留全部有效案例比凑漂亮比例更重要。

#### ② 触发与阻断：最终 workflow 与真实保护规则

最终 [`.github/workflows/test.yml`](.github/workflows/test.yml) 是 `on: push:` 与 `on: pull_request:` 两种事件；`permissions: contents: read`；唯一 job `ci-gate` 依次 checkout → setup Python3.12 → 恢复 pip 下载 cache → 安装依赖 → `bash scripts/run_unit_tests.sh` → `bash scripts/run_lab5_api_tests.sh`。没有 `continue-on-error`、没有 `|| true`、没有吞退出码；两个脚本 `set -euo pipefail`，非零自然使 job/run 失败。唯一的 `-k "not overmocked_example_documented"` 按测试有效性排除，不是掩盖失败。

- `main` 保护通过 GitHub API 实际设置并回读：[`evidence/protection.json`](evidence/protection.json) 显示 `required_status_checks.contexts=["ci-gate"]`、`strict=true`（要求分支与 main 同步）、`enforce_admins=true`、`required_conversation_resolution=true`、`allow_force_pushes=false`、`allow_deletions=false`。无“只告警/允许管理员绕过”。
- 真实缺陷红灯 PR #1：`mergeable_state=blocked`，`PUT .../pulls/1/merge` → **405** `Required status check "ci-gate" is failing.`；修复后同为 **200 / merged:true**。
- 最终配置再次验证（PR #5）：红提交 `97f6899` 的 push/PR run 都 failure，merge → **405**；移除错误探针 `fc075a2` 后 run 都 success，merge → **200**。四条回执及合并 SHA 原始保存在 [`evidence/merge-attempts.json`](evidence/merge-attempts.json) 与 [`evidence/pulls.json`](evidence/pulls.json)。PR 列表为 #1 真实缺陷、#2 并行无缓存、#3 并行缓存、#4 串行缓存、#5 最终门禁演练；全部有对应运行链接。

#### ③ 真实失败构建：哪条断言、为什么错、如何转绿

**失败 run**：[`50457385806`](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457385806)，push `fix/lab5-rounding` @ `c956736`，job `ci-gate`/`155688904638` 均 failure。原始日志 [`evidence/raw/run-50457385806-job-155688904638-ci-gate.log`](evidence/raw/run-50457385806-job-155688904638-ci-gate.log) 第230、247–260行（仅去时间戳，保留断言原值）：

```text
lab5 API ready (pid=2336); running contract tests
…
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

- **因哪条断言**：`lab5/tests/test_api.py::test_create_order_amount_round_half_up` 第188行 `assert o["amount"] == pytest.approx(expected)`。前面 `_expected_amount` 按规格算 商品4 `0.125×1` → **0.13**，HTTP 实际 JSON `amount=0.12`。
- **规格依据**：[`lab5/openapi.json:120`](lab5/openapi.json#L120) 的 200 描述和 [`:271`](lab5/openapi.json#L271) 的 `Order.amount.description` 都明示十进制四舍五入保留2位 `ROUND_HALF_UP`；[`lab5/facts.md:25`](lab5/facts.md#L25) F-19 记录了来源。期望来自规格，不是从实现倒推，更不是 AI 常见习惯的 Python `round`。
- **根因**：修复前 `lab5/app/api.py` 的 `round(p["price"] * qty, 2)` 用二进制 float + 半偶舍入，`0.125 → 0.12`。断言正确，实现错误。
- **修复**：`7fd1c0e` 只改 lab9 CI 副本的 `lab5/app/api.py`：`(Decimal(str(p["price"])) * qty).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)` 后转 float。**没有改这条或任何 lab5 断言来变绿，没有动 lab1/3/4 app；原全量实验归档里的 lab5 仍原样保留红证据。** 这是实验 9 的独立集成副本修真实缺陷，不冒充重做 lab5（对比 lab7 已在允许分支修过同类舍入；本仓库没有 cherry-pick lab7，而是针对 lab5 API 写出可复现修复）。
- **修复后同套测试转绿**：push run [`50457554691`](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457554691) 与 PR run [`50457559502`](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457559502) 都 success，原始日志清楚输出 `19 passed in 0.02s`、`14 passed in 0.01s`、`11 passed, 1 deselected in 0.11s`、`lab5 API ready (pid=2153); running contract tests`、`21 passed in 0.12s`。随后 PR #1 合并为 `a4724ec`，主干绿灯 run `50457636777`。前后差别是同一 65 条有效用例的 1F→0F，未少跑、未放宽断言。

#### ④ 缓存/并行耗时实测：前后数字、取舍、缓存键

完整计时口径/每次 run 表/原始回执在 [`runs.md`](runs.md) §3，机器可读原始时间戳在 [`evidence/runs.json`](evidence/runs.json)。`墙钟=updated_at−created_at` 含 GitHub 排队/调度，秒级，托管共享 runner 有波动；不拿 best case 当稳定均值。

| 配置（测试集合均为65条） | 真实 run | 实际墙钟 | 安装/缓存关键数字 |
|---|---|---|---:|
| A 串行单 job，无缓存 | 50457636777 push | **18s** | pip 安装 step 4s |
| B1 两 job 并行，无缓存 | 50457719679 push / 50457728256 PR | **35s / 32s** | 两个 job 各装：unit 5s + API 7s；另一对 5s+6s，墙钟反增 +17s/+14s |
| B2 两 job 并行 + 各自 pip cache，primary 冷/未命中 | 50457836855 push / 50457845091 PR | 18s / 18s | unit 安装 2s/4s、API 3s/5s；两个都 miss 后保存 |
| B2 同上，warm primary hit | 50457904997 push / 50457909278 PR | **20s / 16s** | restore 1–2s，unit/API 安装各 2s/3s，`cache-hit=true` 四个 job 全部 |
| C **最终**：单 job + 组合 cache，primary 新 key 首跑 | 50458007200 push / 50458010573 PR | 18s / 20s | primary `cache-hit=false`；前缀恢复旧缓存再保存新 key，pip 4s |
| C 最终，warm primary hit | 50458067457 push / 50458073041 PR | **17s / 19s** | restore 1s；pip 3s/4s；post 1s/0s |
| C 最终，后续 warm 样本 | 50458270211 push / 50458273806 PR / 50458336839 main push | **21s / 20s / 16s** | primary `cache-hit=true`；pip 3s / 5s / 4s |

**我得到的耗时结论（不夸大）**：

1. 串行 18s；并行无缓存反而 **18s → 32–35s**（约 +78%～+94%），因为测试本体只约 0.6s，拆两个 job 重复 checkout/setup/install，固定环境开销占主导。一次并行主干样本还出现 39s 的调度抖动，说明更不能拿单次最好值吹嘘。
2. 在并行支线上加缓存前后：**push 35s→热缓存20s（−15s，−42.9%）；PR 32s→16s（−16s，−50.0%）**，安装 step 从5–7s降到2–3s，四个 job `cache-hit=true` 并明确 `Cache restored from key`。这是真实的同配置前后墙钟，但同配置冷 cache 也是18s，说明 GitHub 分配先后波动贡献很大，不能全部归因缓存。
3. 最终选 C（串行+缓存）：warm primary-hit 的5个样本 **17、19、21、20、16s**，中位 **19s**、范围 **16–21s**；相对无缓存基线18s，最好−2s（**−11.1%**）、中位+1s（+5.6%）。安装 step 4s→中位约4s，没有稳定可观提速。原因是依赖很少（pytest/Flask/requests 等小 wheel），安装本身只4s左右，缓存恢复也要约1s。**真实收益上限小是套件规模决定；我不编造示例式大提速。** 仍保留 C 而非B：单 job 无重复环境 compute，热缓存至少不劣化，依赖增长时可受益，配置也简单。最终 run `50458336839` 相对基线18→16s，是一个真实−2s样本而非承诺均值。
4. **缓存键**（最终 YAML 实际）：`key: ${{ runner.os }}-${{ runner.arch }}-pip-py3.12-${{ hashFiles('requirements-unit.txt', 'requirements-api.txt') }}`，`restore-keys: ${{ runner.os }}-${{ runner.arch }}-pip-py3.12-`；缓存 `path: ~/.cache/pip`，用 `actions/cache@v6`。实际 Linux/X64 解析为 `Linux-X64-pip-py3.12-1245a23b8c55cb5275d5bfc408ed555a5850240f65d50ce0022c0407c321ebd9`（日志 primary key）。OS+arch+Python 次版本决定 wheel 兼容域；两个精确 pin 的 requirements 文件哈希决定依赖内容，任一 pin 变则 primary 换 key，避免用错旧 wheel；只改测试/文档仍复用。`restore-keys` 仅同前缀兜底，miss 时先恢复旧下载缓存再由 pip 校验安装并保存新 primary。只缓存下载物，不缓存 pytest 结果/整份 site-packages，不因缓存命中跳过任何测试；key 不含 secret。B2 并行时 unit 与 API 用不同命名空间（实际键 `Linux-X64-pip-py3.12-unit-a5eb3e1d…077b` 与 `Linux-X64-pip-py3.12-api-ad0ae68a…dcc90`，见原日志），最终合到一个环境安装才用组合哈希。日志中冷 `pip cache-hit=false/空`、热 `true` 都保留。

#### ⑤ 不放进主干流水线的测试、原因与运行时机（详见 [`pyramid.md`](pyramid.md) §4）

| 对象 | 不放主干的真实原因 | 安排 |
|---|---|---|
| lab6 `run_benchmarks.py` 的 R1–R4（原始归档每轮60s、四轮共数分钟；TPS/延迟测本机） | 性能基准不是稳定 pass/fail 规格，耗时长且共享托管 runner 会污染结果；只测本机不能上报公网压测 | 不进门禁；独占本机/专用性能 runner 上每周或发布前手动跑，固定环境比较趋势，原始CSV保留，不拿单轮波动卡普通PR |
| lab8 `tests/test_ui.py` 6条 Playwright（登录成功/短用户名/短密码、设备列表、刷新、`?slow=1` 慢刷新）及 `flaky_demo.py` 对照 | 需真实浏览器和站点 `127.0.0.1:8010`，环境重；异步等待/状态共享曾不稳定，归档治理后6 passed in7.14s虽是真实记录但不是本CI实跑 | 不进本仓库push/PR主门禁；建议夜间 `schedule` + `workflow_dispatch` 的独立UI workflow / 发布前专用浏览器runner，只跑治理后的稳定版；`flaky_demo.py` 故意坏对照永不进门禁。将来只把最小稳定关键旅程前移到预合并 |
| lab7 `tests/test_bank.py` 仍开放缺陷的3条：`test_minimum_balance`（X-01未开单）、`test_transfer_to_frozen_account`（BUG-02）、`test_freeze_writes_audit_txn`（BUG-03） | 归档修复BUG-01后是真实 `2 passed,3 failed`；明知失败放主干会永久红，改warning或吞错又是假绿。不是慢/不稳定，而是尚未满足即可合并标准 | 不进通过集；留缺陷分支/缺陷单复现，修复后在PR重跑；缺陷关闭并定向回归绿后才纳入对应门禁。本仓库 lab5 的 BUG-01 已修并由21条证明，所以它不在排除名单 |
| lab4 `test_overmocked_example_documented` | 唯一被测对象是 Mock 自己，永远绿却无业务证据；是教学反例，不是耗时/flaky | 永远不计有效；脚本 `-k not ...` deselect，日志11 passed,1 deselected，原文件保留在教学归档 |
| lab2 纯设计文档、无pytest代码 | 等价类/边界值/判定表是人工评审产物，无运行时入口 | 不计自动化分母，不建假job |
| lab6/7/8之外的非lab1–lab5内容 | 本截图只要求lab1–lab5主套件 | 留全量归档，不复制进本repo，不计44:21:0也不冒充已运行 |

### 3.4 图表/截图

没有用伪造截图代替证据：`runs.md` 给出每次真实 Actions URL、原始日志路径与摘录；`evidence/raw/`是API下载的完整 job 日志，`evidence/runs.csv`可逐run对墙钟。GitHub网页可点链接查看同一结果（截图非必需，能看原始输出比美工截图更可核）。

## 4. 结论与判断

**这次最真实收获是：CI 的价值不在多一个绿勾，而在于能让人相信红勾为什么红、绿勾为什么绿。** lab5 那次 0.12 vs 0.13 是正确断言抓住真实半偶舍入缺陷，修复只在独立CI副本实现、没有倒改期望；随后最终YAML上故意写错的101.71也被真实拦住。GitHub保护规则对管理员同样生效，405“ci-gate is failing”比口头说“失败会阻止合并”有分量。另一方面，本仓库44:21:0的单测偏多但UI为0是课程切片，不是完整质量；65条测试全部本体不到一秒，并行因重复环境开销反而32–35s，缓存热样本与18s基线相差−2s到+3s且中位略慢，说明**性能优化必须量自己的流水线，不能照搬大项目的收益数字，也不能为显得快而少跑测试**。

## 5. 问题、卡点与归因

| 真实遇到的现象 | 一开始的判断/尝试 | 真正原因 | 怎么确认/解决 |
|---|---|---|---|
| `lab9` 目录 README 要审12条AI接口用例，截图要CI，且目录没有lab1–5代码 | 以为包缺文件或要按旧README交审计表 | 平台2026-12-14改题，手册V4.3 §0注明平台优先；旧lab9文件是旧口径残留 | 对照截图、手册§0差异表；改用同机真实全量归档的lab1–5，不伪造源码/旧审计答案 |
| 首 push 红，怀疑是否Flask未启动/缺依赖 | 先看是否环境 | pip成功、`lab5 API ready`后 pytest 0.12 vs0.13；是实现`round`半偶 vs规格HALF_UP | 读原始job日志断言与行号、OpenAPI120/271、facts F-19；本地复现后Decimal修，push/PR双绿 |
| 首个失败日志最后没有“1 failed,20 passed”汇总 | pytest配置没生效？ | `pytest.ini addopts=-q`与本命令`-q`叠加成`-qq`，只是少打印汇总 | 脚本改 `-o addopts= -q`；修复后、最终日志都出现明确`21 passed`/`19 passed`，断言不变 |
| 并行无缓存想让流水线更快，实际墙钟变慢且有一次39s | 可能缓存坏了/测试跑更多 | 两job分别执行同样测试子集，重复checkout/setup/install；共享runner启动时序抖动；测试本体<1s不主导 | 对照runs.json每job起止；最终回退串行、保留cache，把A/B1/B2/C全表保留不藏失败实验 |
| 优化期直接 `git push origin main` 被 `protected branch hook declined` | 是否Github故障 | `enforce_admins`+必需检查/分支保护真的拦截直接更新 | 改走临时分支+PR，最终保护仍开启并用API实际验证405→200；没有绕过规则强推 |
| 缓存后没有稳定大提速 | 是否actions/cache没命中 | 原日志明确`pip cache-hit=true`与primary key恢复；命中但依赖小、固定runner成本占主导，恢复开销抵消部分pip收益 | 保留所有warm样本16–21s、中位19s与基线18s，不选择性只报16s；结论是小套件收益有限但选串行缓存无重复开销 |

## 6. AI 使用记录（如实披露）

**说明**：本轮人类只给了下面一条指令（含截图），没有逐轮追加提示。为符合模板“至少3轮”的留痕精神，下表按代理真实工作迭代记；所有“改了什么”是AI代理执行的实际工程改动，不冒充本人手改，更不编造用户多轮提示词。关键输出为实际工具/提交中的事实摘要，不冒充逐字日志；原始运行证据见`evidence/`。

| 轮次 | 我的提示词（原样） | AI 原始输出/实际动作关键部分 | 我改了什么、为什么 | 我怎么核对的 |
|---:|---|---|---|---|
| 1 读题与发现冲突 | “看一下文件夹里的文件和截图的要求，完成一下” | 识别旧lab9 audit任务与平台CI要求冲突；手册§0注明平台优先；计划真实GitHub Actions而非只写YAML | 以截图为准；从同机全量归档取lab1–5，建独立public仓库并写v1串行无缓存：启动真实Flask、不吞退出码 | 读 `领取与提交说明`、手册§0/差异表、旧README/check_audit；实际推首分支得run 50457385806 failure，非编造 |
| 2 真实红→绿 | （同上，代理自主继续） | CI日志：`lab5 API ready`后 `assert 0.12 == 0.13 ± 1.3e-07` at test_api.py:188；规格OpenAPI明示HALF_UP；根因`round`半偶 | 只在CI副本 `lab5/app/api.py`用Decimal quantize HALF_UP；改pytest命令仅显示计数；不改断言、不动原归档lab5；设main保护并实际尝试红灯合并 | API 405回执；本地21 passed；云端修复push/PR run 50457554691/50457559502 success；merge 200。原归档仍红 |
| 3 性能与最终选择 | （同上，代理自主继续） | 最初试拆job并行：无缓存墙钟35/32s反而比基线18s慢；加cache热16–20s；最终串行cache热17/19/21/20/16s，中位19，无稳定大提速 | 不采用“更多job一定快”；用A/B1/B2/C对照，最终改单job组合pip cache；不减少测试、不伪造提速；写清key/冷热/噪声 | 每config实际Actions运行与`evidence/runs.json`时间戳；核对缓存`cache-hit=true/false`与primary key；最终main run50458336839 16s成功、日志19/14/11+1/21 |
| 4 最终门禁反证/文档 | （同上，代理自主继续） | 真实bug已转绿后仍要证明最终YAML能阻断；PR#5临时错断言101.71得`1 failed,19 passed`、GitHub405；删除后双绿200 | 错误探针明确标TEMPORARY并删除，不进最终树；归档原始日志/回执；用实测数字写pyramid/runs/report，不写手册示例数 | run50458186047/50458193245 failure→50458270211/50458273806 success；merge状态405→200；最终树git无探针，pytest65有效用例 |

**AI错误/局限的如实记录**：代理曾先试并行但实测更慢，已回退而非隐藏；曾在合并提交标题把“red-to-green”拼成“gray-to-green”，只是公开历史文案笔误，不影响回执/测试，未为此重写受保护历史；一次本地 `git add` 路径写错，分支先被推到与 main 相同的旧提交，该次无意义绿灯不作为探针证据；随后从正确目录提交真实错误断言才产生红灯，两次运行都保留在 `evidence/runs.json`。报告未编造任何人工录屏、口试或手写题。提交前请本人理解并核对报告，必要时用本人账号/平台要求提交。

## 7. 自评（逐条对照截图评分要点）

| 评分要点 | 做到了吗 | 直接证据 |
|---|---|---|
| ① 金字塔分层说清+本仓库实际单测:接口:UI比例，不合理解释 | **是** | [`pyramid.md`](pyramid.md)；本报告§3.3①；最终日志19/14/11+1 deselected/21 → 44:21:0=67.7%:32.3%:0%；说明课程切片、UI真缺口、lab8范围外 |
| ② push与pull_request触发，失败阻断合并不只告警 | **是** | 最终[`.github/workflows/test.yml`](.github/workflows/test.yml)；每种关键push/PR都有真实run；保护规则`enforce_admins=true`；PR#1/#5红灯merge API 405、修复后200，见[`evidence/merge-attempts.json`](evidence/merge-attempts.json) |
| ③ 一次真实失败构建日志摘录、指出哪条断言、修后转绿 | **是** | run50457385806原始日志230/247–260：`test_create_order_amount_round_half_up`第188行`0.12==0.13`；OpenAPI120/271 HALF_UP；commit7fd1c0e Decimal修实现；run50457554691/50457559502全绿；另有最终门禁101.71演练§3.3③/④ |
| ④ 缓存或并行耗时变化有前后数字，说明缓存键 | **是** | 完整A/B1/B2/C实测：串行无缓存18s；并行无缓存35/32s；并行缓存热20/16s；最终串行缓存热16–21s中位19s、最好16s；key公式/实际SHA/冷热日志/取舍见§3.3④与[`runs.md`](runs.md) |
| ⑤ 列不放进主干测试（慢/不稳定/真机）及何时跑 | **是** | [`pyramid.md`](pyramid.md)§4；本报告§3.3⑤：lab6性能专用机每周/发布前；lab8 Playwright夜间/预发专用浏览器、flaky对照永不；lab7开放缺陷修复后；lab4反例永久不计；lab2人工设计 |

**自评：95/100。** 五项均给出可点开、可复算的真实运行证据，且未夸大小套件收益；保留5分是因为本仓库只接lab1–5、UI层为0的缺口无法靠本次CI补掉，缓存样本少且最终稳定提速很小，报告不能声称已达到成熟工业流水线。

## 8. 附录与复核入口

- **附录A（交付源文件）**：最终workflow [`.github/workflows/test.yml`](.github/workflows/test.yml)；测试分层 [`pyramid.md`](pyramid.md)；run链接与日志摘录 [`runs.md`](runs.md)；本报告 [`report.md`](report.md)；仓库说明 [`README.md`](README.md)。
- **附录B（机器可读证据）**：[`evidence/runs.json`](evidence/runs.json)（所有采集run及每job/step时间、URL、日志相对路径）；[`evidence/runs.csv`](evidence/runs.csv)（墙钟/结论一览）；[`evidence/protection.json`](evidence/protection.json)；[`evidence/pulls.json`](evidence/pulls.json)；[`evidence/merge-attempts.json`](evidence/merge-attempts.json)；其他实验的大体量原始CSV/无关文件没有搬运，本仓库只含lab1–5的app/tests/spec/依赖声明/scripts/证据，体积很小。
- **附录C（原始run.log）**：[`evidence/raw/`](evidence/raw/)有32份由Actions API直接下载的逐job日志，保留运行器时间戳/终端控制符，不手改数字。主要故障/转绿/性能证据的原文位置已在`runs.md`标行；本地提交包的`run_logs.zip`是这些原始文件和元数据的无损打包，不是手抄。
- **复现**：`git clone https://github.com/xp-w/se-lab9-ci-pipeline.git` 后在Ubuntu+Python3.12执行`bash scripts/run_unit_tests.sh`与`bash scripts/run_lab5_api_tests.sh`（后者只连127.0.0.1，退出自动杀Flask）。历史配置保存在[`evidence/configurations/`](evidence/configurations/)：v1串行无缓存、v2并行无缓存、v3并行独立缓存、v4最终串行组合缓存；不要用旧配置当最终交付。GitHub Actions链接、保护规则与合并回执是外部状态，公开仓库保留供核对。
