import streamlit as st
import pandas as pd
import plotly.express as px
from io import BytesIO
from treatment_plans import build_intervention_plan
import nor_import

# Support both the current audited importer and older deployed revisions.
if hasattr(nor_import, "parse_nor_paste_with_report"):
    parse_nor_paste_with_report = nor_import.parse_nor_paste_with_report
else:
    parse_nor_paste = nor_import.parse_nor_paste

    def parse_nor_paste_with_report(raw_text, default_skill="الاختبار العام", max_score=100):
        parsed = parse_nor_paste(raw_text, default_skill=default_skill, max_score=max_score)
        return parsed, {
            "source_rows": int(len(parsed)),
            "valid_records": int(len(parsed)),
            "students_with_names": int(parsed["student"].nunique()),
            "rows_without_student": 0,
            "invalid_scores": 0,
            "blank_scores": 0,
            "detected_columns": list(parsed.columns),
        }

from math_analytics import (
    validate_data,
    calculate_summary,
    skill_analysis,
    student_analysis,
    compare_assessments,
)

st.set_page_config(page_title="منصة تحليل نتائج الرياضيات", page_icon="📊", layout="wide")

st.markdown("""
<style>
:root { --navy:#081D3A; --gold:#C6A66B; --ink:#142238; --line:#D6DEE8; }
html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"],
[data-testid="stMain"], [data-testid="stMainBlockContainer"] {
 color-scheme:light !important; font-family:"Noto Sans Arabic","Noto Naskh Arabic","Segoe UI",Tahoma,Arial,sans-serif !important;
 color:var(--ink) !important;
}
[data-testid="stAppViewContainer"] { background:#FFFFFF !important; }
[data-testid="stAppViewContainer"] p, [data-testid="stAppViewContainer"] li,
[data-testid="stAppViewContainer"] label, [data-testid="stMarkdownContainer"],
[data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"],
[data-testid="stAlert"] { color:var(--ink) !important; opacity:1 !important; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color:#475569 !important; font-size:.95rem !important; }
[data-testid="stMarkdownContainer"], [data-testid="stTitle"], [data-testid="stHeader"],
[data-testid="stSubheader"], [data-testid="stCaptionContainer"], [data-testid="stWidgetLabel"],
[data-testid="stAlert"], [data-testid="stExpander"] summary, [data-testid="stMetricLabel"],
[data-testid="stMetricValue"], [data-testid="stFileUploader"], [data-testid="stRadio"],
[data-testid="stSelectbox"], [data-testid="stSlider"], [data-testid="stNumberInput"],
[data-testid="stTextInput"], [data-testid="stTextArea"] { direction:rtl; text-align:right; unicode-bidi:plaintext; }
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
[data-testid="stWidgetLabel"] p { font-size:1.06rem !important; line-height:1.9 !important; }
[data-testid="stTitle"] h1 { font-size:2.15rem !important; font-weight:850 !important; color:var(--navy) !important; }
[data-testid="stSubheader"] h2, [data-testid="stSubheader"] h3, h2, h3 { font-size:1.38rem !important; font-weight:800 !important; color:var(--navy) !important; }
[data-testid="stMetric"] { background:#F1F5F9 !important; border:1px solid #CBD5E1 !important; border-top:4px solid var(--gold) !important; border-radius:14px; padding:16px !important; }
[data-testid="stMetricLabel"] { color:#334155 !important; font-size:.98rem !important; font-weight:700 !important; }
[data-testid="stMetricValue"] { color:var(--navy) !important; font-size:1.9rem !important; font-weight:850 !important; }
[data-testid="stSidebar"] { background:#F1F5F9 !important; border-left:1px solid var(--line); }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"], [data-testid="stSidebar"] [data-testid="stWidgetLabel"] { direction:rtl; text-align:right; color:var(--ink) !important; }
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input, [data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] div[data-baseweb="select"] > div { background:#FFFFFF !important; color:#142238 !important; border:1px solid #AAB8C8 !important; border-radius:9px !important; }
[data-testid="stRadio"] label, [data-testid="stCheckbox"] label { color:#142238 !important; font-weight:600 !important; }
[data-testid="stAlert"] { border-radius:12px !important; border:1px solid #CBD5E1 !important; }
.stButton button, .stDownloadButton button { border-radius:11px !important; min-height:3rem !important; font-weight:800 !important; font-size:1rem !important; opacity:1 !important; }
.stButton button[kind="primary"], .stDownloadButton button { background:var(--navy) !important; color:#FFFFFF !important; border:1px solid var(--navy) !important; }
.stButton button[kind="secondary"] { background:#FFFFFF !important; color:var(--navy) !important; border:1.5px solid #8A9AAF !important; }
.stButton button:hover, .stDownloadButton button:hover { filter:brightness(1.12); border-color:var(--gold) !important; }
[data-testid="stDataFrame"] { border:1px solid #CBD5E1 !important; border-radius:12px; }
[data-testid="stExpander"] { border:1px solid #D6DEE8 !important; border-radius:12px !important; background:#FFFFFF !important; }
hr { border-color:#D6DEE8 !important; }

/* Strong contrast for Streamlit's nested widgets and lower dashboard cards */
:root, [data-testid="stApp"], [data-testid="stAppViewContainer"] {
  --text-color:#142238 !important;
  --secondary-text-color:#334155 !important;
  --primary-color:#0B2A50 !important;
  --background-color:#FFFFFF !important;
  --secondary-background-color:#F1F5F9 !important;
}
[data-testid="stApp"] *, [data-testid="stSidebar"] * {
  text-shadow:none !important;
}
[data-testid="stMarkdownContainer"] *,
[data-testid="stWidgetLabel"] *,
[data-testid="stMetric"] *,
[data-testid="stAlert"] *,
[data-testid="stExpander"] *,
[data-testid="stTabs"] *,
[data-testid="stRadio"] *,
[data-testid="stCheckbox"] *,
[data-testid="stSelectbox"] *,
[data-testid="stMultiSelect"] *,
[data-testid="stNumberInput"] *,
[data-testid="stTextInput"] *,
[data-testid="stTextArea"] *,
[data-testid="stFileUploader"] *,
[data-testid="stDownloadButton"] * {
  opacity:1 !important;
  color:#142238 !important;
}
[data-testid="stMetric"] {
  background:#EAF0F6 !important;
  border:1.5px solid #AEBBCB !important;
  border-top:5px solid #B58B45 !important;
  box-shadow:0 2px 8px rgba(8,29,58,.08) !important;
}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {
  color:#26384D !important;
  font-weight:800 !important;
}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {
  color:#081D3A !important;
  font-weight:900 !important;
}
[data-testid="stAlert"] {
  background:#F1F5F9 !important;
}
[data-testid="stExpander"] {
  background:#FFFFFF !important;
  border:1.5px solid #B8C4D2 !important;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary * {
  color:#081D3A !important;
  font-weight:800 !important;
}
[data-testid="stTabs"] button,
[data-testid="stTabs"] button * {
  color:#24364B !important;
  font-weight:800 !important;
}
[data-testid="stTabs"] button[aria-selected="true"] {
  color:#081D3A !important;
  border-bottom:3px solid #B58B45 !important;
}
[data-testid="stDataFrame"] {
  background:#FFFFFF !important;
  border:1.5px solid #AEBBCB !important;
}
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
  color:#64748B !important;
  opacity:1 !important;
}
[data-testid="stFileUploader"] section {
  background:#F8FAFC !important;
  border:2px dashed #94A3B8 !important;
}
[data-testid="stFileUploader"] small,
[data-testid="stCaptionContainer"] * {
  color:#475569 !important;
  opacity:1 !important;
}
[data-testid="stApp"] [disabled],
[data-testid="stSidebar"] [disabled] {
  color:#64748B !important;
  opacity:1 !important;
}

/* Force light surfaces + dark readable text inside every dashboard card */
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stVerticalBlockBorderWrapper"] > div,
[data-testid="stExpander"],
[data-testid="stExpander"] details,
[data-testid="stMetric"],
[data-testid="stAlert"],
[data-testid="stNotification"],
[data-testid="stForm"],
[data-testid="stPopover"] {
  background-color:#FFFFFF !important;
  color:#172B45 !important;
  border-color:#B8C6D6 !important;
}
[data-testid="stVerticalBlockBorderWrapper"] *,
[data-testid="stExpander"] *,
[data-testid="stMetric"] *,
[data-testid="stAlert"] *,
[data-testid="stNotification"] *,
[data-testid="stForm"] *,
[data-testid="stPopover"] * {
  color:#172B45 !important;
  opacity:1 !important;
  -webkit-text-fill-color:#172B45 !important;
}
[data-testid="stVerticalBlockBorderWrapper"] h1,
[data-testid="stVerticalBlockBorderWrapper"] h2,
[data-testid="stVerticalBlockBorderWrapper"] h3,
[data-testid="stExpander"] summary,
[data-testid="stMetricValue"],
[data-testid="stMetricValue"] * {
  color:#081D3A !important;
  -webkit-text-fill-color:#081D3A !important;
  font-weight:850 !important;
}
[data-testid="stVerticalBlockBorderWrapper"] p,
[data-testid="stVerticalBlockBorderWrapper"] li,
[data-testid="stExpander"] p,
[data-testid="stAlert"] p,
[data-testid="stNotification"] p {
  color:#26384D !important;
  -webkit-text-fill-color:#26384D !important;
  line-height:1.9 !important;
}
[data-testid="stVerticalBlockBorderWrapper"] a,
[data-testid="stExpander"] a {
  color:#075985 !important;
  -webkit-text-fill-color:#075985 !important;
}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stCaptionContainer"],
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stCaptionContainer"] * {
  color:#475569 !important;
  -webkit-text-fill-color:#475569 !important;
}
</style>
""", unsafe_allow_html=True)



