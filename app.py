import streamlit as st
import pandas as pd
import plotly.express as px

from math_analytics import (
    validate_data,
    calculate_summary,
    skill_analysis,
    student_analysis,
)

st.set_page_config(
    page_title="MathEdu Analytics",
    page_icon="📊",
    layout="wide",
)

st.markdown("""
<style>
/* Keep Streamlit's layout direction intact; apply RTL only to Arabic text. */
html, body, [data-testid="stAppViewContainer"] {
    font-family: "Noto Sans Arabic", "Noto Naskh Arabic", "Segoe UI", Tahoma, Arial, sans-serif;
}
[data-testid="stMarkdownContainer"],
[data-testid="stTitle"],
[data-testid="stHeader"],
[data-testid="stSubheader"],
[data-testid="stCaptionContainer"],
[data-testid="stWidgetLabel"],
[data-testid="stAlert"],
[data-testid="stExpander"] summary,
[data-testid="stMetricLabel"],
[data-testid="stMetricValue"] {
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

st.title("📊 منصة تحليل نتائج الرياضيات")
st.caption("MathEdu Analytics")
st.write("حلّل نتائج طلابك، وحدد المهارات ذات الأولوية، وتابع مستوى الإتقان.")

with st.sidebar:
    st.header("إعدادات التحليل")
    threshold = st.slider("حد الإتقان (%)", min_value=1, max_value=100, value=60)
    source = st.radio("مصدر البيانات", ["بيانات تجريبية", "رفع ملف CSV"])

data = None
if source == "بيانات تجريبية":
    try:
        data = pd.read_csv("sample_data/demo_results.csv")
        st.info("تعرض المنصة الآن بيانات تجريبية. ارفع ملف فصلك من القائمة الجانبية لتحليل نتائجك.")
    except FileNotFoundError:
        st.error("تعذر العثور على ملف البيانات التجريبية.")
else:
    uploaded_file = st.file_uploader(
        "ارفع ملف نتائج الطلاب بصيغة CSV",
        type=["csv"],
        help="الأعمدة المطلوبة: student و skill و score. الدرجة من 0 إلى 100.",
    )
    if uploaded_file is not None:
        try:
            data = pd.read_csv(uploaded_file)
        except Exception as error:
            st.error(f"تعذر قراءة الملف: {error}")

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
                skills,
                x="average_score",
                y="skill",
                orientation="h",
                color="average_score",
                range_x=[0, 100],
                labels={"skill": "المهارة", "average_score": "متوسط الدرجة"},
            )
            chart.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(chart, use_container_width=True)
        with right:
            st.subheader("نسبة الإتقان حسب المهارة")
            proficiency_chart = px.bar(
                skills,
                x="proficiency_rate",
                y="skill",
                orientation="h",
                range_x=[0, 100],
                labels={"skill": "المهارة", "proficiency_rate": "نسبة الإتقان"},
            )
            st.plotly_chart(proficiency_chart, use_container_width=True)

        st.subheader("المهارات ذات الأولوية")
        weak_skills = skills[skills["average_score"] < threshold]
        if weak_skills.empty:
            st.success("جميع المهارات وصلت إلى حد الإتقان المحدد.")
        else:
            st.warning(f"يوجد {len(weak_skills)} مهارة تحتاج إلى خطة علاجية.")
            st.dataframe(weak_skills, use_container_width=True, hide_index=True)

        st.subheader("تحليل أداء الطلاب")
        st.dataframe(students, use_container_width=True, hide_index=True)

        report = skills.to_csv(index=False).encode("utf-8-sig")
        student_report = students.to_csv(index=False).encode("utf-8-sig")
        d1, d2 = st.columns(2)
        d1.download_button(
            "تحميل تقرير المهارات",
            data=report,
            file_name="math_skills_report.csv",
            mime="text/csv",
            use_container_width=True,
        )
        d2.download_button(
            "تحميل تقرير الطلاب",
            data=student_report,
            file_name="student_performance_report.csv",
            mime="text/csv",
            use_container_width=True,
        )

    except ValueError as error:
        st.error(str(error))
else:
    st.info("اختر البيانات التجريبية أو ارفع ملف CSV للبدء.")

with st.expander("طريقة تجهيز ملف النتائج"):
    st.markdown(
        """
        جهّز ملف CSV بثلاثة أعمدة بهذه الأسماء:

        | student | skill | score |
        |---|---|---:|
        | الطالب 1 | الجمع | 85 |
        | الطالب 1 | الطرح | 70 |
        | الطالب 2 | الجمع | 55 |

        **مهم:** استخدم رمزًا للطالب بدل اسمه الكامل حفاظًا على الخصوصية.
        """
    )
