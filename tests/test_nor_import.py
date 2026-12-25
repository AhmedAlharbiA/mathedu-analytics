import pytest
from nor_import import parse_nor_paste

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
