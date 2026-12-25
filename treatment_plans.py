"""Teacher-facing, actionable mathematics intervention plans."""

import re


SKILL_LABELS = {
    "addition": "الجمع", "add": "الجمع", "adding": "الجمع",
    "subtraction": "الطرح", "subtract": "الطرح",
    "multiplication": "الضرب", "multiply": "الضرب",
    "division": "القسمة", "divide": "القسمة",
    "fraction": "الكسور", "fractions": "الكسور",
    "decimal": "الأعداد العشرية", "decimals": "الأعداد العشرية",
    "measurement": "القياس", "geometry": "الهندسة",
    "shape": "الأشكال الهندسية", "shapes": "الأشكال الهندسية",
    "place value": "القيمة المنزلية", "number sense": "الحس العددي",
    "word problems": "المسائل اللفظية", "problem solving": "حل المسائل",
    "patterns": "الأنماط", "algebra": "الجبر", "statistics": "الإحصاء",
    "probability": "الاحتمال", "time": "الوقت", "money": "النقود",
    "area": "المساحة", "perimeter": "المحيط", "volume": "الحجم",
    "angles": "الزوايا", "rounding": "التقريب", "integers": "الأعداد الصحيحة",
    "whole numbers": "الأعداد الكلية", "coordinates": "الإحداثيات",
    "coordinate plane": "المستوى الإحداثي",
}


def translate_skill_name(value):
    """Translate common English skill names while preserving unknown labels."""
    raw = str(value).strip()
    key = re.sub(r"[_-]+", " ", raw.casefold())
    key = re.sub(r"\s+", " ", key).strip()
    if key in SKILL_LABELS:
        return SKILL_LABELS[key]
    patterns = [
        (r"addition|\badd\b", "الجمع"),
        (r"subtraction|subtract", "الطرح"),
        (r"multiplication|multiply", "الضرب"),
        (r"division|divide", "القسمة"),
        (r"fraction", "الكسور"),
        (r"decimal", "الأعداد العشرية"),
        (r"measurement|measuring", "القياس"),
        (r"geometry|geometric|shape", "الهندسة والأشكال"),
        (r"place value", "القيمة المنزلية"),
        (r"word problem|problem solving", "حل المسائل اللفظية"),
        (r"statistics", "الإحصاء"),
        (r"probability", "الاحتمال"),
        (r"area", "المساحة"),
        (r"perimeter", "المحيط"),
        (r"volume", "الحجم"),
        (r"angle", "الزوايا"),
        (r"round", "التقريب"),
    ]
    for pattern, label in patterns:
        if re.search(pattern, key):
            return label
    return raw


