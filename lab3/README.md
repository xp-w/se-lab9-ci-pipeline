# 实验 3 任务包｜白盒覆盖与基路径

- `primer_control_flow.md`：控制流图速成（知识树把"控制流图"挂在第 7 章，本实验不假设课堂已讲）
- `app/classify.py`：被测代码，3 个判定 + 1 个循环
- `tests/test_classify.py`：实测用，可增补

## 顺序要求（重要）
1. **先纸面**：画图、算圈复杂度、设计三档覆盖用例、算手算覆盖率；
2. **后实测**：`python -m coverage run -m pytest -q && python -m coverage report -m`
3. 最后写 `reconcile.md`，把纸面与实测**逐项对上**，差异必须解释。

## 达标线
图正确、两种算法圈复杂度一致、三档覆盖齐全、基路径条数 = 圈复杂度、覆盖率对账无未解释差异。
