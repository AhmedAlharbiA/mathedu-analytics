"""Robust import and audit for assessment tables copied from Noor or spreadsheets."""
from io import StringIO
import re
import unicodedata
import pandas as pd

STUDENT_ALIASES = {
    "student", "الطالب", "الطالبة", "اسم الطالب", "اسم الطالبة",
    "اسم المتعلم", "اسم المتعلمة", "الاسم", "اسم الطالب/ة",
    "اسم الطالب / الطالبة", "رمز الطالب", "رقم الطالب",
}
SKILL_ALIASES = {"skill", "المهارة", "المهارة التعليمية", "المجال", "المعيار"}
SCORE_ALIASES = {
    "score", "الدرجة", "الدرجه", "الدرجة النهائية", "الدرجة الكلية",
    "المجموع", "النتيجة", "الدرجة المستحقة", "درجة الطالب",
    "النسبة", "النسبة المئوية", "الدرجة من 100",
}
IGNORE_COLUMNS = {
    "م", "رقم", "الرقم", "الترتيب", "ت", "serial", "no",
    "رقم الهوية", "السجل المدني", "رقم الجلوس", "رقم المستخدم",
}
TOTAL_ALIASES = {
    "المجموع", "المجموع الكلي", "الإجمالي", "الاجمالي", "المعدل",
    "المتوسط", "النسبة", "النسبة المئوية", "total", "grand total",
}


