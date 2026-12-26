import streamlit as st
import pandas as pd
import plotly.express as px
from io import BytesIO
from treatment_plans import build_intervention_plan
import nor_import
from curriculum_catalog import (CURRICULUM_VERSION, CURRICULUM_SOURCE, get_grades, get_grade_names, get_terms, get_units, build_curriculum_plan)
from curriculum_sources import SOURCES, VERIFIED_CATALOG_COVERAGE, CURRICULUM_YEAR
from assessment_builder import validate_question_blueprint, blueprint_summary, build_response_template
from response_analysis import build_student_response_template, analyze_question_responses, build_intervention_reports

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
            "rows_without_skill": 0,
            "invalid_scores": 0,
            "blank_scores": 0,
            "skipped_records": 0,
            "detected_columns": list(parsed.columns),
            "excluded_columns": [],
            "has_warnings": False,
        }

from math_analytics import (
    validate_data,
    calculate_summary,
    skill_analysis,
    student_analysis,
    compare_assessments,
)

st.set_page_config(page_title="منصة تحليل نتائج الرياضيات", page_icon="📊", layout="wide")

# Keep all Plotly visuals on a light, readable canvas.
px.defaults.template = "plotly_white"

st.markdown("""
<style>
:root {
  color-scheme: light;
  --page: #F6F8FB;
  --surface: #FFFFFF;
  --surface-soft: #F0F4F8;
  --ink: #263445;
  --muted: #64748B;
  --navy: #23415F;
  --teal: #2F7C78;
  --gold: #C5A46D;
  --line: #DCE3EB;
}
html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"] {
  color-scheme: light !important;
  background: var(--page) !important;
  color: var(--ink) !important;
  font-family: "Noto Sans Arabic","Noto Naskh Arabic","Segoe UI",Tahoma,Arial,sans-serif !important;
}
[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stMain"] { background: var(--page) !important; }
[data-testid="stMainBlockContainer"] { padding-top: 2rem; padding-bottom: 3rem; }
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"],
[data-testid="stCaptionContainer"], [data-testid="stAlert"],
[data-testid="stExpander"] summary, [data-testid="stMetricLabel"],
[data-testid="stMetricValue"], [data-testid="stFileUploader"],
[data-testid="stRadio"], [data-testid="stSelectbox"],
[data-testid="stSlider"], [data-testid="stNumberInput"],
[data-testid="stTextInput"], [data-testid="stTextArea"] {
  direction: rtl; text-align: right; unicode-bidi: plaintext;
}
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stWidgetLabel"] p {
  color: var(--ink) !important; font-size: 1.04rem !important; line-height: 1.85 !important;
}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {
  color: var(--muted) !important; font-size: .93rem !important; opacity: 1 !important;
}
[data-testid="stTitle"] h1 {
  color: var(--navy) !important; font-size: 2.05rem !important; font-weight: 800 !important;
}
[data-testid="stSubheader"] h2, [data-testid="stSubheader"] h3, h2, h3 {
  color: var(--navy) !important; font-size: 1.32rem !important; font-weight: 750 !important;
}
/* Light, calm cards — not dark blocks */
[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--surface) !important;
  border: 1px solid var(--line) !important;
  border-radius: 14px !important;
  box-shadow: 0 2px 10px rgba(35,65,95,.045) !important;
}
[data-testid="stVerticalBlockBorderWrapper"] p,
[data-testid="stVerticalBlockBorderWrapper"] li,
[data-testid="stVerticalBlockBorderWrapper"] label {
  color: var(--ink) !important;
}
[data-testid="stMetric"] {
  background: #FFFFFF !important;
  border: 1px solid #DFE6ED !important;
  border-top: 3px solid var(--teal) !important;
  border-radius: 13px !important;
  padding: 14px 16px !important;
  box-shadow: 0 2px 8px rgba(35,65,95,.04) !important;
}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {
  color: #607184 !important; font-weight: 650 !important; opacity: 1 !important;
}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {
  color: #29445F !important; font-weight: 800 !important;
}
[data-testid="stSidebar"] {
  background: #EEF3F7 !important;
  border-left: 1px solid var(--line) !important;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] * {
  color: var(--ink) !important;
}
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
  background: #FFFFFF !important; color: #263445 !important;
  border: 1px solid #C9D4DF !important; border-radius: 9px !important;
}
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
  color: #8996A5 !important; opacity: 1 !important;
}
[data-testid="stRadio"] label, [data-testid="stCheckbox"] label {
  color: #3E5063 !important; font-weight: 600 !important;
}
[data-testid="stAlert"] {
  background: #F1F6F8 !important; color: #34495E !important;
  border: 1px solid #D7E4E8 !important; border-radius: 12px !important;
}
[data-testid="stExpander"] {
  background: #FFFFFF !important; border: 1px solid var(--line) !important;
  border-radius: 12px !important;
}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * {
  color: #35516C !important; font-weight: 700 !important;
}
[data-testid="stTabs"] button, [data-testid="stTabs"] button * {
  color: #64748B !important; font-weight: 650 !important;
}
[data-testid="stTabs"] button[aria-selected="true"] {
  color: var(--teal) !important; border-bottom: 3px solid var(--teal) !important;
}
[data-testid="stDataFrame"] {
  background: #FFFFFF !important; border: 1px solid var(--line) !important;
  border-radius: 10px !important;
}
[data-testid="stFileUploader"] section {
  background: #FFFFFF !important; border: 1px dashed #B9C8D6 !important;
  border-radius: 12px !important;
}
.stButton button, .stDownloadButton button {
  border-radius: 10px !important; min-height: 2.8rem !important;
  font-weight: 700 !important; font-size: .98rem !important;
  box-shadow: none !important;
}
.stButton button[kind="primary"], .stDownloadButton button {
  background: var(--teal) !important; color: #FFFFFF !important;
  border: 1px solid var(--teal) !important;
}
.stButton button[kind="secondary"] {
  background: #FFFFFF !important; color: #35516C !important;
  border: 1px solid #C7D2DD !important;
}
.stButton button:hover, .stDownloadButton button:hover {
  filter: brightness(.96); border-color: var(--gold) !important;
}
hr { border-color: var(--line) !important; }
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




def build_question_analysis_one_page_pdf(report, intervention_reports, threshold, assessment_name):
    """Create a concise, print-ready one-page diagnostic report for question-level analysis."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_RIGHT, TA_CENTER
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
    from datetime import datetime

    font_name = load_arabic_pdf_font()
    output = BytesIO()
    page_width, page_height = landscape(A4)
    navy = colors.HexColor("#23415F")
    teal = colors.HexColor("#2F7C78")
    pale = colors.HexColor("#F1F5F8")
    line = colors.HexColor("#DCE3EB")
    ink = colors.HexColor("#263445")
    muted = colors.HexColor("#64748B")

    doc = SimpleDocTemplate(
        output, pagesize=landscape(A4), rightMargin=10*mm, leftMargin=10*mm,
        topMargin=8*mm, bottomMargin=8*mm, title="التقرير التشخيصي المختصر",
        author="منصة تحليل نتائج الرياضيات",
    )
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("OnePageTitle", parent=base["Title"], fontName=font_name,
            fontSize=18, leading=22, alignment=TA_CENTER, textColor=navy, spaceAfter=2),
        "sub": ParagraphStyle("OnePageSub", parent=base["Normal"], fontName=font_name,
            fontSize=8.5, leading=11, alignment=TA_CENTER, textColor=muted, spaceAfter=5),
        "head": ParagraphStyle("OnePageHead", parent=base["Heading2"], fontName=font_name,
            fontSize=10, leading=12, alignment=TA_RIGHT, textColor=navy, spaceBefore=4, spaceAfter=3),
        "cell": ParagraphStyle("OnePageCell", parent=base["Normal"], fontName=font_name,
            fontSize=7.7, leading=9.5, alignment=TA_RIGHT, textColor=ink),
        "small": ParagraphStyle("OnePageSmall", parent=base["Normal"], fontName=font_name,
            fontSize=7, leading=8.5, alignment=TA_RIGHT, textColor=muted),
        "white": ParagraphStyle("OnePageWhite", parent=base["Normal"], fontName=font_name,
            fontSize=7.5, leading=9, alignment=TA_RIGHT, textColor=colors.white),
    }

    def para(value, style="cell"):
        return Paragraph(_pdf_rtl(value), styles[style])

    def make_table(rows, widths, header=True):
        table = Table(rows, colWidths=widths, repeatRows=1 if header else 0, hAlign="RIGHT")
        commands = [
            ("GRID", (0, 0), (-1, -1), 0.35, line),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]
        if header:
            commands += [("BACKGROUND", (0, 0), (-1, 0), navy),
                         ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]
        if len(rows) > 1:
            commands.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, pale]))
        table.setStyle(TableStyle(commands))
        return table

    skills = report.get("skills", pd.DataFrame()).copy()
    students = report.get("students", pd.DataFrame()).copy()
    questions = report.get("questions", pd.DataFrame()).copy()
    plans = intervention_reports.get("skills", pd.DataFrame()).copy()
    individual = intervention_reports.get("individual", pd.DataFrame()).copy()
    average = float(students["average_score"].mean()) if not students.empty else 0.0
    mastered = int((skills["average_score"] >= threshold).sum()) if not skills.empty else 0
    needs_support = int((skills["average_score"] < threshold).sum()) if not skills.empty else 0
    today = datetime.now().strftime("%Y-%m-%d")

    story = [
        para("التقرير التشخيصي المختصر لنتائج الرياضيات", "title"),
        para(f"{assessment_name or 'اختبار رياضيات'}  |  تاريخ التقرير: {today}  |  حد الإتقان المعتمد: {threshold}%", "sub"),
    ]
    meta = [[para("عدد الطلاب"), para(str(report.get("students_count", 0))),
             para("عدد الأسئلة"), para(str(len(questions))),
             para("متوسط الأداء"), para(f"{average:.1f}%"),
             para("السجلات المرصودة"), para(str(report.get("answered_records", 0)))]]
    meta_table = Table(meta, colWidths=[22*mm, 17*mm, 22*mm, 17*mm, 22*mm, 17*mm, 27*mm, 20*mm])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), pale), ("GRID",(0,0),(-1,-1),0.4,line),
        ("FONTNAME",(0,0),(-1,-1),font_name), ("FONTSIZE",(0,0),(-1,-1),8),
        ("ALIGN",(0,0),(-1,-1),"CENTER"), ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("TOPPADDING",(0,0),(-1,-1),5), ("BOTTOMPADDING",(0,0),(-1,-1),5),
    ]))
    story += [meta_table, para("أولًا: مستوى إتقان المهارات", "head")]

    skill_rows = [[para("المهارة","white"), para("متوسط الأداء","white"),
                   para("عدد الأسئلة","white"), para("الحالة","white")]]
    for _, row in skills.head(8).iterrows():
        status = "متقنة" if float(row["average_score"]) >= threshold else "تحتاج إلى دعم"
        skill_rows.append([para(row["skill"]), para(f'{float(row["average_score"]):.1f}%'),
                           para(str(row.get("question_count", "—"))), para(status)])
    if len(skill_rows) == 1:
        skill_rows.append([para("لا توجد بيانات"), para("—"), para("—"), para("—")])
    story.append(make_table(skill_rows, [65*mm, 35*mm, 35*mm, 45*mm]))

    story.append(para("ثانيًا: أولويات التدخل العلاجي", "head"))
    if plans.empty:
        story.append(para("لا توجد مهارات دون حد الإتقان؛ يوصى بأنشطة إثرائية ومتابعة دورية.", "cell"))
    else:
        plan_rows = [[para("المهارة","white"), para("الدرجة الحالية","white"),
                      para("الإجراء العلاجي المقترح","white"), para("المدة","white")]]
        for _, row in plans.head(6).iterrows():
            action = row.get("النشاط المقترح", row.get("الإجراء التعليمي", "تدريب متدرج مع تغذية راجعة"))
            duration = row.get("المدة", "أسبوع")
            plan_rows.append([para(row.get("المهارة المستهدفة", "—")),
                              para(f'{float(row.get("الدرجة الحالية", 0)):.1f}%'),
                              para(str(action)), para(str(duration))])
        story.append(make_table(plan_rows, [38*mm, 27*mm, 125*mm, 30*mm]))

    story.append(para("ثالثًا: متابعة الطلاب", "head"))
    student_rows = [[para("رمز الطالب","white"), para("متوسط الأداء","white"), para("الحالة","white")]]
    for _, row in students.head(8).iterrows():
        student_rows.append([para(row["student"]), para(f'{float(row["average_score"]):.1f}%'),
                             para(row.get("status", "—"))])
    if len(student_rows) == 1:
        student_rows.append([para("لا توجد بيانات"), para("—"), para("—")])
    story.append(make_table(student_rows, [70*mm, 45*mm, 55*mm]))

    individual_count = len(individual)
    story += [
        Spacer(1, 3),
        para(f"ملخص القرار: {needs_support} مهارة تحتاج إلى دعم، و{mastered} مهارة متقنة، و{individual_count} حالة علاج فردي مرصودة.", "small"),
        para("ملاحظة تربوية: النتائج مؤشرات مبنية على درجات الأسئلة، ولا تحدد سبب الخطأ وحدها. راجع إجابات الطلاب قبل اعتماد التدخل.", "small"),
    ]

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(line)
        canvas.line(10*mm, 6*mm, page_width-10*mm, 6*mm)
        canvas.setFont(font_name, 6.5)
        canvas.setFillColor(muted)
        canvas.drawCentredString(page_width/2, 3.5*mm, _pdf_rtl("منصة تحليل نتائج الرياضيات · تقرير مختصر للاستخدام التعليمي"))
        canvas.restoreState()

    doc.build(story, onFirstPage=footer)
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



