"""Import assessment tables copied directly from Noor or spreadsheet grids."""
from io import StringIO
import re
import pandas as pd

STUDENT_ALIASES = {"student", "الطالب", "اسم الطالب", "اسم الطالبة", "اسم المتعلم", "اسم المتعلمة", "الاسم", "اسم الطالب/ة", "رمز الطالب"}
SKILL_ALIASES = {"skill", "المهارة", "المهارة التعليمية", "المجال", "المعيار"}
SCORE_ALIASES = {"score", "الدرجة", "الدرجه", "الدرجة النهائية", "الدرجة الكلية", "المجموع", "النتيجة", "الدرجة المستحقة", "درجة الطالب", "النسبة", "النسبة المئوية", "الدرجة من 100"}
IGNORE_COLUMNS = {"م", "رقم", "رقم الطالب", "الرقم", "الترتيب", "ت", "serial", "no", "رقم الهوية", "السجل المدني"}

def _key(value):
    value = str(value).strip().lower()
    value = re.sub(r"[ـًٌٍَُِّْ]", "", value)
    return re.sub(r"\s+", " ", value)

def _number(series):
    text = series.astype("string").str.strip()
    digit_map = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
    text = text.str.translate(digit_map).str.replace("٪", "", regex=False)
    text = text.str.replace("%", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(text, errors="coerce")

def parse_nor_paste(raw_text, default_skill="الاختبار العام", max_score=100):
    """Parse long, single-score, or wide skill tables copied from Noor."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ValueError("الصق جدول الدرجات أولًا.")
    if max_score <= 0:
        raise ValueError("الدرجة العظمى يجب أن تكون أكبر من صفر.")
    try:
        frame = pd.read_csv(StringIO(raw_text.strip()), sep="\t", dtype="string", keep_default_na=False, engine="python")
        if frame.shape[1] == 1:
            frame = pd.read_csv(StringIO(raw_text.strip()), sep=None, dtype="string", keep_default_na=False, engine="python")
    except Exception as exc:
        raise ValueError("تعذر قراءة الجدول. انسخه من نور مع عناوين الأعمدة والصقه كما هو.") from exc
    if frame.empty or frame.shape[1] < 2:
        raise ValueError("لم أتعرف على جدول. انسخ عمود أسماء الطلاب مع عمود درجة واحد على الأقل.")
    frame.columns = [str(c).strip() for c in frame.columns]
    normalized = {_key(c): c for c in frame.columns}
    student_col = next((normalized[a] for a in STUDENT_ALIASES if a in normalized), None)
    if student_col is None:
        student_col = next((c for c in frame.columns if "اسم الطالب" in _key(c) or _key(c) == "الاسم"), None)
    if student_col is None:
        raise ValueError("لم أجد عمود اسم الطالب. تأكد من نسخ عناوين الأعمدة مع البيانات.")
    skill_col = next((normalized[a] for a in SKILL_ALIASES if a in normalized), None)
    score_col = next((normalized[a] for a in SCORE_ALIASES if a in normalized), None)
    if skill_col and score_col:
        result = frame[[student_col, skill_col, score_col]].copy()
        result.columns = ["student", "skill", "raw_score"]
        result["score"] = _number(result["raw_score"]) / float(max_score) * 100
        result = result[["student", "skill", "score"]]
    else:
        candidates = []
        for col in frame.columns:
            if col == student_col or _key(col) in IGNORE_COLUMNS:
                continue
            values = _number(frame[col])
            if values.notna().any():
                candidates.append((col, values))
        if not candidates:
            raise ValueError("لم أجد عمود درجات رقميًا. تأكد من أن الدرجات ظاهرة في الجدول.")
        if len(candidates) == 1:
            col, values = candidates[0]
            label = str(col).strip()
            if _key(label) in SCORE_ALIASES or not label:
                label = default_skill
            result = pd.DataFrame({"student": frame[student_col], "skill": label, "score": values / float(max_score) * 100})
        else:
            result = pd.concat([
                pd.DataFrame({"student": frame[student_col], "skill": str(col).strip(), "score": values / float(max_score) * 100})
                for col, values in candidates
            ], ignore_index=True)
    result["student"] = result["student"].astype("string").str.strip()
    result["skill"] = result["skill"].astype("string").str.strip()
    result = result.dropna(subset=["score"])
    result = result[result["student"].ne("") & result["skill"].ne("")]
    if result.empty:
        raise ValueError("لم أجد صفوفًا صالحة تحتوي على أسماء ودرجات.")
    if not result["score"].between(0, 100).all():
        raise ValueError(f"توجد درجة أعلى من الدرجة العظمى ({max_score}) أو قيمة غير صحيحة. راجع الجدول قبل الاعتماد.")
    if result.duplicated(["student", "skill"]).any():
        raise ValueError("يوجد تكرار للطالب في المهارة نفسها. راجع الجدول لتجنب احتساب الدرجة مرتين.")
    return result.reset_index(drop=True)
