"""实验 3 实测用例：在任务包骨架上增补，覆盖各阈值、短路口、封顶、申诉上下界。"""
import pytest

from app.classify import classify_score


@pytest.mark.parametrize("score,expected", [(90, "A"), (89, "B"), (75, "B"), (74, "C"), (60, "C"), (59, "D")])
def test_boundaries(score, expected):
    assert classify_score(score) == expected


def test_retake_cap():
    assert classify_score(95, is_retake=True) == "B"


def test_retake_non_a_is_unchanged():
    # is_retake 为真但等级不是 A 时，第二个条件 level == "A" 为假
    assert classify_score(80, is_retake=True) == "B"
    assert classify_score(60, is_retake=True) == "C"


def test_appeal_upgrade():
    assert classify_score(50, has_appeal=True) == "C"


def test_appeal_on_a_stays_a():
    # idx=4 时 idx < len(order)-1 为假，不再上调
    assert classify_score(95, has_appeal=True) == "A"


def test_retake_then_appeal():
    # 正常流程到 A → 重修封顶为 B → 在封顶后的等级上申诉上调一级 A
    # 规格写“在原等级基础”且代码顺序是先封顶后申诉，因此最终 A；C 是忽略封顶后的错误猜测
    assert classify_score(95, is_retake=True, has_appeal=True) == "A"


def test_invalid():
    with pytest.raises(ValueError):
        classify_score(101)


def test_negative_score_short_circuit():
    # score < 0 先为真，短路后不计算 score > 100
    with pytest.raises(ValueError):
        classify_score(-1)


def test_lowest_valid_score_zero_is_d():
    # 纸面边界：有效下界 score=0 应为 D；补此断言可杀 D 阈值 0→1 的变异
    assert classify_score(0) == "D"