def render_section_intro(kicker, title, description):
    st.markdown(
        f"""
        <div style="direction:rtl;text-align:right;margin:22px 0 12px">
          <div style="color:#2F7C78;font-size:.82rem;font-weight:800;letter-spacing:.04em">{kicker}</div>
          <div style="color:#23415F;font-size:1.55rem;font-weight:850;margin:3px 0 5px">{title}</div>
          <div style="color:#64748B;font-size:.98rem;line-height:1.8">{description}</div>
        </div>
        """, unsafe_allow_html=True
    )


def render_plan_card(plan, index, individual=False):
    with st.container(border=True):
        top = st.columns([1, 4, 2])
        top[0].markdown(
            f'<div style="background:#EEF4F6;color:#2F7C78;border-radius:10px;padding:9px;text-align:center;font-weight:800">خطة {index:02d}</div>',
            unsafe_allow_html=True,
        )
        title = f'{plan.get("المهارة المستهدفة", plan.get("المهارة", "المهارة"))}'
        if individual:
            title = f'{plan.get("رمز الطالب", "طالب")} · {title}'
        top[1].markdown(f"**{title}**")
        top[2].metric("الدرجة الحالية", f'{float(plan.get("الدرجة الحالية", plan.get("متوسط الدرجة", 0))):.1f}%')
        st.markdown(
            f'<div style="background:#F5F8FA;border-right:4px solid #C5A46D;padding:12px 15px;border-radius:9px;direction:rtl;text-align:right;margin:8px 0 12px"><b style="color:#23415F">الهدف العلاجي</b><div style="color:#34465A;line-height:1.8;margin-top:4px">{plan.get("الهدف العلاجي","—")}</div></div>',
            unsafe_allow_html=True,
        )
        a, b = st.columns(2)
        with a:
            st.markdown("**الإجراء التعليمي**")
            st.write(plan.get("الإجراء التعليمي", "—"))
            st.markdown("**النشاط التطبيقي**")
            st.write(plan.get("النشاط المقترح", "—"))
            st.markdown("**الأدوات والموارد**")
            st.write(plan.get("الأدوات والموارد", "—"))
        with b:
            st.markdown("**آلية التنفيذ**")
            st.write(f'**{plan.get("مستوى التدخل","—")}** · {plan.get("التجميع المناسب","—")}')
            st.write(f'المدة: {plan.get("المدة","—")} | الوتيرة: {plan.get("وتيرة التنفيذ","—")}')
            st.markdown("**قياس التقدم**")
            st.write(plan.get("أداة قياس التقدم", "—"))
            st.markdown("**معيار النجاح**")
            st.write(plan.get("معيار النجاح", "—"))
        with st.expander("إرشادات المتابعة وملاحظات المعلم"):
            st.write(plan.get("متابعة منزلية اختيارية", "—"))
            st.caption(plan.get("ملاحظة للمعلم", "خطة مقترحة قابلة للتعديل وفق أداء المتعلم."))


