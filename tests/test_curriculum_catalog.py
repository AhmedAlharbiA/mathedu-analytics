from curriculum_catalog import (
    CURRICULUM_VERSION,
    get_grades,
    get_grade_names,
    get_terms,
    get_units,
    build_curriculum_plan,
)


def test_grade_three_first_term_catalog_is_available():
    stage = "المرحلة الابتدائية"
    grade = "الصف الثالث الابتدائي"
    term = "الفصل الدراسي الأول"
    assert stage in get_grades()
    assert grade in get_grade_names(stage)
    assert term in get_terms(stage, grade)
    assert get_units(stage, grade, term)


def test_three_digit_addition_has_actionable_plan():
    units = get_units("المرحلة الابتدائية", "الصف الثالث الابتدائي", "الفصل الدراسي الأول")
    topic = next(
        topic
        for unit in units
        for topic in unit["topics"]
        if topic["name"] == "جمع الأعداد المكونة من ثلاثة أرقام"
    )
    plan = build_curriculum_plan(topic, teacher_threshold=85, duration_days=7)
    assert "إعادة التجميع" in plan["الهدف التعليمي"]
    assert plan["المتطلبات السابقة"]
    assert plan["مؤشرات التعثر المحتملة"]
    assert len(plan["خطوات التنفيذ"]) == 5
    assert "85%" in plan["معيار الإتقان"]


def test_catalog_declares_partial_verified_scope():
    assert "تجريبي" in CURRICULUM_VERSION