def build_excel_report(summary, skills, students, treatment, individual, comparison, threshold):
    """Create a single multi-sheet workbook for the classroom report."""
    output = BytesIO()
    summary_df = pd.DataFrame([
        {"المؤشر": "عدد الطلاب", "القيمة": summary["total_students"]},
        {"المؤشر": "عدد المهارات", "القيمة": summary["total_skills"]},
        {"المؤشر": "عدد السجلات", "القيمة": summary["total_records"]},
        {"المؤشر": "متوسط الدرجات (%)", "القيمة": summary["average_score"]},
        {"المؤشر": "نسبة الإتقان (%)", "القيمة": summary["proficiency_rate"]},
        {"المؤشر": "حد الإتقان المعتمد (%)", "القيمة": threshold},
    ])
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="ملخص التقرير", index=False)
        skills.to_excel(writer, sheet_name="تحليل المهارات", index=False)
        students.to_excel(writer, sheet_name="أداء الطلاب", index=False)
        treatment.to_excel(writer, sheet_name="علاج المهارات", index=False)
        individual.to_excel(writer, sheet_name="العلاج الفردي", index=False)
        if comparison is not None and not comparison.empty:
            comparison.to_excel(writer, sheet_name="قياس الأثر", index=False)
        for worksheet in writer.book.worksheets:
            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions
            for column_cells in worksheet.columns:
                max_length = max(
                    (len(str(cell.value)) for cell in column_cells if cell.value is not None),
                    default=10,
                )
                worksheet.column_dimensions[column_cells[0].column_letter].width = min(max(max_length + 3, 14), 48)
    output.seek(0)
    return output.getvalue()



