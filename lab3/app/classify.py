"""实验 3 被测代码：成绩分类（含 3 个判定 + 1 个循环）"""


def classify_score(score, is_retake=False, has_appeal=False):
    """返回等级 A/B/C/D/F。

    规则：
      score >= 90 -> A
      75 <= score < 90 -> B
      60 <= score < 75 -> C
      0 <= score < 60 -> D
      重修且分数 >= 60 -> 最高只能 B（封顶）
      申诉通过 -> 在原等级基础上上调一级（F->D->C->B->A）
      score < 0 或 > 100 -> ValueError
    """
    if score < 0 or score > 100:
        raise ValueError("score out of range")

    level = "F"
    thresholds = [(90, "A"), (75, "B"), (60, "C"), (0, "D")]
    for bound, name in thresholds:
        if score >= bound:
            level = name
            break

    if is_retake and level == "A":
        level = "B"

    if has_appeal:
        order = ["F", "D", "C", "B", "A"]
        idx = order.index(level)
        if idx < len(order) - 1:
            level = order[idx + 1]

    return level
