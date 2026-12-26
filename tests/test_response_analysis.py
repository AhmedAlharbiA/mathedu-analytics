import pandas as pd
import pytest

from assessment_builder import validate_question_blueprint
from response_analysis import build_student_response_template, validate_student_responses, analyze_question_responses


@pytest.fixture
def blueprint():
    return validate_question_blueprint(pd.DataFrame({
        "السؤال": ["س1", "س2", "س3"],
        "الدرجة العظمى": [2, 1, 2],
        "المهارات": ["الجمع", "الطرح؛ الجمع", "القيمة المنزلية"],
    }))


def test_template_has_student_code_and_question_columns(blueprint):
    template = build_student_response_template(blueprint)
    assert list(template.columns) == ["رمز الطالب", "س1", "س2", "س3"]
    assert template.empty


def test_validate_responses_returns_long_records(blueprint):
    frame = pd.DataFrame({"رمز الطالب": ["ط001", "ط002"], "س1": [2, 1], "س2": [1, 0], "س3": [2, 1]})
    result = validate_student_responses(frame, blueprint)
    assert len(result) == 6
    assert set(result["student"]) == {"ط001", "ط002"}


def test_rejects_blank_response_and_requires_zero_for_unanswered(blueprint):
    frame = pd.DataFrame({"رمز الطالب": ["ط001"], "س1": [2], "س2": [None], "س3": [2]})
    with pytest.raises(ValueError, match="أدخل 0"):
        validate_student_responses(frame, blueprint)


def test_rejects_scores_above_question_max(blueprint):
    frame = pd.DataFrame({"رمز الطالب": ["ط001"], "س1": [3], "س2": [1], "س3": [2]})
    with pytest.raises(ValueError, match="بين 0"):
        validate_student_responses(frame, blueprint)


def test_rejects_duplicate_student_codes(blueprint):
    frame = pd.DataFrame({"رمز الطالب": ["ط001", "ط001"], "س1": [1, 2], "س2": [1, 1], "س3": [2, 2]})
    with pytest.raises(ValueError, match="مكرر"):
        validate_student_responses(frame, blueprint)


def test_skill_analysis_and_student_report(blueprint):
    frame = pd.DataFrame({"رمز الطالب": ["ط001", "ط002"], "س1": [2, 1], "س2": [1, 0], "س3": [2, 1]})
    report = analyze_question_responses(frame, blueprint, 80)
    assert report["students_count"] == 2
    assert set(report["skills"]["skill"]) == {"الجمع", "الطرح", "القيمة المنزلية"}
    assert "average_score" in report["students"].columns



def test_build_intervention_reports_creates_skill_and_individual_plans(blueprint):
    from response_analysis import build_intervention_reports

    frame = pd.DataFrame({
        "رمز الطالب": ["ط001", "ط002"],
        "س1": [0, 2],
        "س2": [0, 1],
        "س3": [0, 2],
    })
    report = analyze_question_responses(frame, blueprint, 80)
    plans = build_intervention_reports(report, 80)

    assert not plans["skills"].empty
    assert not plans["individual"].empty
    assert "المهارة المستهدفة" in plans["skills"].columns
    assert "رمز الطالب" in plans["individual"].columns
    assert set(plans["individual"]["رمز الطالب"]) == {"ط001"}
