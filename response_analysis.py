"""Teacher-side recording and analysis of question-level assessment results."""
from __future__ import annotations

import pandas as pd

from assessment_builder import validate_question_blueprint

STUDENT_COLUMN = "student"
ALIASES = {
    "رمز الطالب": STUDENT_COLUMN,
    "الطالب": STUDENT_COLUMN,
    "student_code": STUDENT_COLUMN,
    "student": STUDENT_COLUMN,
}


def build_student_response_template(blueprint: pd.DataFrame) -> pd.DataFrame:
    """Create one row per student and one column per question; no identities included."""
    data = validate_question_blueprint(blueprint)
    return pd.DataFrame(columns=["رمز الطالب", *data["question"].tolist()])


def _normalize_digits(value):
    text = str(value).strip()
    return text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))


def validate_student_responses(frame: pd.DataFrame, blueprint: pd.DataFrame) -> pd.DataFrame:
    """Validate a wide response sheet and return normalized long-form records."""
    questions = validate_question_blueprint(blueprint)
    if frame is None or frame.empty:
        raise ValueError("أدخل صفًا واحدًا على الأقل من نتائج الطلاب.")
    source = frame.copy()
    source.columns = [ALIASES.get(str(c).strip().lower(), str(c).strip()) for c in source.columns]
    if STUDENT_COLUMN not in source.columns:
        raise ValueError("أضف عمود رمز الطالب إلى ملف الرصد.")
    expected = questions["question"].tolist()
    missing = [q for q in expected if q not in source.columns]
    if missing:
        raise ValueError("أعمدة الأسئلة التالية غير موجودة: " + "، ".join(missing))
    source = source[["student", *expected]].copy()
    source["student"] = source["student"].astype("string").str.strip()
    if source["student"].isna().any() or source["student"].eq("").any():
        raise ValueError("يوجد صف بلا رمز طالب. أكمل الرمز أو احذف الصف الفارغ.")
    if source["student"].duplicated().any():
        raise ValueError("يوجد رمز طالب مكرر. اجعل لكل طالب رمزًا واحدًا.")
    records = []
    for _, row in source.iterrows():
        for _, q in questions.iterrows():
            raw = row[q["question"]]
            if pd.isna(raw) or str(raw).strip() == "":
                continue
            numeric = pd.to_numeric(_normalize_digits(raw), errors="coerce")
            if pd.isna(numeric):
                raise ValueError(f"درجة غير رقمية للطالب {row['student']} في {q['question']}.")
            if numeric < 0 or numeric > float(q["max_score"]):
                raise ValueError(f"درجة {q['question']} للطالب {row['student']} يجب أن تكون بين 0 و{q['max_score']:g}.")
            records.append({
                "student": str(row["student"]),
                "question": q["question"],
                "score": float(numeric),
                "max_score": float(q["max_score"]),
                "skills": q["skills"],
            })
    if not records:
        raise ValueError("لا توجد درجات صالحة في ملف الرصد.")
    result = pd.DataFrame(records)
    if result.duplicated(["student", "question"]).any():
        raise ValueError("يوجد تكرار في رصد الطالب والسؤال.")
    return result


def analyze_question_responses(frame: pd.DataFrame, blueprint: pd.DataFrame, proficiency_threshold: float = 60) -> dict:
    """Summarize question, skill and student performance from question-level scores."""
    records = validate_student_responses(frame, blueprint)
    records["percent"] = records["score"] / records["max_score"] * 100
    question_report = (
        records.groupby("question", as_index=False)
        .agg(students_count=("student", "nunique"), average_score=("percent", "mean"),
             max_score=("max_score", "first"))
        .round(2)
    )
    question_report["status"] = question_report["average_score"].apply(
        lambda x: "متقن" if x >= proficiency_threshold else "يحتاج إلى تحسين"
    )
    skill_rows = []
    for _, row in records.iterrows():
        skills = [s.strip() for s in str(row["skills"]).split("؛") if s.strip()]
        for skill in skills:
            skill_rows.append({"student": row["student"], "skill": skill,
                               "percent": row["percent"], "weight": row["max_score"]})
    skill_data = pd.DataFrame(skill_rows)
    skill_report = (
        skill_data.groupby("skill")
        .apply(lambda g: pd.Series({
            "average_score": round(float((g["percent"] * g["weight"]).sum() / g["weight"].sum()), 2),
            "students_count": int(g["student"].nunique()),
            "question_count": int(records.loc[records["skills"].str.contains(g.name, regex=False), "question"].nunique()),
        }), include_groups=False)
        .reset_index()
    )
    skill_report["status"] = skill_report["average_score"].apply(
        lambda x: "متقنة" if x >= proficiency_threshold else "تحتاج إلى تحسين"
    )
    student_report = (
        records.groupby("student")
        .apply(lambda g: pd.Series({
            "average_score": round(float(g["score"].sum() / g["max_score"].sum() * 100), 2),
            "answered_questions": int(len(g)),
            "total_questions": int(len(blueprint)),
        }), include_groups=False)
        .reset_index()
    )
    student_report["status"] = student_report["average_score"].apply(
        lambda x: "متقن" if x >= proficiency_threshold else "يحتاج إلى متابعة"
    )
    return {
        "records": records,
        "questions": question_report.sort_values("average_score").reset_index(drop=True),
        "skills": skill_report.sort_values("average_score").reset_index(drop=True),
        "students": student_report.sort_values("average_score").reset_index(drop=True),
        "students_count": int(records["student"].nunique()),
        "answered_records": int(len(records)),
    }
