import pandas as pd

REQUIRED_COLUMNS = ["student", "skill", "score"]
COLUMN_ALIASES = {
    "الطالب": "student", "اسم الطالب": "student", "رمز الطالب": "student",
    "المهارة": "skill", "المهارة التعليمية": "skill",
    "الدرجة": "score", "الدرجة من 100": "score",
}


def validate_data(df):
    """Validate and normalize Arabic or English student assessment records."""
    result = df.copy()
    result.columns = [
        COLUMN_ALIASES.get(str(column).strip(), str(column).strip().lower())
        for column in result.columns
    ]
    missing = [col for col in REQUIRED_COLUMNS if col not in result.columns]
    if missing:
        raise ValueError(
            "الأعمدة المطلوبة غير موجودة. استخدم: الطالب، المهارة، الدرجة. "
            "ويمكن استخدام student وskill وscore."
        )
    if result.empty:
        raise ValueError("الملف لا يحتوي على بيانات.")
    result = result[REQUIRED_COLUMNS].copy()
    result["student"] = result["student"].astype("string").str.strip()
    result["skill"] = result["skill"].astype("string").str.strip()
    result["score"] = pd.to_numeric(result["score"], errors="coerce")
    result = result.dropna(subset=["student", "skill", "score"])
    result = result[result["student"].ne("") & result["skill"].ne("")]
    if result.empty:
        raise ValueError("لا توجد سجلات صالحة بعد استبعاد القيم الفارغة.")
    if not result["score"].between(0, 100).all():
        raise ValueError("يجب أن تكون الدرجات بين 0 و100.")
    return result.reset_index(drop=True)


def calculate_summary(df, proficiency_threshold=60):
    df = validate_data(df)
    return {
        "total_students": int(df["student"].nunique()),
        "total_skills": int(df["skill"].nunique()),
        "total_records": int(len(df)),
        "average_score": round(float(df["score"].mean()), 2),
        "proficiency_rate": round(float((df["score"] >= proficiency_threshold).mean() * 100), 2),
    }


def skill_analysis(df, proficiency_threshold=60):
    df = validate_data(df)
    result = (
        df.groupby("skill")
        .agg(
            average_score=("score", "mean"),
            proficiency_rate=("score", lambda values: (values >= proficiency_threshold).mean() * 100),
            students_count=("student", "nunique"),
        )
        .round(2)
        .reset_index()
    )
    result["status"] = result["average_score"].apply(
        lambda score: "متقنة" if score >= proficiency_threshold else "تحتاج إلى تحسين"
    )
    return result.sort_values("average_score", ascending=True).reset_index(drop=True)


def student_analysis(df, proficiency_threshold=60):
    df = validate_data(df)
    result = (
        df.groupby("student")
        .agg(
            average_score=("score", "mean"),
            skills_count=("skill", "nunique"),
            proficiency_rate=("score", lambda values: (values >= proficiency_threshold).mean() * 100),
        )
        .round(2)
        .reset_index()
    )
    return result.sort_values("average_score").reset_index(drop=True)


def compare_assessments(before, after):
    """Compare two validated assessments by student and skill."""
    before = validate_data(before)
    after = validate_data(after)
    keys = ["student", "skill"]
    first = before.groupby(keys, as_index=False)["score"].mean().rename(
        columns={"score": "before_score"}
    )
    second = after.groupby(keys, as_index=False)["score"].mean().rename(
        columns={"score": "after_score"}
    )
    result = first.merge(second, on=keys, how="inner")
    if result.empty:
        raise ValueError("لا توجد أسماء طلاب ومهارات مشتركة للمقارنة بين الاختبارين.")
    result["improvement"] = (result["after_score"] - result["before_score"]).round(2)
    result["status"] = result["improvement"].apply(
        lambda value: "تحسن" if value > 0 else "ثبات" if value == 0 else "تراجع"
    )
    return result.sort_values(["student", "skill"]).reset_index(drop=True)
