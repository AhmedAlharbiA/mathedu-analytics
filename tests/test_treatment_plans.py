import pytest

from treatment_plans import build_intervention_plan, translate_skill_name


def test_translate_common_english_skills():
    assert translate_skill_name("Addition") == "الجمع"
    assert translate_skill_name("Basic multiplication") == "الضرب"
    assert translate_skill_name("Fractions") == "الكسور"


def test_unknown_skill_is_preserved():
    assert translate_skill_name("مهارة مخصصة") == "مهارة مخصصة"


@pytest.mark.parametrize(
    "score, expected_level",
    [
        (25, "تدخل تأسيسي مكثف"),
        (50, "تدخل علاجي موجه"),
        (85, "تعزيز وإثراء"),
    ],
)
def test_plan_has_actionable_fields(score, expected_level):
    plan = build_intervention_plan("addition", score, threshold=60, student="ط-01")
    assert plan["مستوى التدخل"] == expected_level
    assert plan["رمز الطالب"] == "ط-01"
    assert plan["الهدف العلاجي"]
    assert plan["النشاط المقترح"]
    assert plan["أداة قياس التقدم"]
    assert plan["معيار النجاح"]
