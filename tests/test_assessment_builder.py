import pandas as pd
import pytest

from assessment_builder import (
    validate_question_blueprint,
    blueprint_summary,
    build_response_template,
)


def sample_blueprint():
    return pd.DataFrame({
        "السؤال": ["س1", "س2", "س3"],
        "الدرجة العظمى": [2, 1, 2],
        "المهارات": ["الجمع", "الطرح؛ الجمع", "القيمة المنزلية"],
    })


def test_validate_question_blueprint_normalizes_and_keeps_multiple_skills():
    result = validate_question_blueprint(sample_blueprint())
    assert list(result.columns) == ["question", "max_score", "skills"]
    assert result.loc[1, "skills"] == "الطرح؛ الجمع"


def test_blueprint_summary_counts_unique_skills_and_total_score():
    result = blueprint_summary(sample_blueprint())
    assert result["question_count"] == 3
    assert result["total_score"] == 5
    assert result["skill_count"] == 3


def test_blueprint_rejects_missing_skill():
    frame = sample_blueprint()
    frame.loc[0, "المهارات"] = ""
    with pytest.raises(ValueError, match="اربط كل سؤال"):
        validate_question_blueprint(frame)


def test_blueprint_rejects_duplicate_questions():
    frame = sample_blueprint()
    frame.loc[1, "السؤال"] = "س1"
    with pytest.raises(ValueError, match="مكرر"):
        validate_question_blueprint(frame)


def test_blueprint_rejects_non_positive_max_score():
    frame = sample_blueprint()
    frame.loc[0, "الدرجة العظمى"] = 0
    with pytest.raises(ValueError, match="أكبر من صفر"):
        validate_question_blueprint(frame)


def test_response_template_has_no_student_names_or_answers():
    result = build_response_template(sample_blueprint())
    assert list(result.columns) == ["رمز الطالب", "السؤال", "الدرجة العظمى", "درجة الطالب", "المهارات"]
    assert result["رمز الطالب"].eq("").all()
    assert result["درجة الطالب"].eq("").all()
