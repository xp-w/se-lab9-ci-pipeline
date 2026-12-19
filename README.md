# 软件测试实验九 · 把 lab1–lab5 测试接进 CI

[![lab9-ci](https://github.com/xp-w/se-lab9-ci-pipeline/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/xp-w/se-lab9-ci-pipeline/actions/workflows/test.yml)

这是实验九的独立 CI 证据仓库：把已完成实验的 lab1–lab5 真实测试放进 GitHub Actions，`push` 与 `pull_request` 都触发，`ci-gate` 失败时由受保护的 `main` 真正拒绝合并。

## 先读这四份

| 文件 | 内容 |
|---|---|
| [`report.md`](report.md) | 实验报告：逐条对应截图①–⑤，含真实失败→修复→转绿的日志、合并回执、耗时前后数字、AI使用与自评 |
| [`pyramid.md`](pyramid.md) | 本仓库实测 **单测 : 接口 : UI = 44 : 21 : 0（67.7% : 32.3% : 0%）**；为什么这样、为何 UI=0 是缺口、哪些测试不放主干及何时跑 |
| [`runs.md`](runs.md) | 可点击的 Actions 运行链接、原始失败/绿灯日志摘录、缓存键、冷热缓存/并行实测全过程 |
| [`.github/workflows/test.yml`](.github/workflows/test.yml) | 最终流水线：单 job `ci-gate`，Python 3.12，真实 Flask 服务，pip cache；无 `continue-on-error`/吞错 |

## 运行结果速览

- 真实缺陷首跑 **红**：[run 50457385806](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457385806) — `lab5/tests/test_api.py:188`，`assert 0.12 == 0.13 ± 1.3e-07`，正确断言抓到 `round` 半偶舍入违背 `ROUND_HALF_UP` 规格。
- 修复实现后 **绿**：[run 50457554691](https://github.com/xp-w/se-lab9-ci-pipeline/actions/runs/50457554691) — lab1 `19 passed`，lab3 `14 passed`，lab4 `11 passed, 1 deselected`，lab5 `21 passed`。合计 **65 passed** 有效用例，另 1 条永远绿但没测 SUT 的 Mock 反例被主动 deselect。
- **阻断不是口头告警**：[PR #1](https://github.com/xp-w/se-lab9-ci-pipeline/pull/1) 红灯时 GitHub merge API 返回 `405 Required status check "ci-gate" is failing.`，转绿后返回 `200 / merged:true`；最终 YAML 上又做了一次 [PR #5](https://github.com/xp-w/se-lab9-ci-pipeline/pull/5) 受控错误断言红灯→移除→绿，两次回执都在 [`evidence/merge-attempts.json`](evidence/merge-attempts.json)。
- **耗时实测不吹嘘**：串行无缓存基线 **18s**；拆两个 job 无缓存 **35s/32s（更慢）**；并行加热缓存16–20s；最终选单 job+pip cache，warm primary-hit 样本 **17/19/21/20/16s（中位19s，范围16–21s）**。这套65条测试本体不到1秒，平台固定开销主导，缓存没有示例式大提速；完整对照见 [`runs.md`](runs.md) §3。

## 目录

```text
.github/workflows/test.yml  最终门禁
lab1/  lab3/  lab4/  lab5/  从未改动的归档复制被测代码+tests+规格（lab5 CI副本仅修了真实舍入缺陷，见报告）
scripts/run_unit_tests.sh    44条纯单测
scripts/run_lab5_api_tests.sh  启动真实Flask→等就绪→跑21条→清理
requirements-unit.txt / requirements-api.txt  精确 pin 的直接依赖
pyramid.md  runs.md  report.md  README.md
evidence/
  runs.json  runs.csv        所有关键Actions运行的元数据/每job每step时间
  pulls.json protection.json merge-attempts.json  PR/保护规则/真实merge回执
  configurations/test-v1..v4*  串行无缓存→并行无缓存→并行缓存→最终串行缓存
  raw/run-*.log             Actions API下载的32份job原始日志（勿手改）
```

## 本地复跑

Ubuntu/Linux（Windows 用 Git Bash 亦可，本机实测见报告）：

```bash
git clone https://github.com/xp-w/se-lab9-ci-pipeline.git
cd se-lab9-ci-pipeline
python -m pip install -r requirements-unit.txt -r requirements-api.txt
bash scripts/run_unit_tests.sh       # 19+14+11 = 44 passed, 1 deselected
bash scripts/run_lab5_api_tests.sh   # 仅本机127.0.0.1:5050，21 passed，退出自动清理服务
```

仓库是公开、只读式实验证据归档；完整报告的平台提交副本与原始日志包在本地 `lab9_提交包/`，公开仓库版不展示完整学号。