def render_professional_table(frame, score_columns=(), height=420):
    if frame is None or frame.empty:
        st.info("لا توجد بيانات لعرضها.")
        return
    styled = frame.style.format({col: "{:.1f}%" for col in score_columns if col in frame.columns})
    st.dataframe(styled, use_container_width=True, hide_index=True, height=height)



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
    source = st.radio("اختر مسار العمل", ["نسخ ولصق من نور", "رفع Excel أو CSV للتحليل", "بيانات تجريبية للتجربة", "إعداد نموذج اختبار وربط الأسئلة بالمهارات", "رصد إجابات الطلاب وتحليل المهارات", "إنشاء خطة علاجية من المنهج"], help="حلل نتائج نور، أو صمم نموذج اختبار مرتبطًا بالمهارات، أو أنشئ خطة علاجية من المنهج.")
    st.divider()
    st.subheader("٢. بيانات التقرير")
    school_name = st.text_input("اسم المدرسة (اختياري)", placeholder="مثال: مدرسة ...")
    teacher_name = st.text_input("اسم المعلم أو المعلمة (اختياري)", placeholder="اكتب الاسم")
    class_name = st.text_input("الصف والفصل (اختياري)", placeholder="مثال: الثالث الابتدائي - أ")

data = None
if source == "إعداد نموذج اختبار وربط الأسئلة بالمهارات":
    render_section_intro(
        "ASSESSMENT DESIGN · المرحلة الأولى",
        "إعداد نموذج الاختبار وربط الأسئلة بالمهارات",
        "عرّف أسئلة الاختبار وحدد المهارة أو المهارات التي يقيسها كل سؤال. هذه المرحلة تجهز خريطة الاختبار فقط؛ لن تُجمع إجابات الطلاب هنا."
    )
    st.info("استخدم رموزًا داخلية عند الحاجة، ولا تضع أسماء الطلاب أو درجاتهم في نموذج التصميم. لا تُرفع بيانات طلاب إلى مستودع GitHub.")
    assessment_name = st.text_input("اسم الاختبار", value="الاختبار الشهري الأول", key="blueprint_assessment_name")
    question_count = st.number_input(
        "عدد أسئلة الاختبار", min_value=1, max_value=60, value=10, step=1,
        help="يمكنك زيادة العدد أو تقليله، ثم تعبئة بيانات كل سؤال."
    )
    st.markdown("### خريطة الأسئلة")
    st.caption("اكتب رقم السؤال أو وصفًا مختصرًا له، وحدد درجته العظمى، ثم اربطه بمهارة واحدة أو أكثر. افصل المهارات بالفاصلة العربية (،) أو الفاصلة المنقوطة (؛).")
    question_rows = []
    for question_index in range(int(question_count)):
        with st.container(border=True):
            st.markdown(f"**السؤال {question_index + 1}**")
            q1, q2 = st.columns([1, 3])
            with q1:
                question_label = st.text_input(
                    "رقم / وصف السؤال", value=f"السؤال {question_index + 1}",
                    key=f"blueprint_question_label_{question_index}"
                )
                max_points = st.number_input(
                    "الدرجة العظمى", min_value=0.0, value=1.0, step=0.5,
                    key=f"blueprint_question_score_{question_index}"
                )
            with q2:
                skill_tags = st.text_input(
                    "المهارات التي يقيسها السؤال",
                    placeholder="مثال: الجمع؛ القيمة المنزلية",
                    key=f"blueprint_question_skills_{question_index}"
                )
            question_rows.append({
                "السؤال": question_label,
                "الدرجة العظمى": max_points,
                "المهارات": skill_tags,
            })

    if st.button("حفظ خريطة الاختبار ومعاينتها", type="primary", use_container_width=True):
        try:
            blueprint = validate_question_blueprint(pd.DataFrame(question_rows))
            st.session_state["assessment_blueprint"] = blueprint
            st.session_state["assessment_blueprint_name"] = assessment_name.strip() or "اختبار رياضيات"
        except ValueError as error:
            st.session_state.pop("assessment_blueprint", None)
            st.session_state.pop("assessment_blueprint_name", None)
            st.error(str(error))

    saved_blueprint = st.session_state.get("assessment_blueprint")
    if saved_blueprint is not None:
        try:
            blueprint = validate_question_blueprint(saved_blueprint)
            details = blueprint_summary(blueprint)
            st.divider()
            st.markdown(f"### معاينة: {st.session_state.get('assessment_blueprint_name', 'اختبار رياضيات')}")
            k1, k2, k3 = st.columns(3)
            k1.metric("عدد الأسئلة", details["question_count"])
            k2.metric("الدرجة الكلية", f"{details['total_score']:g}")
            k3.metric("المهارات المستهدفة", details["skill_count"])
            st.dataframe(blueprint.rename(columns={
                "question": "السؤال", "max_score": "الدرجة العظمى", "skills": "المهارات"
            }), use_container_width=True, hide_index=True)
            st.markdown("**المهارات التي يغطيها الاختبار**")
            st.write(" · ".join(details["skills"]))
            st.download_button(
                "تنزيل خريطة الاختبار · Excel",
                data=blueprint.rename(columns={
                    "question": "السؤال", "max_score": "الدرجة العظمى", "skills": "المهارات"
                }).to_csv(index=False).encode("utf-8-sig"),
                file_name="خريطة_الاختبار_والأسئلة.csv",
                mime="text/csv",
                use_container_width=True,
            )
            response_template = build_response_template(blueprint)
            st.download_button(
                "تنزيل قالب رصد الإجابات الفارغ",
                data=response_template.to_csv(index=False).encode("utf-8-sig"),
                file_name="قالب_رصد_إجابات_الاختبار.csv",
                mime="text/csv",
                use_container_width=True,
            )
            st.caption("القالب فارغ ولا يحتوي على أسماء أو درجات طلاب. في المرحلة التالية سنبني طريقة إدخال نتائج كل سؤال وتحليلها، مع مراعاة الخصوصية.")
        except ValueError as error:
            st.error(f"تعذر عرض خريطة الاختبار المحفوظة: {error}")

