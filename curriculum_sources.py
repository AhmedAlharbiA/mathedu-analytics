"""Public source registry for Saudi mathematics curriculum discovery.

The registry links to public indexes and official book repositories. It does not
copy or redistribute third-party PDFs; lesson-level catalog records must be
verified against the corresponding official edition before being marked complete.
"""
CURRICULUM_YEAR = "1448هـ"
SOURCES = [\n    {\n        "name": "كشوف — أدوات المعلم ومتابعة الطلاب",\n        "url": "https://kushoof.net/",\n        "type": "منصة مساندة",\n        "coverage": "أدوات المعلم والموارد التعليمية",\n        "notes": "مصدر مساعد للوصول إلى أدوات وموارد المعلم؛ لا يُعتمد وحده لتوثيق أسماء وحدات كتب الرياضيات.",\n    },
    {
        "name": "تحضيري — فهرس الكتب الدراسية 1448هـ",
        "url": "https://q.tahdiri.com/books/library",
        "type": "فهرس عام",
        "coverage": "الابتدائي والمتوسط والثانوي والمسارات",
        "notes": "يعرض أجزاء الكتب حسب الصف والمادة والفصل، مع فهارس الدروس.",
    },
    {
        "name": "تحضيري — مصادر التعلم وفهرس المناهج",
        "url": "https://masadir.tahdiri.com/",
        "type": "فهرس دروس ووحدات",
        "coverage": "من الصف الأول الابتدائي حتى الثانوية والمسارات",
        "notes": "يربط وحدات ودروس الكتب بمصادر بوابة عين؛ يجب التحقق من طبعة كل مقرر.",
    },
    {
        "name": "بوابة عين — الكتب والمقررات الرسمية",
        "url": "https://ibs.ien.edu.sa/",
        "type": "مصدر رسمي",
        "coverage": "المقررات والكتب الرقمية",
        "notes": "الأولوية في اعتماد أسماء الوحدات والدروس وروابط الكتب الرسمية.",
    },
]

# Verified curriculum records are tracked separately from source discovery.
# A source index being available does not mean every lesson has been imported.
VERIFIED_CATALOG_COVERAGE = [
    {
        "stage": "المرحلة الابتدائية",
        "grade": "الصف الثالث الابتدائي",
        "term": "الفصل الدراسي الأول",
        "edition": "1448هـ",
        "status": "جزئي — الفهرس المرجعي يعرض 11 وحدة و99 درسًا؛ الموجود داخل المنصة حاليًا جزء من الفصل الأول فقط، والفصل الثاني وبقية الدروس قيد الإدراج",\n        "reference_units": 11,\n        "reference_lessons": 99,
        "source_url": "https://q.tahdiri.com/books/subject/423-الرياضيات-ثالث-ابتدائي",
    },
]