def build_intervention_plan(skill, score, threshold=60, student=None):
    """Build an editable plan proposal; teacher judgment remains essential."""
    score = float(score)
    skill_ar = translate_skill_name(skill)
    if score < 40:
        level = "تدخل تأسيسي مكثف"
        duration = "أسبوعان"
        grouping = "مجموعة صغيرة أو متابعة فردية"
        frequency = "10–15 دقيقة يوميًا"
        goal = f"أن يحقق المتعلم تقدمًا لا يقل عن 15 درجة في مهارة {skill_ar}، مع إتقان المتطلبات السابقة."
        teaching = "ابدأ بتشخيص المتطلب السابق، ثم نمذجة خطوة بخطوة باستخدام المحسوسات، وفكر بصوت مسموع، ثم تدريب موجه."
        activity = _activity_for(skill_ar, "مكثف")
        materials = "محسوسات تعليمية، بطاقات مصورة، خط أعداد أو نموذج بصري مناسب للمهارة."
        check = "ثلاث مسائل قصيرة يوميًا مع تسجيل نوع الخطأ، ثم اختبار قصير من 5 فقرات نهاية الأسبوع."
        success = f"تحقيق {min(100, threshold)}% على الأقل في اختبار المهارة، مع حل المسائل دون مساعدة مباشرة."
        home = "نشاط منزلي قصير من 5 دقائق باستخدام أمثلة من الحياة اليومية، دون تحميل الأسرة شرح المفهوم."
    elif score < threshold:
        level = "تدخل علاجي موجه"
        duration = "أسبوع واحد"
        grouping = "مجموعة مرنة للطلاب ذوي الاحتياج المتقارب"
        frequency = "حصتان إلى ثلاث حصص قصيرة خلال الأسبوع"
        goal = f"رفع أداء المتعلم في {skill_ar} إلى {threshold}% على الأقل."
        teaching = "اعرض مثالًا محلولًا، وناقش الخطأ الشائع، ثم قدم تدريبًا متدرجًا من السهل إلى المركب مع تغذية راجعة."
        activity = _activity_for(skill_ar, "موجه")
        materials = "بطاقات تدريب متدرجة، سبورة صغيرة، وأمثلة محلولة."
        check = "بطاقة خروج من 3 فقرات بعد كل حصة، واختبار قصير من 5 فقرات في نهاية الأسبوع."
        success = f"تحقيق {threshold}% على الأقل في تقويم ختامي مستقل."
        home = "حل مسألتين قصيرتين من المهارة مع توضيح طريقة التفكير."
    else:
        level = "تعزيز وإثراء"
        duration = "حصة إثرائية"
        grouping = "تعلم تعاوني أو تحديات فردية"
        frequency = "حصة واحدة مع متابعة لاحقة"
        goal = f"تعميق الفهم وتطبيق {skill_ar} في مواقف جديدة ومتعددة الخطوات."
        teaching = "انتقل من التطبيق المباشر إلى التبرير، واكتشاف أكثر من استراتيجية، وربط المهارة بمواقف حياتية."
        activity = _activity_for(skill_ar, "إثرائي")
        materials = "مسائل مفتوحة، بطاقات تحدٍ، وأدوات تمثيل مناسبة."
        check = "مهمة أداء تتطلب تفسير الاستراتيجية والتحقق من صحة الحل."
        success = "تقديم حل صحيح مع تفسير واضح أو استخدام استراتيجية بديلة."
        home = "مسألة حياتية مفتوحة تتطلب شرح طريقة الحل."

    return {
        "رمز الطالب": student if student is not None else "",
        "المهارة المستهدفة": skill_ar,
        "الدرجة الحالية": round(score, 1),
        "مستوى التدخل": level,
        "الهدف العلاجي": goal,
        "الإجراء التعليمي": teaching,
        "النشاط المقترح": activity,
        "التجميع المناسب": grouping,
        "وتيرة التنفيذ": frequency,
        "المدة": duration,
        "الأدوات والموارد": materials,
        "أداة قياس التقدم": check,
        "معيار النجاح": success,
        "متابعة منزلية اختيارية": home,
        "ملاحظة للمعلم": "خطة مقترحة قابلة للتعديل بعد مراجعة أخطاء المتعلم وأعماله الفعلية.",
    }


def _activity_for(skill, intensity):
    if skill == "الجمع":
        return "كوّن أعدادًا بالمكعبات أو البطاقات، ثم مثّل الجمع على خط الأعداد، وانتقل إلى الجمع الذهني."
    if skill == "الطرح":
        return "مثّل موقفًا يتضمن إيجاد الفرق بالمحسوسات وخط الأعداد، ثم تحقق من الناتج باستخدام الجمع."
    if skill == "الضرب":
        return "أنشئ مصفوفات ومجموعات متساوية، واربط الجمع المتكرر بحقائق الضرب."
    if skill == "القسمة":
        return "وزّع أدوات بالتساوي، ومثّل القسمة بالرسم، ثم اربطها بحقيقة الضرب المرتبطة."
    if skill == "الكسور":
        return "استخدم شرائط الكسور أو أشكالًا مقسمة لتمثيل الكسور ومقارنتها."
    if skill == "الأعداد العشرية":
        return "مثّل الأعداد العشرية بجدول القيمة المنزلية ونقود تعليمية، ثم قارن ورتب."
    if skill in ("الهندسة", "الأشكال الهندسية", "الهندسة والأشكال"):
        return "صنّف أشكالًا ومجسمات وفق خصائصها، واطلب من المتعلم تبرير التصنيف."
    if skill == "القياس":
        return "قدّر أطوال أشياء مألوفة ثم قسها بأداة مناسبة وقارن التقدير بالقياس."
    if skill == "القيمة المنزلية":
        return "كوّن أعدادًا ببطاقات المنازل، وفكك العدد إلى قيم منازله ثم أعد تركيبه."
    if skill == "حل المسائل اللفظية":
        return "حلل نص المسألة إلى معطيات ومطلوب، واختر تمثيلًا مناسبًا قبل إجراء العملية."
    return f"قسّم مهارة {skill} إلى خطوات قصيرة، وقدّم نموذجًا محلولًا ثم تدريبًا متدرجًا وتطبيقًا مستقلًا."
