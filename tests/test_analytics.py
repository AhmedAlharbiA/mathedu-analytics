import pandas as pd
import pytest

from analytics import (
    validate_data,
    calculate_summary,
    skill_analysis,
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


def test_calculate_summary():
    result = calculate_summary(sample_data())

    assert result["total_students"] == 2
    assert result["total_skills"] == 2
    assert result["average_score"] == 72.5


def test_skill_analysis():
    result = skill_analysis(sample_data())

    assert len(result) == 2
    assert "average_score" in result.columns