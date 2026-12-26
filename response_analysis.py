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
                raise ValueError(
                    f"خانة {q['question']} للطالب {row['student']} فارغة. "
                    "أدخل 0 إذا لم يجب الطالب، أو أكمل الدرجة قبل التحليل."
                )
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
    blueprint = validate_question_blueprint(blueprint)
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
        skill_data.assign(weighted_points=skill_data["percent"] * skill_data["weight"])
        .groupby("skill", as_index=False)
        .agg(weighted_points=("weighted_points", "sum"), total_weight=("weight", "sum"),
             students_count=("student", "nunique"))
    )
    skill_report["average_score"] = (skill_report["weighted_points"] / skill_report["total_weight"]).round(2)
    skill_report["question_count"] = skill_report["skill"].map({
        skill: sum(skill in [s.strip() for s in str(value).split("؛")] for value in blueprint["skills"])
        for skill in skill_report["skill"]
    })
    skill_report = skill_report.drop(columns=["weighted_points", "total_weight"])
    skill_report["status"] = skill_report["average_score"].apply(
        lambda x: "متقنة" if x >= proficiency_threshold else "تحتاج إلى تحسين"
    )
    student_report = (
        records.assign(weighted_score=records["score"], weight=records["max_score"])
        .groupby("student", as_index=False)
        .agg(weighted_score=("weighted_score", "sum"), total_weight=("weight", "sum"),
             answered_questions=("question", "nunique"))
    )
    student_report["average_score"] = (student_report["weighted_score"] / student_report["total_weight"] * 100).round(2)
    student_report["total_questions"] = int(len(blueprint))
    student_report = student_report.drop(columns=["weighted_score", "total_weight"])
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



def build_intervention_reports(report: dict, proficiency_threshold: float = 60) -> dict:
    """Build class-level and student-skill intervention plans from analyzed responses."""
    from treatment_plans import build_intervention_plan

    skills = report.get("skills", pd.DataFrame()).copy()
    if skills.empty:
        skill_plans = pd.DataFrame()
    else:
        skill_plans = pd.DataFrame([
            build_intervention_plan(row["skill"], row["average_score"], proficiency_threshold)
            for _, row in skills.iterrows()
            if float(row["average_score"]) < proficiency_threshold
        ])

    records = report.get("records", pd.DataFrame()).copy()
    individual_rows = []
    if not records.empty:
        records["weighted_points"] = records["score"] / records["max_score"] * 100 * records["max_score"]
        skill_records = []
        for _, row in records.iterrows():
            for skill in [item.strip() for item in str(row["skills"]).split("؛") if item.strip()]:
                skill_records.append({
                    "student": row["student"], "skill": skill,
                    "weighted_points": row["weighted_points"],
                    "weight": row["max_score"],
                })
        if skill_records:
            by_student_skill = pd.DataFrame(skill_records).groupby(
                ["student", "skill"], as_index=False
            ).agg(weighted_points=("weighted_points", "sum"), weight=("weight", "sum"))
            by_student_skill["average_score"] = (
                by_student_skill["weighted_points"] / by_student_skill["weight"]
            ).round(2)
            for _, row in by_student_skill.iterrows():
                if float(row["average_score"]) < proficiency_threshold:
                    plan = build_intervention_plan(
                        row["skill"], row["average_score"], proficiency_threshold,
                        student=row["student"],
                    )
                    plan["عدد الأسئلة المرصودة"] = int(
                        records[
                            (records["student"] == row["student"])
                            & records["skills"].map(
                                lambda value: row["skill"] in [
                                    item.strip() for item in str(value).split("؛") if item.strip()
                                ]
                            )
                        ]["question"].nunique()
                    )
                    individual_rows.append(plan)
    individual_plans = pd.DataFrame(individual_rows)
    return {"skills": skill_plans, "individual": individual_plans}
