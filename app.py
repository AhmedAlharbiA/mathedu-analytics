import streamlit as st
import pandas as pd
import plotly.express as px

from math_analytics import (
    validate_data,
    calculate_summary,
    skill_analysis,
    student_analysis,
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
st.caption("MathEdu Analytics | التحليل والتدخل العلاجي")
st.write("حلّل نتائج طلابك، وحدد المهارات ذات الأولوية، ونفّذ تدخلات علاجية قابلة للمتابعة.")

with st.sidebar:
    st.header("إعدادات التحليل")
    threshold = st.slider("حد الإتقان (%)", min_value=1, max_value=100, value=60)
    source = st.radio("مصدر البيانات", ["بيانات تجريبية", "رفع ملف CSV أو Excel"])

data = None
if source == "بيانات تجريبية":
    try:
        data = pd.read_csv("sample_data/demo_results.csv")
        st.info("تعرض المنصة بيانات تجريبية. ارفع ملف فصلك لتحليل نتائجك الفعلية.")
    except FileNotFoundError:
        st.error("تعذر العثور على ملف البيانات التجريبية.")
else:
    uploaded_file = st.file_uploader(
        "ارفع ملف نتائج الطلاب",
        type=["csv", "xlsx"],
        help="الأعمدة المطلوبة: الطالب، المهارة، الدرجة. ويمكن استخدام student وskill وscore.",
    )
    if uploaded_file is not None:
        try:
            if uploaded_file.name.lower().endswith(".xlsx"):
                data = pd.read_excel(uploaded_file)
            else:
                data = pd.read_csv(uploaded_file)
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

            st.subheader("الخطة العلاجية المقترحة")
            plans = []
            for _, row in weak_skills.iterrows():
                plan = {"المهارة": row["skill"], "متوسط الدرجة": row["average_score"]}
                plan.update(arabic_skill_advice(row["skill"], row["average_score"]))
                plans.append(plan)
            treatment = pd.DataFrame(plans)
            st.caption("مقترحات أولية تُراجع وتُعدّل وفق تحليل أخطاء الطلاب واحتياجاتهم الفعلية.")
            st.dataframe(treatment, use_container_width=True, hide_index=True)
            treatment_csv = treatment.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                "تحميل الخطة العلاجية",
                data=treatment_csv,
                file_name="الخطة_العلاجية.csv",
                mime="text/csv",
                use_container_width=True,
            )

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
    except ValueError as error:
        st.error(str(error))
else:
    st.info("اختر البيانات التجريبية أو ارفع ملف CSV أو Excel للبدء.")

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
