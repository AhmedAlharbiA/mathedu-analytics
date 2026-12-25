import streamlit as st
import pandas as pd
import plotly.express as px

from analytics import (
    validate_data,
    calculate_summary,
    skill_analysis,
)

st.set_page_config(
    page_title="MathEdu Analytics",
    page_icon="📊",
    layout="wide",
)

st.markdown("""
<style>
html, body, [class*="css"] {
    direction: rtl;
    text-align: right;
}
</style>
""", unsafe_allow_html=True)

st.title("📊 منصة تحليل نتائج الرياضيات")
st.subheader("MathEdu Analytics")
st.write("منصة تساعد معلمي الرياضيات على تحليل نتائج الطلاب واكتشاف المهارات التي تحتاج إلى تحسين.")

uploaded_file = st.file_uploader(
    "ارفع ملف نتائج الطلاب بصيغة CSV",
    type=["csv"]
)

if uploaded_file is not None:
    try:
        data = pd.read_csv(uploaded_file)
        data = validate_data(data)
        summary = calculate_summary(data)

        st.success("تم تحميل البيانات وتحليلها بنجاح.")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("عدد الطلاب", summary["total_students"])
        col2.metric("عدد المهارات", summary["total_skills"])
        col3.metric("متوسط الدرجات", summary["average_score"])
        col4.metric("نسبة الإتقان", f'{summary["proficiency_rate"]}%')

        st.divider()

        st.subheader("تحليل أداء المهارات")
        skills = skill_analysis(data)

        chart = px.bar(
            skills,
            x="skill",
            y="average_score",
            color="average_score",
            title="متوسط درجات الطلاب حسب المهارة",
            labels={
                "skill": "المهارة",
                "average_score": "متوسط الدرجة",
            },
        )

        st.plotly_chart(chart, use_container_width=True)

        st.subheader("تفاصيل تحليل المهارات")
        st.dataframe(skills, use_container_width=True)

        csv = skills.to_csv(index=False).encode("utf-8-sig")

        st.download_button(
            "تحميل تقرير المهارات",
            data=csv,
            file_name="math_skills_report.csv",
            mime="text/csv",
        )

    except Exception as error:
        st.error(f"حدث خطأ أثناء تحليل الملف: {error}")

else:
    st.info("ارفع ملف CSV للبدء، أو استخدم البيانات التجريبية عند تجهيزها.")

    st.markdown("""
    **صيغة الأعمدة المطلوبة في ملف CSV:**

    - `student`: اسم أو رمز الطالب
    - `skill`: اسم المهارة
    - `score`: الدرجة من 0 إلى 100

    لا ترفع بيانات شخصية حقيقية للطلاب.
    """)