@st.cache_resource
def load_arabic_pdf_font():
    import requests
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    font_path = "/tmp/NotoSansArabic.ttf"
    font_url = "https://raw.githubusercontent.com/google/fonts/main/ofl/notosansarabic/NotoSansArabic%5Bwdth%2Cwght%5D.ttf"
    response = requests.get(font_url, timeout=20)
    response.raise_for_status()
    with open(font_path, "wb") as font_file:
        font_file.write(response.content)
    pdfmetrics.registerFont(TTFont("NotoArabic", font_path))
    return "NotoArabic"


def _pdf_rtl(value):
    import html
    import re
    import unicodedata
    import arabic_reshaper
    from bidi.algorithm import get_display

    text = unicodedata.normalize("NFC", str(value if value is not None else ""))
    text = text.replace("\u200f", "").replace("\u200e", "").replace("\u202a", "").replace("\u202c", "")
    text = re.sub(r"[ \t]+", " ", text).strip()
    # Keep Arabic punctuation attached to the phrase and avoid a dangling full stop.
    text = re.sub(r"\s*[.،؛]+\s*$", "", text)
    if not re.search(r"[\u0600-\u06FF]", text):
        return html.escape(text)
    shaped = arabic_reshaper.reshape(text)
    return get_display(shaped, base_dir="R")

def _pdf_table(dataframe, styles, max_rows=250, available_width=265):
    from reportlab.platypus import Table, TableStyle, Paragraph
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_RIGHT
    from reportlab.lib.units import mm
    from reportlab.lib.styles import ParagraphStyle
    if dataframe is None or dataframe.empty:
        return [Paragraph(_pdf_rtl("لا توجد بيانات في هذا القسم."), styles["body"])]
    view = dataframe.head(max_rows).copy()
    headers = list(view.columns)[::-1]
    rows = [[Paragraph(_pdf_rtl(h), styles["table_header"]) for h in headers]]
    for _, record in view.iterrows():
        rows.append([Paragraph(_pdf_rtl(record[h]), styles["table_cell"]) for h in headers])
    widths = [available_width * mm / max(len(headers), 1)] * len(headers)
    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="RIGHT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#081D3A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D8DDE5")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    result = [table]
    if len(dataframe) > max_rows:
        result.append(Paragraph(_pdf_rtl(f"ملاحظة: عُرض أول {max_rows} صفًا من أصل {len(dataframe)}."), styles["small"]))
    return result


