import pandas as pd


REQUIRED_COLUMNS = ["student", "skill", "score"]


def validate_data(df):
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]

    if missing:
        raise ValueError(
            f"الأعمدة المطلوبة غير موجودة: {', '.join(missing)}"
        )

    if df.empty:
        raise ValueError("الملف لا يحتوي على بيانات.")

    df = df.copy()
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    df = df.dropna(subset=["score"])

    if df.empty:
        raise ValueError("لا توجد درجات رقمية صالحة.")

    if not df["score"].between(0, 100).all():
        raise ValueError("يجب أن تكون الدرجات بين 0 و100.")

    return df


def calculate_summary(df):
    df = validate_data(df)

    return {
        "total_students": df["student"].nunique(),
        "total_skills": df["skill"].nunique(),
        "average_score": round(df["score"].mean(), 2),
        "proficiency_rate": round(
            (df["score"] >= 60).mean() * 100, 2
        ),
    }


def skill_analysis(df):
    df = validate_data(df)

    result = (
        df.groupby("skill")["score"]
        .mean()
        .round(2)
        .reset_index()
        .rename(columns={"score": "average_score"})
    )

    return result.sort_values("average_score")