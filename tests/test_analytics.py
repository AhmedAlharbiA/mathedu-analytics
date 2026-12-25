import pandas as pd
import pytest

from math_analytics import (
    validate_data,
    calculate_summary,
    skill_analysis,
    student_analysis,
    compare_assessments,
)


def sample_data():
    return pd.DataFrame({
        "student": ["A", "A", "B", "B"],
        "skill": ["الجمع", "الطرح", "الجمع", "الطرح"],
        "score": [80, 50, 90, 70],
    })


def test_validate_data():
    result = validate_data(sample_data())
    assert len(result) == 4


def test_validate_data_accepts_arabic_headers():
    data = pd.DataFrame({
        "الطالب": ["أ", "ب"],
        "المهارة": ["الجمع", "الطرح"],
        "الدرجة": [80, 65],
    })
    result = validate_data(data)
    assert list(result.columns) == ["student", "skill", "score"]
    assert len(result) == 2


def test_validate_data_rejects_out_of_range_scores():
    data = sample_data()
    data.loc[0, "score"] = 120
    with pytest.raises(ValueError, match="بين 0 و100"):
        validate_data(data)


def test_calculate_summary():
    result = calculate_summary(sample_data())
    assert result["total_students"] == 2
    assert result["total_skills"] == 2
    assert result["average_score"] == 72.5
    assert result["total_records"] == 4


def test_skill_analysis():
    result = skill_analysis(sample_data())
    assert len(result) == 2
    assert "average_score" in result.columns
    assert "proficiency_rate" in result.columns


def test_student_analysis():
    result = student_analysis(sample_data())
    assert list(result["student"]) == ["A", "B"]
    assert result.iloc[0]["average_score"] == 65


def test_compare_assessments_calculates_improvement():
    before = pd.DataFrame({
        "الطالب": ["أ", "أ"],
        "المهارة": ["الجمع", "الطرح"],
        "الدرجة": [40, 70],
    })
    after = pd.DataFrame({
        "الطالب": ["أ", "أ"],
        "المهارة": ["الجمع", "الطرح"],
        "الدرجة": [65, 60],
    })
    result = compare_assessments(before, after)
    assert list(result["improvement"]) == [25, -10]
    assert list(result["status"]) == ["تحسن", "تراجع"]


def test_compare_assessments_requires_matching_students_and_skills():
    before = sample_data()
    after = pd.DataFrame({
        "student": ["X"], "skill": ["الكسور"], "score": [80]
    })
    with pytest.raises(ValueError, match="مشتركة"):
        compare_assessments(before, after)
