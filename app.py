import streamlit as st
import pandas as pd
import plotly.express as px
from io import BytesIO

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
html, body, [data-testid="stAppViewContainer"] {
    font-family: "Noto Sans Arabic", "Noto Naskh Arabic", "Segoe UI", Tahoma, Arial, sans-serif;
}
[data-testid="stMarkdownContainer"], [data-testid="stTitle"],
[data-testid="stHeader"], [data-testid="stSubheader"],
[data-testid="stCaptionContainer"], [data-testid="stWidgetLabel"],
[data-testid="stAlert"], [data-testid="stExpander"] summary,
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] {
    direction: rtl;
    text-align: right;
    unicode-bidi: plaintext;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
    direction: rtl;
    text-align: right;
    unicode-bidi: plaintext;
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
    import arabic_reshaper
    from bidi.algorithm import get_display
    text = html.escape(str(value if value is not None else ""))
    return get_display(arabic_reshaper.reshape(text))


def _pdf_table(dataframe, styles, max_rows=250):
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
    widths = [175 * mm / max(len(headers), 1)] * len(headers)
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
    doc = SimpleDocTemplate(
        output, pagesize=landscape(A4), rightMargin=16*mm, leftMargin=16*mm,
        topMargin=17*mm, bottomMargin=17*mm, title="تقرير تحليل نتائج الرياضيات",
        author=teacher_name or "MathEdu Analytics",
    )
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("ArabicTitle", parent=base["Title"], fontName=font_name,
                                fontSize=20, leading=28, alignment=TA_CENTER,
                                textColor=colors.HexColor("#081D3A"), spaceAfter=8),
        "subtitle": ParagraphStyle("ArabicSubtitle", parent=base["Normal"], fontName=font_name,
                                   fontSize=10, leading=16, alignment=TA_CENTER,
                                   textColor=colors.HexColor("#6B7280"), spaceAfter=12),
        "heading": ParagraphStyle("ArabicHeading", parent=base["Heading2"], fontName=font_name,
                                  fontSize=13, leading=19, alignment=TA_RIGHT,
                                  textColor=colors.HexColor("#081D3A"), spaceBefore=12, spaceAfter=7),
        "body": ParagraphStyle("ArabicBody", parent=base["Normal"], fontName=font_name,
                               fontSize=10, leading=16, alignment=TA_RIGHT),
        "table_header": ParagraphStyle("ArabicTableHeader", parent=base["Normal"], fontName=font_name,
                                       fontSize=8, leading=11, alignment=TA_RIGHT,
                                       textColor=colors.white),
        "table_cell": ParagraphStyle("ArabicTableCell", parent=base["Normal"], fontName=font_name,
                                     fontSize=7.5, leading=10, alignment=TA_RIGHT),
        "small": ParagraphStyle("ArabicSmall", parent=base["Normal"], fontName=font_name,
                                fontSize=8, leading=12, alignment=TA_RIGHT),
    }
    story = [
        Paragraph(_pdf_rtl("تقرير تحليل نتائج الرياضيات"), styles["title"]),
        Paragraph(_pdf_rtl("MathEdu Analytics | تقرير تعليمي وتحليلي"), styles["subtitle"]),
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
    story += _pdf_table(skills, styles)
    story += [Paragraph(_pdf_rtl("أداء الطلاب"), styles["heading"])]
    story += _pdf_table(students, styles)
    story += [Paragraph(_pdf_rtl("الخطة العلاجية على مستوى المهارة"), styles["heading"])]
    story += _pdf_table(treatment, styles)
    story += [Paragraph(_pdf_rtl("الخطط العلاجية الفردية"), styles["heading"])]
    story += _pdf_table(individual, styles)
    if comparison is not None and not comparison.empty:
        story += [Paragraph(_pdf_rtl("قياس أثر التدخل العلاجي"), styles["heading"])]
        story += _pdf_table(comparison, styles)
    def add_page_number(canvas, document):
        canvas.saveState()
        canvas.setFont(font_name, 8)
        canvas.setFillColor(colors.HexColor("#6B7280"))
        canvas.drawRightString(landscape(A4)[0] - 16*mm, 9*mm,
                               _pdf_rtl(f"صفحة {document.page}"))
        canvas.restoreState()
    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    output.seek(0)
    return output.getvalue()


def read_assessment(uploaded_file):
    if uploaded_file.name.lower().endswith(".xlsx"):
        return pd.read_excel(uploaded_file)
    return pd.read_csv(uploaded_file)


def arabic_skill_advice(skill, score):
    name = str(skill).strip().lower()
    if any(word in name for word in ["جمع", "addition", "add"]):
        activity = "استخدام خط الأعداد والمكعبات وبطاقات تكوين العدد، ثم الانتقال تدريجيًا إلى الجمع الذهني."
    elif any(word in name for word in ["طرح", "subtraction", "subtract"]):
        activity = "تمثيل الطرح بالمحسوسات وخط الأعداد، والتدرب على إيجاد الفرق والتحقق بالجمع."
    elif any(word in name for word in ["ضرب", "multiplication", "multiply"]):
        activity = "بناء المصفوفات ومجموعات متساوية وربط الجمع المتكرر بحقائق الضرب."
    elif any(word in name for word in ["قسم", "division", "divide"]):
        activity = "توزيع المحسوسات بالتساوي وربط القسمة بالضرب باستخدام حقائق مترابطة."
    elif any(word in name for word in ["كسر", "fraction"]):
        activity = "استخدام شرائط الكسور والتمثيل البصري ومقارنة الكسور من خلال نماذج محسوسة."
    elif any(word in name for word in ["قياس", "measurement"]):
        activity = "تطبيقات عملية بأدوات القياس، وتقدير الأطوال ثم القياس الفعلي ومقارنة النتائج."
    elif any(word in name for word in ["هندس", "geometry", "shape"]):
        activity = "استخدام المجسمات والأشكال والبطاقات لتصنيف الخصائص ورسم النماذج."
    else:
        activity = "تجزئة المهارة إلى خطوات قصيرة، وشرح نموذج محلول، ثم تدريب موجه فمستقل مع تغذية راجعة فورية."

    if score < 40:
        level = "علاج مكثف"
        action = "إعادة بناء المفهوم من المتطلبات السابقة باستخدام المحسوسات، ومجموعة صغيرة، وتدريب يومي قصير."
        duration = "أسبوعان مع متابعة يومية"
    elif score < 60:
        level = "علاج موجه"
        action = "شرح مصغر يتبعه تدريب متدرج، وتصحيح الأخطاء الشائعة، ثم تقويم قصير."
        duration = "أسبوع مع متابعة مرتين"
    else:
        level = "تعزيز وإثراء"
        action = "تدريبات تطبيقية ومسائل متنوعة لتعميق الفهم وتثبيت الإتقان."
        duration = "حصة تعزيزية ثم تحقق"

    return {
        "مستوى التدخل": level,
        "الإجراء التعليمي المقترح": action + " " + activity,
        "المدة المقترحة": duration,
        "أداة التحقق": "تقويم قصير من 3–5 فقرات، ثم إعادة القياس ومقارنة النتيجة.",
    }


st.title("📊 منصة تحليل نتائج الرياضيات")
st.caption("MathEdu Analytics | التحليل والتدخل العلاجي وقياس الأثر")
st.write("حلّل نتائج طلابك، وشخّص احتياجات كل طالب، وتابع أثر التدخل العلاجي.")

with st.sidebar:
    st.header("إعدادات التحليل")
    threshold = st.slider("حد الإتقان (%)", min_value=1, max_value=100, value=60)
    source = st.radio("مصدر البيانات", ["بيانات تجريبية", "رفع ملف CSV أو Excel"])
    st.divider()
    st.subheader("بيانات التقرير")
    school_name = st.text_input("اسم المدرسة", placeholder="اكتب اسم المدرسة")
    teacher_name = st.text_input("اسم المعلم", placeholder="اكتب اسم المعلم")
    class_name = st.text_input("الصف / الفصل", placeholder="مثال: الثالث الابتدائي - 3/أ")

data = None
if source == "بيانات تجريبية":
    try:
        data = pd.read_csv("sample_data/demo_results.csv")
        st.info("تعرض المنصة بيانات تجريبية. ارفع ملف فصلك لتحليل نتائجك الفعلية.")
    except FileNotFoundError:
        st.error("تعذر العثور على ملف البيانات التجريبية.")
else:
    uploaded_file = st.file_uploader(
        "ارفع نتائج الاختبار القبلي",
        type=["csv", "xlsx"],
        help="الأعمدة المطلوبة: الطالب، المهارة، الدرجة. ويمكن استخدام student وskill وscore.",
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

        st.success("تم تحليل البيانات بنجاح.")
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
            chart = px.bar(
                skills, x="average_score", y="skill", orientation="h",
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
                skills, x="proficiency_rate", y="skill", orientation="h",
                range_x=[0, 100],
                labels={"skill": "المهارة", "proficiency_rate": "نسبة الإتقان"},
            )
            proficiency_chart.update_layout(xaxis_title="نسبة الإتقان (%)", yaxis_title="المهارة")
            st.plotly_chart(proficiency_chart, use_container_width=True)

        treatment = pd.DataFrame()
        individual_df = pd.DataFrame()
        comparison_display = None

        st.subheader("المهارات ذات الأولوية")
        weak_skills = skills[skills["average_score"] < threshold].copy()
        if weak_skills.empty:
            st.success("جميع المهارات وصلت إلى حد الإتقان المحدد.")
        else:
            st.warning(f"توجد {len(weak_skills)} مهارة تحتاج إلى تدخل علاجي.")
            weak_display = weak_skills.rename(columns={
                "skill": "المهارة", "average_score": "متوسط الدرجة",
                "proficiency_rate": "نسبة الإتقان", "students_count": "عدد الطلاب",
                "status": "الحالة",
            })
            st.dataframe(weak_display, use_container_width=True, hide_index=True)

            st.subheader("الخطة العلاجية على مستوى المهارة")
            plans = []
            for _, row in weak_skills.iterrows():
                plan = {"المهارة": row["skill"], "متوسط الدرجة": row["average_score"]}
                plan.update(arabic_skill_advice(row["skill"], row["average_score"]))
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

        st.subheader("الخطة العلاجية الفردية لكل طالب")
        individual_plans = []
        for _, row in data.iterrows():
            if row["score"] < threshold:
                plan = {
                    "رمز الطالب": row["student"],
                    "المهارة المستهدفة": row["skill"],
                    "الدرجة القبلية": row["score"],
                }
                plan.update(arabic_skill_advice(row["skill"], row["score"]))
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

        st.subheader("تحليل أداء الطلاب")
        student_display = students.rename(columns={
            "student": "رمز الطالب", "average_score": "متوسط الدرجات",
            "skills_count": "عدد المهارات", "proficiency_rate": "نسبة الإتقان",
        })
        st.dataframe(student_display, use_container_width=True, hide_index=True)

        skills_display = skills.rename(columns={
            "skill": "المهارة", "average_score": "متوسط الدرجة",
            "proficiency_rate": "نسبة الإتقان", "students_count": "عدد الطلاب",
            "status": "الحالة",
        })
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
        st.subheader("قياس أثر الخطة العلاجية")
        st.write("بعد تنفيذ التدخل، ارفع نتائج الاختبار البعدي بنفس أسماء الطلاب والمهارات لمقارنة التحسن.")
        after_file = st.file_uploader(
            "رفع نتائج الاختبار البعدي",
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
                comparison_display = comparison.rename(columns={
                    "student": "رمز الطالب", "skill": "المهارة",
                    "before_score": "الدرجة القبلية", "after_score": "الدرجة البعدية",
                    "improvement": "مقدار التحسن", "status": "نتيجة المتابعة",
                })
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
        st.subheader("التقرير الشامل")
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
            st.download_button(
                "تحميل التقرير الرسمي بصيغة PDF",
                data=pdf_bytes,
                file_name="تقرير_تحليل_نتائج_الرياضيات.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        except Exception as pdf_error:
            st.warning("تعذر إنشاء PDF حاليًا. يمكنك تحميل تقرير Excel، وتأكد من اتصال الخادم بمصدر الخط العربي.")
        st.download_button(
            "تحميل التقرير الشامل بصيغة Excel",
            data=report_bytes,
            file_name="تقرير_تحليل_نتائج_الرياضيات.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    except ValueError as error:
        st.error(str(error))
else:
    st.info("اختر البيانات التجريبية أو ارفع ملف الاختبار القبلي للبدء.")

with st.expander("قالب ملف النتائج وطريقة الاستخدام"):
    st.markdown(
        """
        استخدم الأعمدة العربية التالية في ملفك:

        | الطالب | المهارة | الدرجة |
        |---|---|---:|
        | طالب 1 | الجمع | 85 |
        | طالب 1 | الطرح | 70 |
        | طالب 2 | الجمع | 55 |

        **يمكن أيضًا استخدام أسماء الأعمدة الإنجليزية القديمة.**
        للاختبار البعدي، استخدم رموز الطلاب وأسماء المهارات نفسها حتى تتم المقارنة بدقة.
        استخدم رمزًا للطالب بدل اسمه الكامل حفاظًا على الخصوصية.
        """
    )
    template = pd.DataFrame({
        "الطالب": ["طالب 1", "طالب 1", "طالب 2"],
        "المهارة": ["الجمع", "الطرح", "الجمع"],
        "الدرجة": [85, 70, 55],
    })
    st.download_button(
        "تحميل قالب إدخال النتائج",
        data=template.to_csv(index=False).encode("utf-8-sig"),
        file_name="قالب_نتائج_الطلاب.csv",
        mime="text/csv",
    )