def build_pdf_report(summary, skills, students, treatment, individual, comparison,
                     threshold, school_name, teacher_name, class_name):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_RIGHT, TA_CENTER
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    font_name = load_arabic_pdf_font()
    output = BytesIO()
    page_width, page_height = landscape(A4)
    content_width = page_width - (32 * mm)
    doc = SimpleDocTemplate(
        output, pagesize=landscape(A4), rightMargin=16*mm, leftMargin=16*mm,
        topMargin=15*mm, bottomMargin=15*mm, title="تقرير تحليل نتائج الرياضيات",
        author=teacher_name or "منصة تحليل نتائج الرياضيات",
    )
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("ArabicTitle", parent=base["Title"], fontName=font_name,
                                fontSize=24, leading=32, alignment=TA_CENTER,
                                textColor=colors.HexColor("#081D3A"), spaceAfter=8),
        "subtitle": ParagraphStyle("ArabicSubtitle", parent=base["Normal"], fontName=font_name,
                                   fontSize=12, leading=19, alignment=TA_CENTER,
                                   textColor=colors.HexColor("#263445"), spaceAfter=12),
        "heading": ParagraphStyle("ArabicHeading", parent=base["Heading2"], fontName=font_name,
                                  fontSize=16, leading=23, alignment=TA_RIGHT,
                                  textColor=colors.HexColor("#081D3A"), spaceBefore=12, spaceAfter=7),
        "body": ParagraphStyle("ArabicBody", parent=base["Normal"], fontName=font_name,
                               fontSize=12, leading=19, alignment=TA_RIGHT),
        "table_header": ParagraphStyle("ArabicTableHeader", parent=base["Normal"], fontName=font_name,
                                       fontSize=10.5, leading=16, alignment=TA_RIGHT,
                                       textColor=colors.white),
        "table_cell": ParagraphStyle("ArabicTableCell", parent=base["Normal"], fontName=font_name,
                                     fontSize=10.5, leading=16, alignment=TA_RIGHT,
                                     textColor=colors.HexColor("#111827")),
        "small": ParagraphStyle("ArabicSmall", parent=base["Normal"], fontName=font_name,
                                fontSize=10.5, leading=16, alignment=TA_RIGHT,
                                textColor=colors.HexColor("#263445")),
    }
    story = [
        Paragraph(_pdf_rtl("تقرير تحليل نتائج الرياضيات"), styles["title"]),
        Paragraph(_pdf_rtl("تقرير تعليمي وتحليلي"), styles["subtitle"]),
    ]
    metadata = [
        [_pdf_rtl("المدرسة"), _pdf_rtl(school_name or "—"),
         _pdf_rtl("المعلم"), _pdf_rtl(teacher_name or "—")],
        [_pdf_rtl("الصف / الفصل"), _pdf_rtl(class_name or "—"),
         _pdf_rtl("حد الإتقان"), _pdf_rtl(f"{threshold}%")],
    ]
    meta_table = Table(metadata, colWidths=[28*mm, 78*mm, 25*mm, 78*mm])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F3F5F8")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#081D3A")),
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8DDE5")),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    story += [meta_table, Spacer(1, 8*mm), Paragraph(_pdf_rtl("ملخص الأداء"), styles["heading"])]
    summary_rows = [
        [_pdf_rtl("عدد الطلاب"), str(summary["total_students"]),
         _pdf_rtl("عدد المهارات"), str(summary["total_skills"])],
        [_pdf_rtl("متوسط الدرجات"), f'{summary["average_score"]}%',
         _pdf_rtl("نسبة الإتقان"), f'{summary["proficiency_rate"]}%'],
        [_pdf_rtl("عدد السجلات"), str(summary["total_records"]),
         _pdf_rtl("حد الإتقان"), f"{threshold}%"],
    ]
    summary_table = Table(summary_rows, colWidths=[42*mm, 35*mm, 42*mm, 35*mm])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8DDE5")),
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    story += [summary_table, Paragraph(_pdf_rtl("تحليل المهارات"), styles["heading"])]
    story += _pdf_table(skills, styles, available_width=content_width / mm)
    story += [Paragraph(_pdf_rtl("أداء الطلاب"), styles["heading"])]
    story += _pdf_table(students, styles, available_width=content_width / mm)
    story += [Paragraph(_pdf_rtl("الخطة العلاجية على مستوى المهارة"), styles["heading"])]
    story += _pdf_table(treatment, styles, available_width=content_width / mm)
    story += [Paragraph(_pdf_rtl("الخطط العلاجية الفردية"), styles["heading"])]
    story += _pdf_table(individual, styles, available_width=content_width / mm)
    if comparison is not None and not comparison.empty:
        story += [Paragraph(_pdf_rtl("قياس أثر التدخل العلاجي"), styles["heading"])]
        story += _pdf_table(comparison, styles, available_width=content_width / mm)
    def add_page_number(canvas, document):
        canvas.saveState()
        canvas.setFont(font_name, 8)
        canvas.setFillColor(colors.HexColor("#6B7280"))
        canvas.drawRightString(landscape(A4)[0] - 14*mm, 9*mm,
                               _pdf_rtl(f"صفحة {document.page}"))
        canvas.restoreState()
    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    output.seek(0)
    return output.getvalue()