if source == "رصد إجابات الطلاب وتحليل المهارات":
    render_section_intro(
        "QUESTION-LEVEL ANALYSIS · المرحلة الثانية",
        "رصد إجابات الطلاب وتحليل المهارات",
        "استورد خريطة الاختبار التي أعددتها، ثم أدخل درجة كل طالب في كل سؤال. ستحول المنصة النتائج إلى تحليل على مستوى السؤال والمهارة والطالب."
    )
    st.info("هذا المسار مخصص للمعلم بعد أداء الطلاب للاختبار المعتمد. لا يؤدي الطلاب الاختبار داخل المنصة، ولا تُرسل البيانات إلى مستودع GitHub.")
    saved_blueprint = st.session_state.get("assessment_blueprint")
    if saved_blueprint is None:
        st.warning("ابدأ أولًا من «إعداد نموذج اختبار وربط الأسئلة بالمهارات»، ثم احفظ خريطة الأسئلة والمهارات.")
    else:
        blueprint = validate_question_blueprint(saved_blueprint)
        st.success(f"الخريطة المحفوظة: {st.session_state.get('assessment_blueprint_name', 'اختبار رياضيات')} · {len(blueprint)} أسئلة · {blueprint['max_score'].sum():g} درجة")
        template = build_student_response_template(blueprint)
        st.download_button(
            "تنزيل قالب رصد الطلاب · Excel/CSV",
            data=template.to_csv(index=False).encode("utf-8-sig"),
            file_name="قالب_رصد_إجابات_الطلاب.csv",
            mime="text/csv",
            use_container_width=True,
        )
        st.caption("اكتب رمزًا غير كاشف لهوية الطالب في العمود الأول، ثم أدخل الدرجة المحصلة لكل سؤال. اترك الخانة فارغة إذا لم تتوفر إجابة أو رصد للسؤال.")
        entry_tab, upload_tab = st.tabs(["إدخال مباشر أو لصق من Excel", "رفع ملف Excel أو CSV"])
        response_frame = None
        with entry_tab:
            edited_responses = st.data_editor(
                template, num_rows="dynamic", use_container_width=True, hide_index=True,
                key="question_response_editor",
                column_config={"رمز الطالب": st.column_config.TextColumn("رمز الطالب", required=True)},
            )
            if st.button("تحليل الإجابات المدخلة", type="primary", key="analyze_direct_responses"):
                response_frame = edited_responses.copy()
        with upload_tab:
            response_file = st.file_uploader(
                "ارفع ملف الرصد بعد تعبئته", type=["csv", "xlsx"], key="question_response_upload"
            )
            if response_file is not None:
                try:
                    uploaded_responses = read_assessment(response_file)
                    st.dataframe(uploaded_responses.head(8), use_container_width=True, hide_index=True)
                    if st.button("تحليل الملف المرفوع", type="primary", key="analyze_uploaded_responses"):
                        response_frame = uploaded_responses.copy()
                except Exception as error:
                    st.error(f"تعذر قراءة الملف: {error}")
        if response_frame is not None:
            try:
                report = analyze_question_responses(response_frame, blueprint, proficiency_threshold=threshold)
                st.session_state["question_response_report"] = report
            except ValueError as error:
                st.error(str(error))
        report = st.session_state.get("question_response_report")
        if report is not None:
            st.divider()
            intervention_reports = build_intervention_reports(report, threshold)
            average_performance = report["students"]["average_score"].mean()
            st.markdown("### ملخص النتائج")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("عدد الطلاب", report["students_count"])
            m2.metric("عدد الأسئلة", len(report["questions"]))
            m3.metric("متوسط الأداء", f"{average_performance:.1f}%")
            m4.metric("مهارات تحتاج دعمًا", int((report["skills"]["average_score"] < threshold).sum()))

            try:
                one_page_pdf = build_question_analysis_one_page_pdf(
                    report, intervention_reports, threshold,
                    st.session_state.get("assessment_blueprint_name", "اختبار رياضيات"),
                )
                st.download_button(
                    "تحميل التقرير التشخيصي المختصر · PDF صفحة واحدة",
                    data=one_page_pdf,
                    file_name="التقرير_التشخيصي_المختصر.pdf",
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True,
                )
            except Exception as pdf_error:
                st.error("تعذر إنشاء التقرير المختصر PDF. يمكنك تنزيل ملف Excel التفصيلي أدناه.")
                st.caption(f"تفاصيل فنية: {type(pdf_error).__name__}")

            with st.expander("تفاصيل تحليل المهارات والأسئلة", expanded=False):
                st.caption("إذا ارتبط السؤال بأكثر من مهارة، تُحتسب نسبة أداء السؤال لكل مهارة مرتبطة به؛ لذلك تظل نتيجة المهارة تقديرًا مشتركًا وليست تشخيصًا فرعيًا دقيقًا.")
                st.markdown("**تحليل المهارات**")
                render_professional_table(report["skills"], score_columns=("average_score",))
                st.markdown("**تحليل الأسئلة**")
                render_professional_table(report["questions"], score_columns=("average_score",))

            with st.expander("تفاصيل أداء الطلاب", expanded=False):
                render_professional_table(report["students"], score_columns=("average_score",))

            with st.expander("الخطط العلاجية المقترحة", expanded=False):
                st.caption("راجع المقترحات وعدّلها وفق إجابات الطلاب الفعلية قبل التنفيذ.")
                if intervention_reports["skills"].empty:
                    st.success("لا توجد مهارات دون حد الإتقان المحدد في النتائج المرصودة.")
                else:
                    st.markdown("**الخطة العلاجية على مستوى المهارة**")
                    for plan_index, plan in intervention_reports["skills"].iterrows():
                        render_plan_card(plan.to_dict(), int(plan_index) + 1)
                if intervention_reports["individual"].empty:
                    st.info("لا توجد حالات فردية دون حد الإتقان في المهارات المرصودة.")
                else:
                    st.markdown("**الخطط العلاجية الفردية حسب المهارة**")
                    for plan_index, plan in intervention_reports["individual"].iterrows():
                        render_plan_card(plan.to_dict(), int(plan_index) + 1, individual=True)

            export = BytesIO()
            with pd.ExcelWriter(export, engine="openpyxl") as writer:
                report["skills"].to_excel(writer, sheet_name="تحليل المهارات", index=False)
                report["questions"].to_excel(writer, sheet_name="تحليل الأسئلة", index=False)
                report["students"].to_excel(writer, sheet_name="أداء الطلاب", index=False)
                if not intervention_reports["skills"].empty:
                    intervention_reports["skills"].to_excel(writer, sheet_name="علاج المهارات", index=False)
                if not intervention_reports["individual"].empty:
                    intervention_reports["individual"].to_excel(writer, sheet_name="العلاج الفردي", index=False)
            export.seek(0)
            st.download_button(
                "تنزيل تقرير التحليل الكامل · Excel", data=export.getvalue(),
                file_name="تقرير_تحليل_الأسئلة_والمهارات.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
            st.caption("تنبيه: التحليل يعتمد على الدرجات التي يرصدها المعلم، ولا يستنتج سبب الخطأ وحده. الأسئلة متعددة المهارات تعطي مؤشرًا مشتركًا، والأدق تصميمها إلى فقرات فرعية عند الحاجة.")

if source == "إنشاء خطة علاجية من المنهج":
    st.markdown("## مكتبة المنهج والخطط العلاجية")
    st.markdown("اختر نطاق المنهج والاختبار، ثم حدد الموضوعات التي تريد تحسينها.")
    st.info(f"إصدار الفهرسة: {CURRICULUM_YEAR}. لا تُعرض أي وحدة على أنها مكتملة إلا بعد مطابقتها مع فهرس الكتاب الرسمي وطبعة المقرر.")
    with st.expander("مكتبة الكتب والمصادر المرجعية لجميع الصفوف", expanded=True):
        st.markdown("روابط مرجعية للوصول إلى كتب الرياضيات وأجزائها وفهارس الوحدات والدروس. تُستخدم هذه المصادر للتحقق من المحتوى قبل اعتماده داخل الخطط.")
        for source_item in SOURCES:
            st.markdown(f"**[{source_item['name']}]({source_item['url']})** · {source_item['type']}")
            st.caption(f"{source_item['coverage']} — {source_item['notes']}")
        st.caption("تنبيه: توفر فهرس عام لا يعني أن جميع صفوف الرياضيات وفصولها أُدرجت بعد داخل المنصة؛ حالة التغطية تظهر بوضوح حتى لا يعتمد المعلم على محتوى ناقص.")
    with st.expander("حالة توثيق المحتوى داخل المنصة"):
        for item in VERIFIED_CATALOG_COVERAGE:
            st.write(f"• {item['stage']} — {item['grade']} — {item['term']} — {item['edition']} — {item['status']}")
            st.markdown(f"[فتح فهرس الكتاب المصدر]({item['source_url']})")
    p1, p2, p3 = st.columns(3)
    with p1:
        stage = st.selectbox("المرحلة الدراسية", get_grades())
    with p2:
        grade = st.selectbox("الصف", get_grade_names(stage))
    with p3:
        term = st.selectbox("الفصل الدراسي", get_terms(stage, grade))
    units = get_units(stage, grade, term)
    period = st.selectbox("نوع الاختبار", ["اختبار الفترة الأولى", "اختبار الفترة الثانية", "اختبار نهاية الفصل", "اختبار تشخيصي", "خطة دعم عامة"])
    st.caption("اختيار نوع الاختبار ينظم عنوان الخطة فقط؛ المعلم يحدد الدروس التي دخلت فعليًا في الاختبار وفق توزيع مدرسته.")
    unit_names = [u["unit"] for u in units]
    chosen_units = st.multiselect("الوحدات", unit_names, default=unit_names[:2] if period == "اختبار الفترة الأولى" else unit_names)
    available_topics = [topic for unit in units if unit["unit"] in chosen_units for topic in unit["topics"]]
    topic_names = [topic["name"] for topic in available_topics]
    chosen_topics = st.multiselect("الموضوعات التي تحتاج إلى تحسين", topic_names, placeholder="اختر موضوعًا أو أكثر")
    q1, q2, q3 = st.columns(3)
    with q1:
        target = st.slider("مستوى الإتقان المستهدف", 50, 100, 80, 5)
    with q2:
        duration = st.selectbox("مدة الخطة", [3, 5, 7, 10], index=1, format_func=lambda x: f"{x} أيام تعليمية")
    with q3:
        group = st.selectbox("الفئة المستهدفة", ["طالب واحد", "مجموعة صغيرة", "مجموعة علاجية", "الفصل كاملًا"], index=1)
    student_label = st.text_input("اسم الطالب أو رمز المجموعة (اختياري)", placeholder="مثال: مجموعة الدعم 1")
    if st.button("إنشاء الخطط العلاجية", type="primary", use_container_width=True):
        if not chosen_topics:
            st.warning("اختر موضوعًا واحدًا على الأقل لبناء الخطة.")
        else:
            st.session_state["curriculum_plans"] = [
                build_curriculum_plan(topic, teacher_threshold=target, duration_days=duration, group_size=group)
                for topic in available_topics if topic["name"] in chosen_topics
            ]
            st.session_state["curriculum_meta"] = {
                "stage": stage, "grade": grade, "term": term, "period": period,
                "student_label": student_label, "target": target,
            }
    plans = st.session_state.get("curriculum_plans", [])
    meta = st.session_state.get("curriculum_meta", {})
    if plans:
        st.divider()
        st.markdown("### الخطط العلاجية الجاهزة")
        st.caption(f'{meta.get("stage","")} · {meta.get("grade","")} · رياضيات · {meta.get("term","")} · {meta.get("period","")}')
        if meta.get("student_label"):
            st.caption(f'الفئة: {meta["student_label"]}')
        st.caption("راجع الخطة وعدّلها وفق استجابات الطلاب؛ مؤشرات التعثر احتمالات للفحص وليست حكمًا مؤكدًا على سبب الخطأ.")
        for idx, plan in enumerate(plans, 1):
            with st.container(border=True):
                st.markdown(f"#### {idx:02d} · {plan['الموضوع']}")
                st.caption(plan["الوحدة"])
                st.markdown(f"**الهدف التعليمي**  \n{plan['الهدف التعليمي']}")
                a, b = st.columns(2)
                with a:
                    st.markdown("**المتطلبات السابقة**")
                    for item in plan["المتطلبات السابقة"]:
                        st.write("• " + item)
                    st.markdown("**مؤشرات التعثر المحتملة**")
                    for item in plan["مؤشرات التعثر المحتملة"]:
                        st.write("• " + item)
                    st.markdown("**الأنشطة العلاجية**")
                    for item in plan["الأنشطة العلاجية"]:
                        st.write("• " + item)
                with b:
                    st.markdown("**مسار التنفيذ**")
                    for step, detail in plan["خطوات التنفيذ"]:
                        st.markdown(f"**{step}**")
                        st.write(detail)
                    st.markdown("**التقويم ومعيار الإتقان**")
                    st.write(plan["أداة التقويم"])
                    st.success(plan["معيار الإتقان"])
                    st.caption(f'{plan["المدة المقترحة"]} · {plan["تنظيم المجموعة"]}')
                st.info(plan["ملاحظة"])
        export_rows = []
        for plan in plans:
            row = {"المرحلة": meta.get("stage"), "الصف": meta.get("grade"),
                   "المادة": "الرياضيات", "الفصل": meta.get("term"),
                   "نوع الاختبار": meta.get("period")}
            for key, value in plan.items():
                if isinstance(value, list):
                    value = "؛ ".join(value)
                elif key == "خطوات التنفيذ":
                    value = " | ".join(f"{a}: {b}" for a, b in value)
                row[key] = value
            export_rows.append(row)
        export_df = pd.DataFrame(export_rows)
        st.download_button("تنزيل الخطط العلاجية", data=export_df.to_csv(index=False).encode("utf-8-sig"),
                           file_name="خطط_علاجية_من_المنهج.csv", mime="text/csv", use_container_width=True)
    st.caption("مصدر فهرس الموضوعات: " + CURRICULUM_SOURCE)
elif source == "بيانات تجريبية للتجربة":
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
    if st.button("فحص الدرجات الملصقة", type="primary", use_container_width=True):
        try:
            parsed, import_report = parse_nor_paste_with_report(
                pasted_table, default_skill=default_skill, max_score=max_score
            )
            st.session_state["noor_import_candidate"] = parsed
            st.session_state["noor_import_report"] = import_report
            st.session_state["noor_import_approved"] = False
        except ValueError as exc:
            st.session_state.pop("noor_import_candidate", None)
            st.session_state.pop("noor_import_report", None)
            st.session_state.pop("noor_import_approved", None)
            st.error(str(exc))

    candidate = st.session_state.get("noor_import_candidate")
    import_report = st.session_state.get("noor_import_report")
    if candidate is not None and import_report is not None:
        st.markdown("#### نتيجة فحص الاستيراد")
        # Normalize audit fields so the UI remains compatible with cached/older parser results.
        audit = {
            "source_rows": import_report.get("source_rows", len(candidate)),
            "students_with_names": import_report.get("students_with_names", candidate["student"].nunique()),
            "valid_records": import_report.get("valid_records", len(candidate)),
            "skipped_records": import_report.get("skipped_records", 0),
            "detected_columns": import_report.get("detected_columns", list(candidate.columns)),
            "excluded_columns": import_report.get("excluded_columns", []),
            "has_warnings": import_report.get("has_warnings", False),
            "blank_scores": import_report.get("blank_scores", 0),
            "invalid_scores": import_report.get("invalid_scores", 0),
            "rows_without_student": import_report.get("rows_without_student", 0),
            "rows_without_skill": import_report.get("rows_without_skill", 0),
        }
        audit_cols = st.columns(4)
        audit_cols[0].metric("صفوف المصدر", audit["source_rows"])
        audit_cols[1].metric("الطلاب المتعرف عليهم", audit["students_with_names"])
        audit_cols[2].metric("السجلات الصالحة", audit["valid_records"])
        audit_cols[3].metric("السجلات المستبعدة", audit["skipped_records"])

        st.caption("الأعمدة التي تعرفت عليها المنصة: " + "، ".join(audit["detected_columns"]))
        if audit["has_warnings"]:
            st.warning(
                "توجد بيانات لم تدخل في التحليل. "
                f"خانات فارغة: {audit['blank_scores']}، "
                f"درجات غير رقمية: {audit['invalid_scores']}، "
                f"أسماء طلاب ناقصة: {audit['rows_without_student']}، "
                f"مهارات ناقصة: {audit['rows_without_skill']}. "
                "راجع المعاينة قبل الاعتماد."
            )
        else:
            st.success("الفحص الأولي مكتمل: جميع السجلات المستوردة اجتازت التحقق.")

        with st.expander("تفاصيل فحص البيانات والأعمدة المستبعدة"):
            st.write({
                "الأعمدة المكتشفة": audit["detected_columns"],
                "الأعمدة المستبعدة من التحليل": audit["excluded_columns"],
                "عدد السجلات المستبعدة": audit["skipped_records"],
            })

        st.caption("معاينة البيانات بعد توحيدها إلى: الطالب، المهارة، الدرجة من 100.")
        st.dataframe(candidate.head(30), use_container_width=True, hide_index=True)

        approve_col, clear_col = st.columns(2)
        with approve_col:
            if st.button("اعتماد البيانات وبدء التحليل", type="primary", use_container_width=True):
                st.session_state["noor_import_approved"] = True
        with clear_col:
            if st.button("إلغاء البيانات المستوردة", use_container_width=True):
                for key in ("noor_import_candidate", "noor_import_report", "noor_import_approved"):
                    st.session_state.pop(key, None)

        if st.session_state.get("noor_import_approved", False):
            data = candidate
            st.success("تم اعتماد البيانات. يجري عرض التحليل أدناه.")
        else:
            data = None
            st.info("لن يبدأ التحليل حتى تعتمد البيانات بعد مراجعة المعاينة.")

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
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                font={"color": "#34465A", "family": "Arial, sans-serif", "size": 13},
                yaxis={"categoryorder": "total ascending", "gridcolor": "#EEF2F6"},
                xaxis={"title": "متوسط الدرجة (%)", "gridcolor": "#E8EDF2", "zerolinecolor": "#DCE3EB"},
                yaxis_title="المهارة",
                coloraxis_colorbar_title="الدرجة",
                margin={"l": 12, "r": 12, "t": 24, "b": 24},
            )
            st.plotly_chart(chart, use_container_width=True)
        with right:
            st.subheader("نسبة الإتقان حسب المهارة")
            proficiency_chart = px.bar(
                chart_data, x="proficiency_rate", y="skill", orientation="h",
                range_x=[0, 100],
                labels={"skill": "المهارة", "proficiency_rate": "نسبة الإتقان"},
            )
            proficiency_chart.update_layout(
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                font={"color": "#34465A", "family": "Arial, sans-serif", "size": 13},
                xaxis={"title": "نسبة الإتقان (%)", "gridcolor": "#E8EDF2", "zerolinecolor": "#DCE3EB"},
                yaxis={"title": "المهارة", "gridcolor": "#EEF2F6"},
                margin={"l": 12, "r": 12, "t": 24, "b": 24},
            )
            st.plotly_chart(proficiency_chart, use_container_width=True)

        treatment = pd.DataFrame()
        individual_df = pd.DataFrame()
        comparison_display = None

        weak_skills = skills[skills["average_score"] < threshold].copy()
        render_section_intro("01 · INTERVENTION", "الخطة العلاجية للمهارات",
            "خطة صفية منظمة تبدأ بأولوية المهارة، ثم الهدف والإجراء والنشاط وأداة قياس التقدم.")
        if weak_skills.empty:
            st.success("جميع المهارات حققت حد الإتقان المحدد؛ يمكن الانتقال إلى أنشطة الإثراء.")
        else:
            plans = []
            for _, row in weak_skills.iterrows():
                plan = {"المهارة": translate_skill_name(row["skill"]), "متوسط الدرجة": row["average_score"]}
                plan.update(arabic_skill_advice(row["skill"], row["average_score"], threshold=threshold))
                plans.append(plan)
            treatment = pd.DataFrame(plans)
            k1, k2, k3 = st.columns(3)
            k1.metric("مهارات تحتاج دعمًا", len(weak_skills))
            k2.metric("أقل متوسط", f'{weak_skills["average_score"].min():.1f}%')
            k3.metric("حد الإتقان", f"{threshold}%")
            st.caption("الأولوية مرتبة من المهارة الأقل أداءً إلى الأعلى. المقترحات قابلة للتعديل بعد مراجعة أعمال الطلاب.")
            for i, plan in enumerate(plans, 1):
                render_plan_card(plan, i)
            st.download_button(
                "تنزيل الخطة العلاجية للمهارات · Excel",
                data=treatment.to_csv(index=False).encode("utf-8-sig"),
                file_name="الخطة_العلاجية_للمهارات.csv",
                mime="text/csv",
                use_container_width=True,
            )

        individual_plans = []
        for _, row in data.iterrows():
            if row["score"] < threshold:
                plan = arabic_skill_advice(
                    row["skill"], row["score"], threshold=threshold, student=row["student"]
                )
                plan["الدرجة القبلية"] = row["score"]
                individual_plans.append(plan)

        render_section_intro("02 · INDIVIDUAL SUPPORT", "الخطة العلاجية الفردية",
            "متابعة مخصصة لكل طالب في المهارة التي لم يبلغ فيها حد الإتقان، مع هدف قابل للقياس وخطوات تنفيذ واضحة.")
        if individual_plans:
            individual_df = pd.DataFrame(individual_plans)
            students_needing_support = len({p["رمز الطالب"] for p in individual_plans})
            q1, q2, q3 = st.columns(3)
            q1.metric("طلاب يحتاجون متابعة", students_needing_support)
            q2.metric("حالات تحتاج تدخلًا", len(individual_plans))
            q3.metric("حد الإتقان", f"{threshold}%")
            for i, plan in enumerate(individual_plans, 1):
                render_plan_card(plan, i, individual=True)
            st.download_button(
                "تنزيل الخطط العلاجية الفردية",
                data=individual_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="الخطط_العلاجية_الفردية.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            individual_df = pd.DataFrame()
            st.success("لا توجد حالات فردية دون حد الإتقان في البيانات الحالية.")

        student_display = students.rename(columns={
            "student": "رمز الطالب", "average_score": "متوسط الدرجات",
            "skills_count": "عدد المهارات", "proficiency_rate": "نسبة الإتقان",
        })
        skills_display = localize_report_frame(skills)

        render_section_intro("03 · SKILL PERFORMANCE", "تقرير المهارات",
            "قراءة سريعة لمستوى إتقان كل مهارة وترتيب الأولويات بناءً على متوسط الأداء ونسبة الإتقان.")
        s1, s2, s3 = st.columns(3)
        s1.metric("إجمالي المهارات", len(skills_display))
        s2.metric("مهارات متقنة", int((skills["average_score"] >= threshold).sum()))
        s3.metric("مهارات تحتاج دعمًا", int((skills["average_score"] < threshold).sum()))
        skill_chart = px.bar(
            skills_display.sort_values("متوسط الدرجة", ascending=True),
            x="متوسط الدرجة", y="المهارة", orientation="h",
            range_x=[0, 100], text="متوسط الدرجة",
            color="متوسط الدرجة", color_continuous_scale=["#C86B63", "#D8B56D", "#2F7C78"],
        )
        skill_chart.update_traces(texttemplate="%{text:.1f}%", textposition="outside", cliponaxis=False)
        skill_chart.update_layout(
            template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
            font={"color":"#34465A","family":"Arial, sans-serif","size":13},
            xaxis={"title":"متوسط الدرجة (%)","range":[0,112],"gridcolor":"#E8EDF2"},
            yaxis={"title":"","categoryorder":"total ascending"},
            coloraxis_showscale=False, margin={"l":12,"r":35,"t":18,"b":25},
        )
        st.plotly_chart(skill_chart, use_container_width=True)
        render_professional_table(skills_display, score_columns=("متوسط الدرجة","نسبة الإتقان"))
        st.download_button(
            "تنزيل تقرير المهارات CSV",
            data=skills_display.to_csv(index=False).encode("utf-8-sig"),
            file_name="تقرير_المهارات.csv", mime="text/csv", use_container_width=True,
        )

        render_section_intro("04 · STUDENT PERFORMANCE", "تقرير الطالب",
            "ملخص أداء الطلاب لمساعدة المعلم على تحديد من يحتاج إلى متابعة، ومن أتقن المهارات، ومن يستحق الإثراء.")
        st1, st2, st3 = st.columns(3)
        st1.metric("عدد الطلاب", len(student_display))
        st2.metric("طلاب دون حد الإتقان", int((students["average_score"] < threshold).sum()))
        st3.metric("متوسط أداء الفصل", f'{students["average_score"].mean():.1f}%')
        student_chart = px.bar(
            student_display.sort_values("متوسط الدرجات", ascending=True),
            x="متوسط الدرجات", y="رمز الطالب", orientation="h",
            range_x=[0,100], text="متوسط الدرجات",
            color="متوسط الدرجات", color_continuous_scale=["#C86B63","#D8B56D","#2F7C78"],
        )
        student_chart.update_traces(texttemplate="%{text:.1f}%", textposition="outside", cliponaxis=False)
        student_chart.update_layout(
            template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
            font={"color":"#34465A","family":"Arial, sans-serif","size":12},
            xaxis={"title":"متوسط الدرجات (%)","range":[0,112],"gridcolor":"#E8EDF2"},
            yaxis={"title":"","categoryorder":"total ascending"},
            coloraxis_showscale=False, margin={"l":12,"r":35,"t":18,"b":25},
        )
        st.plotly_chart(student_chart, use_container_width=True)
        render_professional_table(student_display, score_columns=("متوسط الدرجات","نسبة الإتقان"))
        st.download_button(
            "تنزيل تقرير الطلاب CSV",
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