def _key(value):
    value = unicodedata.normalize("NFKC", str(value)).replace("\ufeff", "").strip().lower()
    value = re.sub(r"[ـًٌٍَُِّْ]", "", value)
    value = re.sub(r"[：:]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def _read_clipboard_table(raw_text):
    cleaned = raw_text.replace("\ufeff", "").strip()
    # Noor and Excel normally copy as TSV. Also accept CSV/semicolon clipboard data.
    for separator in ("\t", ";", ","):
        try:
            frame = pd.read_csv(
                StringIO(cleaned), sep=separator, dtype="string",
                keep_default_na=False, engine="python",
            )
            if frame.shape[1] > 1:
                return frame
        except Exception:
            continue
    raise ValueError("تعذر قراءة الجدول. انسخه من نور مع عناوين الأعمدة والصقه كما هو.")


def _number(series):
    text = series.astype("string").str.strip()
    digit_map = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
    text = text.str.translate(digit_map)
    text = text.str.replace("٪", "%", regex=False)
    # Normalize common Arabic/European decimal separators without misreading thousands.
    text = text.str.replace("٫", ".", regex=False).str.replace("٬", "", regex=False)
    text = text.str.replace(r"(?<=\d),(?=\d{3}(?:\D|$))", "", regex=True)
    text = text.str.replace(",", ".", regex=False)
    percent = text.str.contains("%", regex=False, na=False)
    numeric = pd.to_numeric(text.str.replace("%", "", regex=False).str.replace(" ", "", regex=False), errors="coerce")
    return numeric, percent


def _to_percent(raw, max_score):
    numeric, is_percent = _number(raw)
    scaled = numeric / float(max_score) * 100
    return scaled.where(~is_percent, numeric)


def parse_nor_paste_with_report(raw_text, default_skill="الاختبار العام", max_score=100):
    """Return normalized student/skill/score rows and a transparent import audit."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ValueError("الصق جدول الدرجات أولًا.")
    try:
        max_score = float(max_score)
    except (TypeError, ValueError):
        raise ValueError("أدخل الدرجة العظمى بصيغة رقمية.")
    if max_score <= 0:
        raise ValueError("الدرجة العظمى يجب أن تكون أكبر من صفر.")

    frame = _read_clipboard_table(raw_text)
    if frame.empty or frame.shape[1] < 2:
        raise ValueError("لم أتعرف على جدول. انسخ عمود أسماء الطلاب مع عمود درجة واحد على الأقل.")
    frame.columns = [str(c).replace("\ufeff", "").strip() for c in frame.columns]
    normalized = {_key(c): c for c in frame.columns}

    student_col = next((normalized[a] for a in STUDENT_ALIASES if a in normalized), None)
    if student_col is None:
        student_col = next((c for c in frame.columns if "اسم الطالب" in _key(c) or _key(c) == "الاسم"), None)
    if student_col is None:
        raise ValueError("لم أجد عمود اسم الطالب. تأكد من نسخ عناوين الأعمدة مع البيانات.")

    source_rows = len(frame)
    student_values = frame[student_col].astype("string").str.strip()
    nonempty_students = student_values.ne("")
    skill_col = next((normalized[a] for a in SKILL_ALIASES if a in normalized), None)
    score_col = next((normalized[a] for a in SCORE_ALIASES if a in normalized), None)
    pieces, detected_columns, excluded_columns = [], [], []

    if skill_col is not None and score_col is not None:
        detected_columns = [student_col, skill_col, score_col]
        raw_scores = frame[score_col].astype("string").str.strip()
        numeric, _ = _number(raw_scores)
        result = pd.DataFrame({
            "student": student_values,
            "skill": frame[skill_col].astype("string").str.strip(),
            "score": _to_percent(raw_scores, max_score),
            "_source_row": range(2, len(frame) + 2),
            "_raw_score": raw_scores,
        })
    else:
        candidates = []
        score_candidates = []
        for col in frame.columns:
            key = _key(col)
            if col == student_col or key in IGNORE_COLUMNS:
                excluded_columns.append(str(col))
                continue
            numeric, _ = _number(frame[col])
            if key in SCORE_ALIASES and numeric.notna().any():
                score_candidates.append((col, frame[col]))
            elif key in TOTAL_ALIASES:
                excluded_columns.append(str(col))
            elif numeric.notna().any():
                candidates.append((col, frame[col]))
            else:
                excluded_columns.append(str(col))
        # Prefer skill columns when present; otherwise treat one overall score column as the selected assessment.
        if not candidates:
            candidates = score_candidates
        if not candidates:
            raise ValueError("لم أجد عمود درجات رقميًا. تأكد من أن الدرجات ظاهرة في الجدول.")
        detected_columns = [student_col] + [c for c, _ in candidates]
        for col, raw in candidates:
            label = str(col).strip()
            if _key(label) in SCORE_ALIASES or not label:
                label = str(default_skill).strip() or "الاختبار العام"
            raw_scores = raw.astype("string").str.strip()
            pieces.append(pd.DataFrame({
                "student": student_values,
                "skill": label,
                "score": _to_percent(raw_scores, max_score),
                "_source_row": range(2, len(frame) + 2),
                "_raw_score": raw_scores,
            }))
        result = pd.concat(pieces, ignore_index=True)

    result["student"] = result["student"].astype("string").str.strip()
    result["skill"] = result["skill"].astype("string").str.strip()
    raw_present = result["_raw_score"].ne("")
    missing_student = result["student"].eq("")
    missing_skill = result["skill"].eq("")
    blank_scores = int((~raw_present).sum())
    invalid_scores = int((raw_present & result["score"].isna()).sum())
    missing_students = int(missing_student.sum())
    missing_skills = int((~missing_student & missing_skill).sum())

    out_of_range = result["score"].notna() & ~result["score"].between(0, 100)
    if out_of_range.any():
        examples = result.loc[out_of_range, ["_source_row", "student", "skill", "_raw_score"]].head(5)
        rows = "، ".join(str(int(v)) for v in examples["_source_row"])
        raise ValueError(
            f"توجد درجات خارج النطاق بعد التحويل إلى نسبة من 100 (صفوف المصدر: {rows}). "
            "راجع الدرجة العظمى أو القيم الملصقة قبل الاعتماد."
        )

    valid_mask = ~(missing_student | missing_skill | result["score"].isna())
    valid = result.loc[valid_mask].copy()
    duplicates = valid.duplicated(["student", "skill"], keep=False)
    if duplicates.any():
        examples = valid.loc[duplicates, ["student", "skill"]].drop_duplicates().head(5)
        labels = "، ".join(f"{r.student} / {r.skill}" for r in examples.itertuples(index=False))
        raise ValueError(f"يوجد تكرار للطالب في المهارة نفسها: {labels}. لا يمكن اعتماد البيانات قبل إزالة التكرار.")

    if valid.empty:
        raise ValueError("لم أجد صفوفًا صالحة تحتوي على اسم طالب ومهارة ودرجة رقمية.")

    report = {
        "source_rows": int(source_rows),
        "valid_records": int(len(valid)),
        "students_with_names": int(student_values[nonempty_students].nunique()),
        "rows_without_student": missing_students,
        "rows_without_skill": missing_skills,
        "invalid_scores": invalid_scores,
        "blank_scores": blank_scores,
        "skipped_records": int((~valid_mask).sum()),
        "detected_columns": [str(c) for c in detected_columns],
        "excluded_columns": excluded_columns,
        "has_warnings": bool(missing_students or missing_skills or invalid_scores or blank_scores),
    }
    return valid[["student", "skill", "score"]].reset_index(drop=True), report


def parse_nor_paste(raw_text, default_skill="الاختبار العام", max_score=100):
    """Backward-compatible parser returning only normalized records."""
    result, _ = parse_nor_paste_with_report(raw_text, default_skill, max_score)
    return result