def translate_skill_name(value):
    """Translate common English mathematics skill labels for teacher-facing reports."""
    raw = str(value).strip()
    key = raw.casefold().replace("_", " ").replace("-", " ")
    translations = {
        "addition": "الجمع", "add": "الجمع", "adding": "الجمع", "addition facts": "حقائق الجمع",
        "subtraction": "الطرح", "subtract": "الطرح", "subtraction facts": "حقائق الطرح",
        "multiplication": "الضرب", "multiply": "الضرب", "multiplication facts": "حقائق الضرب",
        "division": "القسمة", "divide": "القسمة", "division facts": "حقائق القسمة",
        "fractions": "الكسور", "fraction": "الكسور",
        "decimals": "الأعداد العشرية", "decimal": "الأعداد العشرية",
        "measurement": "القياس", "geometry": "الهندسة", "shapes": "الأشكال الهندسية",
        "place value": "القيمة المنزلية", "number sense": "الحس العددي",
        "word problems": "المسائل اللفظية", "problem solving": "حل المسائل",
        "patterns": "الأنماط", "algebra": "الجبر", "data": "البيانات",
        "statistics": "الإحصاء", "probability": "الاحتمال",
        "time": "الوقت", "money": "النقود", "area": "المساحة",
        "perimeter": "المحيط", "volume": "الحجم", "angles": "الزوايا",
        "rounding": "التقريب", "comparison": "المقارنة", "ordering": "ترتيب الأعداد",
        "integers": "الأعداد الصحيحة", "whole numbers": "الأعداد الكلية",
        "decimals operations": "العمليات على الأعداد العشرية",
        "coordinate plane": "المستوى الإحداثي", "coordinates": "الإحداثيات",
        "units": "وحدات القياس", "fractions operations": "العمليات على الكسور",
    }
    if key in translations:
        return translations[key]
    # Also recognize longer labels such as "Addition within 100" or "Basic multiplication".
    keyword_groups = [
        (("addition", "add "), "الجمع"),
        (("subtraction", "subtract"), "الطرح"),
        (("multiplication", "multiply"), "الضرب"),
        (("division", "divide"), "القسمة"),
        (("fraction",), "الكسور"),
        (("decimal",), "الأعداد العشرية"),
        (("measurement", "measuring"), "القياس"),
        (("geometry", "geometric", "shape"), "الهندسة والأشكال"),
        (("place value",), "القيمة المنزلية"),
        (("word problem", "problem solving"), "حل المسائل اللفظية"),
        (("statistics",), "الإحصاء"),
        (("probability",), "الاحتمال"),
        (("area",), "المساحة"),
        (("perimeter",), "المحيط"),
        (("volume",), "الحجم"),
        (("angle",), "الزوايا"),
        (("round",), "التقريب"),
    ]
    for keywords, arabic_label in keyword_groups:
        if any(word in key for word in keywords):
            return arabic_label
    return raw


def localize_report_frame(frame):
    """Return a teacher-facing Arabic copy without changing calculation data."""
    if frame is None or frame.empty:
        return frame.copy() if frame is not None else pd.DataFrame()
    result = frame.copy()
    column_names = {
        "student": "رمز الطالب", "skill": "المهارة", "score": "الدرجة",
        "average_score": "متوسط الدرجة", "proficiency_rate": "نسبة الإتقان",
        "students_count": "عدد الطلاب", "skills_count": "عدد المهارات",
        "status": "الحالة", "before_score": "الدرجة القبلية",
        "after_score": "الدرجة البعدية", "improvement": "مقدار التحسن",
    }
    result = result.rename(columns={col: column_names.get(col, col) for col in result.columns})
    for column in ("المهارة", "المهارة المستهدفة"):
        if column in result.columns:
            result[column] = result[column].map(translate_skill_name)
    status_translations = {
        "mastered": "متقنة", "proficient": "متقنة",
        "needs improvement": "تحتاج إلى تحسين", "needs support": "تحتاج إلى دعم",
        "improved": "تحسن", "no change": "دون تغير", "declined": "تراجع",
    }
    for column in ("الحالة", "نتيجة المتابعة"):
        if column in result.columns:
            result[column] = result[column].map(
                lambda value: status_translations.get(str(value).strip().casefold(), value)
            )
    return result

def read_assessment(uploaded_file):
    if uploaded_file.name.lower().endswith(".xlsx"):
        return pd.read_excel(uploaded_file)
    return pd.read_csv(uploaded_file)


def arabic_skill_advice(skill, score, threshold=60, student=None):
    plan = build_intervention_plan(skill, score, threshold=threshold, student=student)
    if student is None:
        plan.pop("رمز الطالب", None)
    return plan


