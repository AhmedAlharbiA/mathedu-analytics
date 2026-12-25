import pytest
from nor_import import parse_nor_paste, parse_nor_paste_with_report


def test_parse_single_grade_column_from_clipboard():
    raw = "اسم الطالب\tالدرجة\nطالب ١\t18\nطالب ٢\t12"
    result = parse_nor_paste(raw, default_skill="اختبار الفصل", max_score=20)
    assert result["score"].tolist() == [90.0, 60.0]
    assert result["skill"].unique().tolist() == ["اختبار الفصل"]


def test_parse_wide_skill_columns():
    raw = "اسم الطالب\tالجمع\tالطرح\nطالب ١\t8\t6\nطالب ٢\t5\t9"
    result = parse_nor_paste(raw, max_score=10)
    assert len(result) == 4
    assert set(result["skill"]) == {"الجمع", "الطرح"}
    assert set(result["score"]) == {50.0, 60.0, 80.0, 90.0}


def test_parse_long_table_with_skill_and_score():
    raw = "الطالب\tالمهارة\tالدرجة\nطالب ١\tالجمع\t7\nطالب ١\tالطرح\t9"
    result = parse_nor_paste(raw, max_score=10)
    assert result[["student", "skill"]].values.tolist() == [["طالب ١", "الجمع"], ["طالب ١", "الطرح"]]
    assert result["score"].tolist() == [70.0, 90.0]


def test_reject_missing_student_column():
    with pytest.raises(ValueError, match="اسم الطالب"):
        parse_nor_paste("المهارة\tالدرجة\nالجمع\t8")


def test_reject_duplicate_student_skill():
    raw = "الطالب\tالمهارة\tالدرجة\nطالب ١\tالجمع\t7\nطالب ١\tالجمع\t8"
    with pytest.raises(ValueError, match="تكرار"):
        parse_nor_paste(raw, max_score=10)


def test_parse_arabic_indic_digits():
    raw = "اسم الطالب\tالدرجة\nطالب ١\t١٨\nطالب ٢\t١٢"
    result = parse_nor_paste(raw, max_score=20)
    assert result["score"].tolist() == [90.0, 60.0]


def test_import_report_flags_blank_and_non_numeric_scores():
    raw = "اسم الطالب\tالدرجة\nطالب ١\t18\nطالب ٢\t\nطالب ٣\tغير متاح"
    result, report = parse_nor_paste_with_report(raw, max_score=20)
    assert result["student"].tolist() == ["طالب ١"]
    assert report["source_rows"] == 3
    assert report["valid_records"] == 1
    assert report["blank_scores"] == 1
    assert report["invalid_scores"] == 1
    assert report["has_warnings"] is True


def test_wide_import_ignores_overall_total_when_skill_columns_exist():
    raw = "اسم الطالب\tالجمع\tالطرح\tالمجموع\nطالب ١\t8\t6\t14\nطالب ٢\t5\t9\t14"
    result = parse_nor_paste(raw, max_score=10)
    assert set(result["skill"]) == {"الجمع", "الطرح"}
    assert len(result) == 4


def test_csv_comma_delimiter_and_bom():
    raw = "\ufeffاسم الطالب,الدرجة\nطالب أ,15\nطالب ب,10"
    result = parse_nor_paste(raw, max_score=20)
    assert result["score"].tolist() == [75.0, 50.0]


def test_percent_values_are_not_scaled_twice():
    raw = "اسم الطالب\tالنسبة المئوية\nطالب أ\t85%\nطالب ب\t60٪"
    result = parse_nor_paste(raw, max_score=20)
    assert result["score"].tolist() == [85.0, 60.0]


def test_decimal_and_thousands_formats():
    raw = "اسم الطالب\tالدرجة\nطالب أ\t7,5\nطالب ب\t1,000"
    result = parse_nor_paste(raw, max_score=1000)
    assert result["score"].tolist() == [0.75, 100.0]


def test_reject_scores_above_maximum():
    with pytest.raises(ValueError, match="خارج النطاق"):
        parse_nor_paste("اسم الطالب\tالدرجة\nطالب أ\t25", max_score=20)


def test_blank_student_is_reported_and_skipped():
    raw = "اسم الطالب\tالدرجة\nطالب أ\t15\n\t10"
    result, report = parse_nor_paste_with_report(raw, max_score=20)
    assert len(result) == 1
    assert report["rows_without_student"] == 1
    assert report["has_warnings"] is True


def test_single_percentage_column_uses_default_skill():
    raw = "اسم الطالب\\tالنسبة المئوية\\nطالب أ\\t85%\\nطالب ب\\t60%"
    result = parse_nor_paste(raw, max_score=20, default_skill="اختبار الرياضيات")
    assert result["skill"].unique().tolist() == ["اختبار الرياضيات"]
    assert result["score"].tolist() == [85.0, 60.0]


def test_single_total_column_is_not_discarded():
    raw = "اسم الطالب\\tالمجموع\\nطالب أ\\t15\\nطالب ب\\t10"
    result = parse_nor_paste(raw, max_score=20)
    assert result["skill"].unique().tolist() == ["الاختبار العام"]
    assert result["score"].tolist() == [75.0, 50.0]
