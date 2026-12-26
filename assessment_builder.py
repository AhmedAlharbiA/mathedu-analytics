"""Question blueprint utilities for mapping assessment items to mathematics skills.

This module stores assessment design metadata only. Student responses are handled
in a later workflow and should not be committed to the public repository.
"""
from __future__ import annotations

import pandas as pd

QUESTION_COLUMNS = ["question", "max_score", "skills"]


def validate_question_blueprint(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalize and validate a teacher-authored question-to-skill blueprint."""
    if frame is None or frame.empty:
        raise ValueError("أضف سؤالًا واحدًا على الأقل إلى نموذج الاختبار.")

    result = frame.copy()
    aliases = {
        "السؤال": "question",
        "رقم السؤال": "question",
        "الدرجة العظمى": "max_score",
        "الدرجة": "max_score",
        "المهارات": "skills",
        "المهارة": "skills",
    }
    result.columns = [aliases.get(str(c).strip(), str(c).strip().lower()) for c in result.columns]
    missing = [column for column in QUESTION_COLUMNS if column not in result.columns]
    if missing:
        raise ValueError("يلزم توفير أعمدة السؤال والدرجة العظمى والمهارات.")

    result = result[QUESTION_COLUMNS].copy()
    result["question"] = result["question"].astype("string").str.strip()
    result["skills"] = result["skills"].astype("string").fillna("").str.strip()
    result["max_score"] = pd.to_numeric(result["max_score"], errors="coerce")

    if result["question"].isna().any() or result["question"].eq("").any():
        raise ValueError("اكتب وصفًا أو رقمًا لكل سؤال.")
    if result["question"].duplicated().any():
        raise ValueError("يوجد رقم أو وصف سؤال مكرر. اجعل تعريف كل سؤال فريدًا.")
    if result["max_score"].isna().any() or (result["max_score"] <= 0).any():
        raise ValueError("يجب أن تكون الدرجة العظمى لكل سؤال رقمًا أكبر من صفر.")
    if result["skills"].eq("").any():
        raise ValueError("اربط كل سؤال بمهارة واحدة على الأقل.")

    result["skills"] = result["skills"].map(
        lambda value: "؛ ".join(dict.fromkeys(
            item.strip() for item in value.replace(",", "؛").split("؛") if item.strip()
        ))
    )
    if result["skills"].eq("").any():
        raise ValueError("لم يتم التعرف على مهارة صالحة في أحد الأسئلة.")

    return result.reset_index(drop=True)


def blueprint_summary(frame: pd.DataFrame) -> dict:
    """Return safe aggregate metadata for a validated question blueprint."""
    data = validate_question_blueprint(frame)
    skill_names = []
    for value in data["skills"]:
        for skill in value.split("؛"):
            skill = skill.strip()
            if skill and skill not in skill_names:
                skill_names.append(skill)
    return {
        "question_count": int(len(data)),
        "total_score": float(data["max_score"].sum()),
        "skill_count": len(skill_names),
        "skills": skill_names,
    }


def build_response_template(frame: pd.DataFrame) -> pd.DataFrame:
    """Build a blank teacher-entry grid; it contains no student identities."""
    data = validate_question_blueprint(frame)
    return pd.DataFrame({
        "رمز الطالب": ["" for _ in range(len(data))],
        "السؤال": data["question"],
        "الدرجة العظمى": data["max_score"],
        "درجة الطالب": ["" for _ in range(len(data))],
        "المهارات": data["skills"],
    })