st.title("منصة تحليل نتائج الرياضيات")
st.markdown(
    """
    **أداة عملية للمعلمين والمعلمات لتحليل نتائج الطلاب وتحويلها إلى خطوات تعليمية واضحة.**

    <div style="background:#F4F7FB;border:1px solid #DCE5EF;border-right:5px solid #B99A62;border-radius:14px;padding:18px 20px;margin:12px 0 20px 0;direction:rtl;text-align:right">
      <div style="font-size:1.08rem;font-weight:800;color:#081D3A;margin-bottom:8px">كيف تبدأ؟</div>
      <div style="font-size:1rem;line-height:2;color:#334155">
        <b>١. أدخل النتائج:</b> ارفع ملف Excel أو CSV يحتوي على الطالب والمهارة والدرجة.<br>
        <b>٢. اقرأ التشخيص:</b> تعرّف على المهارات التي تحتاج إلى دعم والطلاب الذين يحتاجون إلى متابعة.<br>
        <b>٣. نفّذ الخطة:</b> استخدم المقترحات وعدّلها بما يناسب مستوى طلابك.<br>
        <b>٤. قِس الأثر:</b> ارفع الاختبار البعدي لمعرفة مقدار التحسن.
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption("المنصة أداة مساندة لاتخاذ القرار التعليمي، وليست بديلًا عن حكم المعلم وملاحظته لأداء الطالب.")

with st.sidebar:
    st.header("١. إعداد التحليل")
    threshold = st.slider("درجة الإتقان المطلوبة", min_value=1, max_value=100, value=60, help="أي طالب أو مهارة تقل نتيجته عن هذه الدرجة سيظهر ضمن أولويات المتابعة.")
    source = st.radio("اختر طريقة إدخال النتائج", ["نسخ ولصق من نور", "رفع Excel أو CSV للتحليل", "بيانات تجريبية للتجربة"], help="النسخ واللصق هو الأسرع: انسخ جدول الطلاب والدرجات من نور ثم الصقه هنا.")
    st.divider()
    st.subheader("٢. بيانات التقرير")
    school_name = st.text_input("اسم المدرسة (اختياري)", placeholder="مثال: مدرسة ...")
    teacher_name = st.text_input("اسم المعلم أو المعلمة (اختياري)", placeholder="اكتب الاسم")
    class_name = st.text_input("الصف والفصل (اختياري)", placeholder="مثال: الثالث الابتدائي - أ")

data = None
if source == "بيانات تجريبية للتجربة":
    try:
        data = pd.read_csv("sample_data/demo_results.csv")
        st.info("أنت الآن في وضع التجربة. اختر «نسخ ولصق من نور» لإدخال نتائج فصلك بسرعة.")
    except FileNotFoundError:
        st.error("تعذر العثور على ملف البيانات التجريبية.")
elif source == "نسخ ولصق من نور":
    st.subheader("٣. الصق جدول الدرجات من نور")
    st.markdown("افتح نتائج الطلاب في نور، وحدد الجدول مع عناوين الأعمدة، ثم انسخه والصقه في المربع. لا تحتاج إلى تعديل الجدول أو تحويله إلى Excel.")
    st.info("تُعالج البيانات داخل جلسة التحليل. تجنب مشاركة بيانات الطلاب خارج الأنظمة المعتمدة في مدرستك.")
    pasted_table = st.text_area("الصق الجدول هنا", height=220,
        placeholder="اسم الطالب    الدرجة\nطالب ١    18\nطالب ٢    15", key="noor_pasted_table")
    paste_col1, paste_col2 = st.columns(2)
    with paste_col1:
        default_skill = st.text_input("اسم الاختبار أو المهارة", value="الاختبار العام",
            help="إذا كان الجدول يحتوي على عمود درجة واحد فقط، سيُستخدم هذا الاسم.")
    with paste_col2:
        max_score = st.number_input("الدرجة العظمى في نور", min_value=1.0, max_value=1000.0,
            value=100.0, step=1.0,
            help="مثال: إذا كانت الدرجة من 20 فاكتب 20، وستحوّلها المنصة تلقائيًا إلى نسبة من 100.")
    if st.button("تحليل الدرجات الملصقة", type="primary", use_container_width=True):
        try:
            parsed, import_report = parse_nor_paste_with_report(
                pasted_table, default_skill=default_skill, max_score=max_score
            )
            st.session_state["noor_import_data"] = parsed
            st.session_state["noor_import_report"] = import_report
            st.success(
                f"تم التعرف على {parsed['student'].nunique()} طالبًا و"
                f"{parsed['skill'].nunique()} مهارة/اختبار، بإجمالي {len(parsed)} سجلًا صالحًا."
            )
            if import_report["rows_without_student"] or import_report["invalid_scores"] or import_report["blank_scores"]:
                st.warning(
                    "تنبيه مراجعة الاستيراد: "
                    f"{import_report['rows_without_student']} صف بلا اسم طالب، "
                    f"{import_report['blank_scores']} خانة درجة فارغة، "
                    f"{import_report['invalid_scores']} قيمة درجة غير رقمية. "
                    "راجع المعاينة قبل اعتماد التحليل."
                )
            with st.expander("تفاصيل فحص البيانات المستوردة"):
                st.write({
                    "عدد صفوف المصدر": import_report["source_rows"],
                    "عدد السجلات الصالحة": import_report["valid_records"],
                    "الأعمدة التي تم التعرف عليها": import_report["detected_columns"],
                })
        except ValueError as exc:
            st.session_state.pop("noor_import_data", None)
            st.error(str(exc))
    data = st.session_state.get("noor_import_data")
    if data is not None:
        st.caption("معاينة البيانات بعد التحويل — راجعها قبل متابعة التحليل.")
        st.dataframe(data.head(15), use_container_width=True, hide_index=True)
else:
    uploaded_file = st.file_uploader(
        "٣. ارفع ملف نتائج الاختبار",
        type=["csv", "xlsx"],
        help="يجب أن يحتوي الملف على ثلاثة أعمدة: الطالب، المهارة، الدرجة. الدرجات من 0 إلى 100. يمكنك تحميل القالب من أسفل الصفحة.",
        key="before_upload",
    )
    if uploaded_file is not None:
        try:
            data = read_assessment(uploaded_file)
        except Exception:
            st.error("تعذر قراءة الملف. تأكد من سلامة الملف وأنه بصيغة CSV أو Excel.")

if data is not None:
    try:
        data = validate_data(data)
        summary = calculate_summary(data, threshold)
        skills = skill_analysis(data, threshold)
        students = student_analysis(data, threshold)

        st.success("اكتمل التحليل. انتقل بين الأقسام أدناه لمراجعة النتائج والخطط والتقارير.")
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("عدد الطلاب", summary["total_students"])
        c2.metric("عدد المهارات", summary["total_skills"])
        c3.metric("عدد السجلات", summary["total_records"])
        c4.metric("متوسط الدرجات", f'{summary["average_score"]}%')
        c5.metric("نسبة الإتقان", f'{summary["proficiency_rate"]}%')

        st.divider()
        left, right = st.columns(2)
        with left:
            st.subheader("متوسط الأداء حسب المهارة")
            chart_data = skills.copy()
            chart_data["skill"] = chart_data["skill"].map(translate_skill_name)
            chart = px.bar(
                chart_data, x="average_score", y="skill", orientation="h",
                color="average_score", range_x=[0, 100],
                labels={"skill": "المهارة", "average_score": "متوسط الدرجة"},
            )
            chart.update_layout(
                yaxis={"categoryorder": "total ascending"},
                xaxis_title="متوسط الدرجة (%)", yaxis_title="المهارة",
                coloraxis_colorbar_title="الدرجة",
            )
            st.plotly_chart(chart, use_container_width=True)
        with right:
            st.subheader("نسبة الإتقان حسب المهارة")
            proficiency_chart = px.bar(
                chart_data, x="proficiency_rate", y="skill", orientation="h",
                range_x=[0, 100],
                labels={"skill": "المهارة", "proficiency_rate": "نسبة الإتقان"},
            )
            proficiency_chart.update_layout(xaxis_title="نسبة الإتقان (%)", yaxis_title="المهارة")
            st.plotly_chart(proficiency_chart, use_container_width=True)

        treatment = pd.DataFrame()
        individual_df = pd.DataFrame()
        comparison_display = None

        st.subheader("أولًا: ما المهارات التي تحتاج إلى دعم؟")
        weak_skills = skills[skills["average_score"] < threshold].copy()
        if weak_skills.empty:
            st.success("جميع المهارات وصلت إلى حد الإتقان المحدد.")
        else:
            st.warning(f"توجد {len(weak_skills)} مهارة تحتاج إلى تدخل علاجي.")
            weak_display = localize_report_frame(weak_skills)
            st.dataframe(weak_display, use_container_width=True, hide_index=True)

            st.subheader("خطة مقترحة لدعم كل مهارة")
            plans = []
            for _, row in weak_skills.iterrows():
                plan = {"المهارة": translate_skill_name(row["skill"]), "متوسط الدرجة": row["average_score"]}
                plan.update(arabic_skill_advice(row["skill"], row["average_score"], threshold=threshold))
                plans.append(plan)
            treatment = pd.DataFrame(plans)
            st.caption("مقترحات أولية تُراجع وتُعدّل وفق تحليل أخطاء الطلاب واحتياجاتهم الفعلية.")
            st.dataframe(treatment, use_container_width=True, hide_index=True)
            st.download_button(
                "تحميل الخطة العلاجية للمهارات",
                data=treatment.to_csv(index=False).encode("utf-8-sig"),
                file_name="الخطة_العلاجية_للمهارات.csv",
                mime="text/csv",
                use_container_width=True,
            )

        st.subheader("ثانيًا: من الطلاب الذين يحتاجون إلى متابعة فردية؟")
        individual_plans = []
        for _, row in data.iterrows():
            if row["score"] < threshold:
                plan = arabic_skill_advice(
                    row["skill"], row["score"], threshold=threshold, student=row["student"]
                )
                plan["الدرجة القبلية"] = row["score"]
                individual_plans.append(plan)

        if individual_plans:
            individual_df = pd.DataFrame(individual_plans)
            st.caption("تظهر هنا المهارات التي لم يبلغ فيها الطالب حد الإتقان، مع مقترح تدخل خاص بها.")
            st.dataframe(individual_df, use_container_width=True, hide_index=True)
            st.download_button(
                "تحميل الخطط العلاجية الفردية",
                data=individual_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="الخطط_العلاجية_الفردية.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.success("لا توجد حالات فردية دون حد الإتقان في البيانات الحالية.")

        st.subheader("ملخص أداء جميع الطلاب")
        student_display = students.rename(columns={
            "student": "رمز الطالب", "average_score": "متوسط الدرجات",
            "skills_count": "عدد المهارات", "proficiency_rate": "نسبة الإتقان",
        })
        st.dataframe(student_display, use_container_width=True, hide_index=True)

        skills_display = localize_report_frame(skills)
        d1, d2 = st.columns(2)
        d1.download_button(
            "تحميل تقرير المهارات",
            data=skills_display.to_csv(index=False).encode("utf-8-sig"),
            file_name="تقرير_المهارات.csv", mime="text/csv", use_container_width=True,
        )
        d2.download_button(
            "تحميل تقرير الطلاب",
            data=student_display.to_csv(index=False).encode("utf-8-sig"),
            file_name="تقرير_الطلاب.csv", mime="text/csv", use_container_width=True,
        )


        st.divider()
        st.subheader("ثالثًا: متابعة التحسن بعد تنفيذ الخطة")
        st.write("بعد تنفيذ الأنشطة العلاجية، ارفع نتائج الاختبار التالي. استخدم رموز الطلاب وأسماء المهارات نفسها التي استخدمتها في الملف الأول.")
        after_file = st.file_uploader(
            "ارفع نتائج الاختبار البعدي هنا",
            type=["csv", "xlsx"],
            key="after_upload",
            help="استخدم رموز الطلاب وأسماء المهارات نفسها في الاختبار القبلي.",
        )
        if after_file is not None:
            try:
                after_data = validate_data(read_assessment(after_file))
                comparison = compare_assessments(data, after_data)
                avg_before = comparison["before_score"].mean()
                avg_after = comparison["after_score"].mean()
                avg_gain = comparison["improvement"].mean()
                improved = int((comparison["improvement"] > 0).sum())
                unchanged = int((comparison["improvement"] == 0).sum())
                declined = int((comparison["improvement"] < 0).sum())

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("متوسط الاختبار القبلي", f"{avg_before:.1f}%")
                m2.metric("متوسط الاختبار البعدي", f"{avg_after:.1f}%")
                m3.metric("متوسط مقدار التحسن", f"{avg_gain:+.1f}")
                m4.metric("عدد المهارات المتحسنة", improved)

                st.write(f"تحسن: {improved} | دون تغير: {unchanged} | تراجع: {declined}")
                comparison_display = localize_report_frame(comparison)
                st.dataframe(comparison_display, use_container_width=True, hide_index=True)
                st.download_button(
                    "تحميل تقرير قياس الأثر",
                    data=comparison_display.to_csv(index=False).encode("utf-8-sig"),
                    file_name="تقرير_قياس_أثر_العلاج.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
            except ValueError as error:
                st.error(str(error))
            except Exception:
                st.error("تعذر قراءة ملف الاختبار البعدي. تحقق من تنسيق الملف.")
        st.divider()
        st.subheader("رابعًا: التقارير النهائية")
        st.caption("بعد اكتمال التحليل، حمّل نسخة Excel القابلة للفرز والمراجعة أو تقرير PDF المنسق للطباعة والمشاركة.")
        report_bytes = build_excel_report(
            summary,
            skills_display,
            student_display,
            treatment,
            individual_df,
            comparison_display,
            threshold,
        )
        try:
            pdf_bytes = build_pdf_report(
                summary, skills_display, student_display, treatment, individual_df,
                comparison_display, threshold, school_name, teacher_name, class_name,
            )
            report_col_pdf, report_col_excel = st.columns(2)
            with report_col_pdf:
                st.download_button(
                    "تحميل تقرير PDF للطباعة",
                    data=pdf_bytes,
                    file_name="تقرير_تحليل_نتائج_الرياضيات.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    type="primary",
                )
            with report_col_excel:
                st.download_button(
                    "تحميل تقرير Excel التفصيلي",
                    data=report_bytes,
                    file_name="تقرير_تحليل_نتائج_الرياضيات.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                    type="primary",
                )
        except Exception as pdf_error:
            st.error("تعذر إنشاء تقرير PDF في هذه المحاولة. تقرير Excel يظل متاحًا.")
            st.caption(f"تفاصيل فنية: {type(pdf_error).__name__}: {pdf_error}")
            st.download_button(
                "تحميل تقرير Excel التفصيلي",
                data=report_bytes,
                file_name="تقرير_تحليل_نتائج_الرياضيات.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                type="primary",
            )

    except ValueError as error:
        st.error(str(error))
else:
    st.info("ابدأ باختيار طريقة إدخال النتائج: الصق درجات نور، أو ارفع ملف Excel/CSV، أو جرّب البيانات التجريبية. ستظهر الرسوم والتحليلات وأزرار تنزيل Excel وPDF بعد اكتمال التحليل.")

with st.expander("طريقة تجهيز الملف قبل الرفع — اضغط للعرض", expanded=True):
    st.markdown(
        """
        جهّز ملف Excel أو CSV بصف عناوين واحد، واستخدم الأعمدة الثلاثة التالية بالضبط:

        | الطالب | المهارة | الدرجة |
        |---|---|---:|
        | طالب 1 | الجمع | 85 |
        | طالب 1 | الطرح | 70 |
        | طالب 2 | الجمع | 55 |

        **يمكن أيضًا استخدام أسماء الأعمدة الإنجليزية:** student وskill وscore.\n\n        **مهم:** أدخل درجة كل طالب في كل مهارة في صف مستقل. يجب أن تكون الدرجة رقمًا من 0 إلى 100.
        في الاختبار البعدي استخدم رموز الطلاب وأسماء المهارات نفسها حتى تتم المقارنة بدقة.
        استخدم رمزًا للطالب بدل اسمه الكامل حفاظًا على الخصوصية.
        """
    )
    template = pd.DataFrame({
        "الطالب": ["طالب 1", "طالب 1", "طالب 2"],
        "المهارة": ["الجمع", "الطرح", "الجمع"],
        "الدرجة": [85, 70, 55],
    })
    st.download_button(
        "تحميل قالب Excel/CSV لإدخال النتائج",
        data=template.to_csv(index=False).encode("utf-8-sig"),
        file_name="قالب_نتائج_الطلاب.csv",
        mime="text/csv",
    )
