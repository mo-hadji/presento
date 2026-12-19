"""Content banks for the template engine.

Everything the generator says lives here: per-language labels, per-category
section templates, and the universal sections every deck ends with.

A section template is {"title": str, "bullets": [str, ...]}. Titles may use
{topic}; bullets may use {topic} too. Keep bullets short (one line at 22pt).
"""

LANGS = {
    "en": {"name": "English", "dir": "ltr", "locale": "en-US"},
    "fr": {"name": "Français", "dir": "ltr", "locale": "fr-FR"},
    "ar": {"name": "العربية", "dir": "rtl", "locale": "ar-SA"},
}

LABELS = {
    "en": {
        "kicker": "PRESENTATION",
        "agenda": "Agenda",
        "thanks": "Thank you",
        "thanks_sub": "Questions and discussion are welcome",
        "subtitle": "A practical overview",
        "page": "Slide",
        "key_idea": "Key idea",
        "two_sides": "What gets in the way, and what works",
    },
    "fr": {
        "kicker": "PRÉSENTATION",
        "agenda": "Ordre du jour",
        "thanks": "Merci",
        "thanks_sub": "Les questions et la discussion sont les bienvenues",
        "subtitle": "Un aperçu pratique",
        "page": "Diapositive",
        "key_idea": "Idée clé",
        "two_sides": "Ce qui bloque, et ce qui marche",
    },
    "ar": {
        "kicker": "عرض تقديمي",
        "agenda": "جدول الأعمال",
        "thanks": "شكراً",
        "thanks_sub": "نرحّب بأسئلتكم ونقاشكم",
        "subtitle": "نظرة عامة عملية",
        "page": "شريحة",
        "key_idea": "فكرة أساسية",
        "two_sides": "ما يعيق، وما ينجح",
    },
}

# --------------------------------------------------------------------------
# Universal sections: closing moves every deck shares
# --------------------------------------------------------------------------
UNIVERSAL = {
    "next_steps": {
        "en": {
            "title": "Next Steps",
            "bullets": [
                "Choose one goal for the next 30 days",
                "Give it an owner and a weekly check-in",
                "Review the numbers monthly and adjust",
            ],
        },
        "fr": {
            "title": "Prochaines étapes",
            "bullets": [
                "Choisir un objectif pour les 30 prochains jours",
                "Lui donner un responsable et un point hebdomadaire",
                "Revoir les chiffres chaque mois et ajuster",
            ],
        },
        "ar": {
            "title": "الخطوات القادمة",
            "bullets": [
                "اختر هدفاً واحداً للثلاثين يوماً القادمة",
                "حدّد مسؤولاً وموعد متابعة أسبوعياً",
                "راجع الأرقام شهرياً وعدّل المسار",
            ],
        },
    },
    "takeaways": {
        "en": {
            "title": "Key Takeaways",
            "bullets": [
                "Simple and consistent beats ambitious and abandoned",
                "Measure early so you can correct early",
                "The biggest risk is standing still",
            ],
        },
        "fr": {
            "title": "À retenir",
            "bullets": [
                "Simple et régulier vaut mieux qu'ambitieux et abandonné",
                "Mesurer tôt pour corriger tôt",
                "Le plus grand risque, c'est de ne rien faire",
            ],
        },
        "ar": {
            "title": "أهم الخلاصات",
            "bullets": [
                "البسيط والمنتظم أفضل من الطموح المهجور",
                "قِس مبكراً لتصحّح مبكراً",
                "أكبر خطر هو البقاء في المكان",
            ],
        },
    },
    "discussion": {
        "en": {
            "title": "Questions to Discuss",
            "bullets": [
                "Which of these ideas is closest to your work?",
                "What would you change first?",
                "Who else should be part of this conversation?",
            ],
        },
        "fr": {
            "title": "Questions à débattre",
            "bullets": [
                "Laquelle de ces idées est la plus proche de votre travail ?",
                "Que changeriez-vous en premier ?",
                "Qui d'autre devrait participer à la discussion ?",
            ],
        },
        "ar": {
            "title": "أسئلة للنقاش",
            "bullets": [
                "أي هذه الأفكار أقرب إلى عملك؟",
                "ما أول شيء ستغيّره؟",
                "من غيرك يجب أن يكون في هذا النقاش؟",
            ],
        },
    },
    "learn_more": {
        "en": {
            "title": "Where to Learn More",
            "bullets": [
                "Look for recent reports from recognised institutions",
                "Follow two or three specialist publications",
                "Talk to people already doing the work",
            ],
        },
        "fr": {
            "title": "Pour aller plus loin",
            "bullets": [
                "Chercher des rapports récents d'institutions reconnues",
                "Suivre deux ou trois publications spécialisées",
                "Parler à ceux qui le font déjà",
            ],
        },
        "ar": {
            "title": "لمزيد من المعرفة",
            "bullets": [
                "ابحث عن تقارير حديثة من مؤسسات معروفة",
                "تابع منشورتين أو ثلاثاً متخصصة",
                "تحدّث إلى من يمارس هذا فعلاً",
            ],
        },
    },
}

# --------------------------------------------------------------------------
# Category packs: five domain-specific sections each
# --------------------------------------------------------------------------
CATEGORIES = {
    "business": {
        "keywords": [
            "business", "marketing", "sales", "strategy", "startup", "entrepreneur",
            "management", "finance", "brand", "ecommerce", "e-commerce", "customer",
            "entreprise", "commerce", "vente", "stratégie", "marketing", "gestion",
            "client", "marque", "start-up", "entrepreneuriat",
            "أعمال", "تسويق", "بيع", "استراتيجية", "شركة", "شركات", "مقاولة", "ريادة",
            "إدارة", "مالية", "علامة", "زبناء", "عملاء", "تجارة",
        ],
        "en": [
            {"title": "{topic}: The Big Picture", "bullets": [
                "What it means today, in plain terms",
                "Where the field stands right now",
                "Who the key players are and what they want",
            ]},
            {"title": "Why It Matters Now", "bullets": [
                "Budgets, timelines and daily decisions depend on it",
                "Customer expectations move faster than most teams",
                "Early movers are already taking the advantage",
            ]},
            {"title": "How It Works in Practice", "bullets": [
                "Start with one clear goal and one measurable result",
                "Map the path from first contact to final outcome",
                "Measure what you can, then improve one step at a time",
            ]},
            {"title": "Risks and Common Mistakes", "bullets": [
                "Doing everything at once and spreading the team thin",
                "Waiting for perfect data before deciding anything",
                "Copying competitors without adapting to your own market",
            ]},
            {"title": "What Good Looks Like", "bullets": [
                "A simple plan the whole team can repeat",
                "Numbers that show whether it is working",
                "Feedback loops that catch problems early",
            ]},
        ],
        "fr": [
            {"title": "{topic} : vue d'ensemble", "bullets": [
                "Ce que cela signifie aujourd'hui, simplement",
                "Où en est le secteur en ce moment",
                "Qui sont les acteurs clés et ce qu'ils veulent",
            ]},
            {"title": "Pourquoi c'est important maintenant", "bullets": [
                "Les budgets, les délais et les décisions quotidiennes en dépendent",
                "Les attentes des clients évoluent plus vite que les équipes",
                "Ceux qui bougent en premier prennent l'avantage",
            ]},
            {"title": "Comment cela fonctionne concrètement", "bullets": [
                "Partir d'un objectif clair et d'un résultat mesurable",
                "Cartographier le parcours, du premier contact au résultat final",
                "Mesurer ce qui peut l'être, puis améliorer une étape à la fois",
            ]},
            {"title": "Risques et erreurs fréquentes", "bullets": [
                "Vouloir tout faire en même temps et disperser l'équipe",
                "Attendre des données parfaites avant de décider",
                "Copier les concurrents sans adapter au marché local",
            ]},
            {"title": "À quoi ressemble la réussite", "bullets": [
                "Un plan simple que toute l'équipe peut répéter",
                "Des chiffres clairs pour savoir si cela fonctionne",
                "Des retours réguliers pour repérer les problèmes tôt",
            ]},
        ],
        "ar": [
            {"title": "{topic}: نظرة شاملة", "bullets": [
                "ماذا يعني هذا اليوم، بكلمات بسيطة",
                "أين يقف القطاع في الوقت الحالي",
                "من هم الفاعلون الأساسيون وماذا يريدون",
            ]},
            {"title": "لماذا هذا مهم الآن", "bullets": [
                "الميزانيات والمواعيد والقرارات اليومية تعتمد عليه",
                "توقعات العملاء تتغير أسرع من الفرق",
                "المبادرون الأوائل يحصدون الميزة",
            ]},
            {"title": "كيف يشتغل هذا في الواقع", "bullets": [
                "ابدأ بهدف واضح واحد ونتيجة قابلة للقياس",
                "ارسم المسار من أول تواصل إلى النتيجة النهائية",
                "قِس ما يمكن قياسه، ثم طوّر خطوة في كل مرة",
            ]},
            {"title": "المخاطر والأخطاء الشائعة", "bullets": [
                "محاولة فعل كل شيء دفعة واحدة وتشتيت الفريق",
                "انتظار بيانات مثالية قبل اتخاذ أي قرار",
                "تقليد المنافسين دون تكييف مع سوقك",
            ]},
            {"title": "كيف يبدو النجاح الحقيقي", "bullets": [
                "خطة بسيطة يستطيع الفريق كله تكرارها",
                "أرقام واضحة تُظهر ما إذا كان الأمر ينجح",
                "حلقات تغذية راجعة تكشف المشاكل مبكراً",
            ]},
        ],
    },
    "technology": {
        "keywords": [
            "ai", "artificial intelligence", "technology", "tech", "software", "digital",
            "data", "cloud", "cybersecurity", "security", "blockchain", "innovation",
            "app", "internet", "robot", "machine learning", "automation", "code",
            "technologie", "numérique", "données", "logiciel", "intelligence artificielle",
            "cybersécurité", "innovation", "application", "internet", "robot", "automatisation",
            "تقنية", "تكنولوجيا", "رقمي", "ذكاء اصطناعي", "بيانات", "برمجيات", "أمن",
            "سيبراني", "ابتكار", "تطبيق", "إنترنت", "روبوت", "أتمتة", "حاسوب",
        ],
        "en": [
            {"title": "{topic}: Where We Stand", "bullets": [
                "What is real today and what is still hype",
                "The tools and platforms leading the shift",
                "The skills teams need to keep up",
            ]},
            {"title": "Why It Matters", "bullets": [
                "It changes how work gets done, not just the tools",
                "Costs drop fast once adoption starts",
                "Early experiments teach more than long debates",
            ]},
            {"title": "How It Works", "bullets": [
                "Data goes in, patterns come out, decisions follow",
                "Start with one narrow use case you can measure",
                "Connect the result back to a real workflow",
            ]},
            {"title": "Limits and Open Questions", "bullets": [
                "Quality depends on the data behind it",
                "Privacy, security and trust need clear rules",
                "The technology moves faster than the rules around it",
            ]},
            {"title": "Putting It to Work", "bullets": [
                "Pick a small task with clear success criteria",
                "Keep a human in the loop for high-stakes calls",
                "Review results monthly and expand only what works",
            ]},
        ],
        "fr": [
            {"title": "{topic} : où en sommes-nous", "bullets": [
                "Ce qui est réel aujourd'hui et ce qui reste une promesse",
                "Les outils et plateformes qui mènent le changement",
                "Les compétences dont les équipes ont besoin",
            ]},
            {"title": "Pourquoi c'est important", "bullets": [
                "Cela change la façon de travailler, pas seulement les outils",
                "Les coûts baissent vite dès que l'adoption démarre",
                "Une expérimentation courte apprend plus qu'un long débat",
            ]},
            {"title": "Comment cela fonctionne", "bullets": [
                "Des données en entrée, des tendances en sortie, des décisions ensuite",
                "Commencer par un cas d'usage étroit et mesurable",
                "Relier le résultat à un vrai processus de travail",
            ]},
            {"title": "Limites et questions ouvertes", "bullets": [
                "La qualité dépend des données derrière",
                "Confidentialité, sécurité et confiance demandent des règles claires",
                "La technologie avance plus vite que le cadre",
            ]},
            {"title": "Passer à la pratique", "bullets": [
                "Choisir une petite tâche avec des critères de réussite clairs",
                "Garder un humain dans la boucle pour les décisions sensibles",
                "Revoir les résultats chaque mois et élargir ce qui marche",
            ]},
        ],
        "ar": [
            {"title": "{topic}: أين نحن الآن", "bullets": [
                "ما هو واقعي اليوم وما هو مجرد ضجيج",
                "الأدوات والمنصات التي تقود التحول",
                "المهارات التي تحتاجها الفرق لمواكبة ذلك",
            ]},
            {"title": "لماذا هذا مهم", "bullets": [
                "يغيّر طريقة إنجاز العمل وليس الأدوات فقط",
                "التكاليف تنخفض بسرعة بمجرد بدء الاعتماد",
                "تجربة صغيرة تعلّم أكثر من نقاش طويل",
            ]},
            {"title": "كيف يشتغل الأمر", "bullets": [
                "بيانات تدخل، أنماط تظهر، وقرارات تتبعها",
                "ابدأ بحالة استخدام ضيقة وقابلة للقياس",
                "اربط النتيجة بسير عمل حقيقي",
            ]},
            {"title": "الحدود والأسئلة المفتوحة", "bullets": [
                "الجودة تعتمد على البيانات التي تقف خلفها",
                "الخصوصية والأمان والثقة تحتاج قواعد واضحة",
                "التقنية تتحرك أسرع من التنظيم الذي يحكمها",
            ]},
            {"title": "التطبيق العملي", "bullets": [
                "اختر مهمة صغيرة بمعايير نجاح واضحة",
                "أبقِ الإنسان في الحلقة عند القرارات الحساسة",
                "راجع النتائج شهرياً ووسّع ما ينجح فقط",
            ]},
        ],
    },
    "education": {
        "keywords": [
            "education", "learning", "school", "teaching", "student", "training",
            "university", "teacher", "curriculum", "literacy", "exam", "study",
            "éducation", "apprentissage", "école", "enseignement", "étudiant",
            "formation", "université", "professeur", "programme", "alphabétisation",
            "تعليم", "تعلّم", "مدرسة", "تدريس", "طالب", "طلاب", "تكوين", "جامعة",
            "أستاذ", "منهاج", "دراسة", "امتحان", "محو الأمية",
        ],
        "en": [
            {"title": "{topic}: The Starting Point", "bullets": [
                "What learners need most, and what they get today",
                "Where the gaps between school and work show up",
                "Who is already doing it differently",
            ]},
            {"title": "Why It Matters", "bullets": [
                "Learning shapes opportunity for a whole generation",
                "Skills age faster than curriculums",
                "Access is still the biggest barrier",
            ]},
            {"title": "How Learning Works", "bullets": [
                "Clear goals, small steps, regular feedback",
                "Practice beats passive listening every time",
                "Teachers need time and tools, not just mandates",
            ]},
            {"title": "What Gets in the Way", "bullets": [
                "Overloaded programmes with no room to go deep",
                "Assessment that rewards memory over thinking",
                "Unequal access to devices and connection",
            ]},
            {"title": "What Works", "bullets": [
                "Short lessons with immediate practice",
                "Peer learning and honest feedback",
                "Measure progress, not just final grades",
            ]},
        ],
        "fr": [
            {"title": "{topic} : le point de départ", "bullets": [
                "Ce dont les apprenants ont besoin, et ce qu'ils reçoivent",
                "Où apparaissent les écarts entre l'école et le travail",
                "Qui fait déjà autrement",
            ]},
            {"title": "Pourquoi c'est important", "bullets": [
                "L'apprentissage façonne les chances de toute une génération",
                "Les compétences vieillissent plus vite que les programmes",
                "L'accès reste la première barrière",
            ]},
            {"title": "Comment on apprend", "bullets": [
                "Des objectifs clairs, des étapes courtes, des retours réguliers",
                "La pratique bat l'écoute passive à chaque fois",
                "Les enseignants ont besoin de temps et d'outils",
            ]},
            {"title": "Ce qui bloque", "bullets": [
                "Des programmes surchargés sans place pour approfondir",
                "Une évaluation qui récompense la mémoire plutôt que la réflexion",
                "Un accès inégal aux appareils et à la connexion",
            ]},
            {"title": "Ce qui marche", "bullets": [
                "Des leçons courtes avec une pratique immédiate",
                "L'apprentissage entre pairs et des retours honnêtes",
                "Mesurer la progression, pas seulement la note finale",
            ]},
        ],
        "ar": [
            {"title": "{topic}: نقطة البداية", "bullets": [
                "ما يحتاجه المتعلمون أكثر، وما يحصلون عليه اليوم",
                "أين تظهر الفجوة بين المدرسة والعمل",
                "من الذي يعمل بطريقة مختلفة بالفعل",
            ]},
            {"title": "لماذا هذا مهم", "bullets": [
                "التعلّم يشكّل فرص جيل كامل",
                "المهارات تتقادم أسرع من المناهج",
                "الوصول العادل يبقى العقبة الأولى",
            ]},
            {"title": "كيف يشتغل التعلّم", "bullets": [
                "أهداف واضحة، خطوات صغيرة، وتغذية راجعة منتظمة",
                "التطبيق يتفوّق على الاستماع السلبي في كل مرة",
                "المدرّسون يحتاجون وقتاً وأدوات لا مجرد تعليمات",
            ]},
            {"title": "ما يعيق التقدّم", "bullets": [
                "برامج مكتظة لا تترك مجالاً للتعمّق",
                "تقييم يكافئ الحفظ بدل التفكير",
                "تفاوت في الوصول إلى الأجهزة والإنترنت",
            ]},
            {"title": "ما الذي ينجح فعلاً", "bullets": [
                "دروس قصيرة مع تطبيق مباشر",
                "تعلّم بين الأقران وملاحظات صادقة",
                "قياس التقدّم لا النقطة النهائية فقط",
            ]},
        ],
    },
    "health": {
        "keywords": [
            "health", "medicine", "medical", "nutrition", "fitness", "mental",
            "wellbeing", "wellness", "hospital", "doctor", "sleep", "disease",
            "vaccine", "diet", "stress", "therapy",
            "santé", "médecine", "nutrition", "sport", "mental", "bien-être",
            "hôpital", "médecin", "sommeil", "maladie", "vaccin", "régime", "stress",
            "صحة", "طب", "تغذية", "لياقة", "نفسي", "رفاهية", "مستشفى", "طبيب",
            "نوم", "مرض", "لقاح", "حمية", "توتر", "علاج",
        ],
        "en": [
            {"title": "{topic}: The Basics", "bullets": [
                "What the evidence actually says",
                "Who is affected and how often",
                "The simple habits that matter most",
            ]},
            {"title": "Why It Matters", "bullets": [
                "Small daily choices add up over years",
                "Prevention costs far less than treatment",
                "Good information is still hard to find",
            ]},
            {"title": "What Helps", "bullets": [
                "Consistent sleep, movement and real food",
                "Regular check-ups instead of waiting for pain",
                "Plans that fit your life, not someone else's",
            ]},
            {"title": "What Gets in the Way", "bullets": [
                "Conflicting advice and quick fixes online",
                "Time, cost and access to good care",
                "Starting too big and quitting in two weeks",
            ]},
            {"title": "Building the Habit", "bullets": [
                "Choose one change and keep it for a month",
                "Track it simply, on paper or on your phone",
                "Get support from someone who will notice",
            ]},
        ],
        "fr": [
            {"title": "{topic} : l'essentiel", "bullets": [
                "Ce que disent vraiment les données",
                "Qui est concerné et à quelle fréquence",
                "Les habitudes simples qui comptent le plus",
            ]},
            {"title": "Pourquoi c'est important", "bullets": [
                "Les petits choix quotidiens s'additionnent sur des années",
                "La prévention coûte bien moins que le traitement",
                "Les bonnes informations restent difficiles à trouver",
            ]},
            {"title": "Ce qui aide", "bullets": [
                "Un sommeil régulier, du mouvement et une vraie alimentation",
                "Des contrôles réguliers plutôt que d'attendre la douleur",
                "Des plans adaptés à votre vie, pas à celle des autres",
            ]},
            {"title": "Ce qui bloque", "bullets": [
                "Des conseils contradictoires et des solutions miracles",
                "Le temps, le coût et l'accès aux soins",
                "Commencer trop fort et abandonner en deux semaines",
            ]},
            {"title": "Ancrer l'habitude", "bullets": [
                "Choisir un seul changement et le tenir un mois",
                "Le suivre simplement, sur papier ou sur téléphone",
                "Être soutenu par quelqu'un qui le remarquera",
            ]},
        ],
        "ar": [
            {"title": "{topic}: الأساسيات", "bullets": [
                "ما تقوله الأدلة فعلاً",
                "من المتأثر وكم مرة",
                "العادات البسيطة التي تصنع الفرق الأكبر",
            ]},
            {"title": "لماذا هذا مهم", "bullets": [
                "الخيارات اليومية الصغيرة تتراكم على مدى سنوات",
                "الوقاية تكلّف أقل بكثير من العلاج",
                "المعلومة الصحيحة لا تزال صعبة المنال",
            ]},
            {"title": "ما الذي يساعد", "bullets": [
                "نوم منتظم وحركة يومية وطعام حقيقي",
                "فحوصات دورية بدل انتظار الألم",
                "خطط تناسب حياتك لا حياة الآخرين",
            ]},
            {"title": "ما يعيق ذلك", "bullets": [
                "نصائح متناقضة وحلول سريعة على الإنترنت",
                "الوقت والتكلفة والوصول إلى رعاية جيدة",
                "البداية بقوة ثم التوقف بعد أسبوعين",
            ]},
            {"title": "تثبيت العادة", "bullets": [
                "اختر تغييراً واحداً والتزم به شهراً",
                "تابعه ببساطة على ورقة أو هاتف",
                "احصل على دعم من شخص سيلاحظ الفرق",
            ]},
        ],
    },
    "environment": {
        "keywords": [
            "climate", "energy", "sustainability", "sustainable", "environment",
            "water", "solar", "wind", "pollution", "recycling", "agriculture",
            "biodiversity", "carbon", "green", "renewable", "waste",
            "climat", "énergie", "durable", "environnement", "eau", "solaire",
            "éolien", "pollution", "recyclage", "agriculture", "biodiversité",
            "carbone", "renouvelable", "déchets",
            "مناخ", "طاقة", "استدامة", "بيئة", "ماء", "شمسية", "رياح", "تلوث",
            "إعادة التدوير", "زراعة", "تنوع بيولوجي", "كربون", "متجددة", "نفايات",
        ],
        "en": [
            {"title": "{topic}: The Situation", "bullets": [
                "What the latest data shows",
                "Where the pressure is highest",
                "Who is moving first and why",
            ]},
            {"title": "Why It Matters", "bullets": [
                "The cost of waiting keeps rising",
                "Local decisions have regional effects",
                "Solutions exist; scale is the problem",
            ]},
            {"title": "How Progress Happens", "bullets": [
                "Measure the baseline before changing anything",
                "Start with the cheapest, fastest wins",
                "Make the good option the easy option",
            ]},
            {"title": "Obstacles", "bullets": [
                "Upfront cost against long-term savings",
                "Policy that changes with every government",
                "Coordination across sectors that rarely talk",
            ]},
            {"title": "What Works", "bullets": [
                "Clear targets with public reporting",
                "Small pilots that can grow into programmes",
                "Involving local communities from the start",
            ]},
        ],
        "fr": [
            {"title": "{topic} : la situation", "bullets": [
                "Ce que montrent les données les plus récentes",
                "Où la pression est la plus forte",
                "Qui avance en premier et pourquoi",
            ]},
            {"title": "Pourquoi c'est important", "bullets": [
                "Le coût de l'attente ne cesse d'augmenter",
                "Les décisions locales ont des effets régionaux",
                "Les solutions existent, l'échelle est le problème",
            ]},
            {"title": "Comment le progrès arrive", "bullets": [
                "Mesurer la situation de départ avant de changer",
                "Commencer par les gains les plus rapides",
                "Rendre la bonne option la plus simple",
            ]},
            {"title": "Les obstacles", "bullets": [
                "Le coût initial face aux économies à long terme",
                "Des politiques qui changent à chaque gouvernement",
                "La coordination entre secteurs qui se parlent peu",
            ]},
            {"title": "Ce qui fonctionne", "bullets": [
                "Des objectifs clairs avec un suivi public",
                "Des pilotes modestes qui deviennent des programmes",
                "Associer les communautés locales dès le départ",
            ]},
        ],
        "ar": [
            {"title": "{topic}: الوضع الحالي", "bullets": [
                "ما تُظهره أحدث البيانات",
                "أين يكون الضغط أكبر",
                "من يتحرك أولاً ولماذا",
            ]},
            {"title": "لماذا هذا مهم", "bullets": [
                "تكلفة الانتظار ترتفع باستمرار",
                "القرارات المحلية لها آثار إقليمية",
                "الحلول موجودة، والمشكلة في الحجم",
            ]},
            {"title": "كيف يتحقق التقدم", "bullets": [
                "قِس الوضع الحالي قبل أي تغيير",
                "ابدأ بأسرع المكاسب وأقلها تكلفة",
                "اجعل الخيار الجيد هو الخيار السهل",
            ]},
            {"title": "العوائق", "bullets": [
                "التكلفة الأولية مقابل الوفورات طويلة المدى",
                "سياسات تتغير مع كل حكومة",
                "تنسيق ضعيف بين قطاعات لا تتواصل",
            ]},
            {"title": "ما الذي ينجح", "bullets": [
                "أهداف واضحة مع تقارير علنية",
                "تجارب صغيرة قابلة للتوسّع إلى برامج",
                "إشراك المجتمعات المحلية من البداية",
            ]},
        ],
    },
    "society": {
        "keywords": [
            "culture", "history", "tourism", "art", "media", "social", "sport",
            "music", "language", "city", "youth", "migration", "politics", "heritage",
            "cinema", "tradition", "religion",
            "culture", "histoire", "tourisme", "art", "média", "société", "sport",
            "musique", "langue", "ville", "jeunesse", "migration", "politique",
            "patrimoine", "cinéma", "tradition",
            "ثقافة", "تاريخ", "سياحة", "فن", "إعلام", "مجتمع", "رياضة", "موسيقى",
            "لغة", "مدينة", "شباب", "هجرة", "سياسة", "تراث", "سينما", "تقليد",
        ],
        "en": [
            {"title": "{topic}: An Overview", "bullets": [
                "The story so far, in a few lines",
                "What makes it distinctive today",
                "Who shapes it and who follows",
            ]},
            {"title": "Why It Matters", "bullets": [
                "It connects identity with everyday life",
                "It carries value beyond the economy",
                "It changes with each generation",
            ]},
            {"title": "What Is Changing", "bullets": [
                "New audiences, new platforms, new habits",
                "Old institutions adapting, or not",
                "Local voices reaching further than before",
            ]},
            {"title": "Tensions", "bullets": [
                "Tradition against speed and scale",
                "Access for some, exclusion for others",
                "Funding that follows attention, not value",
            ]},
            {"title": "What Comes Next", "bullets": [
                "Support the makers, not just the events",
                "Keep the archive while welcoming the new",
                "Measure impact in more than visitor numbers",
            ]},
        ],
        "fr": [
            {"title": "{topic} : vue d'ensemble", "bullets": [
                "L'histoire jusqu'ici, en quelques lignes",
                "Ce qui le rend singulier aujourd'hui",
                "Qui le façonne et qui le suit",
            ]},
            {"title": "Pourquoi c'est important", "bullets": [
                "Cela relie l'identité à la vie quotidienne",
                "Cela porte une valeur qui dépasse l'économie",
                "Cela change avec chaque génération",
            ]},
            {"title": "Ce qui change", "bullets": [
                "Nouveaux publics, nouvelles plateformes, nouvelles habitudes",
                "Des institutions anciennes qui s'adaptent, ou pas",
                "Des voix locales qui portent plus loin qu'avant",
            ]},
            {"title": "Tensions", "bullets": [
                "La tradition face à la vitesse et à l'échelle",
                "De l'accès pour certains, de l'exclusion pour d'autres",
                "Un financement qui suit l'attention, pas la valeur",
            ]},
            {"title": "La suite", "bullets": [
                "Soutenir les créateurs, pas seulement les événements",
                "Garder la mémoire tout en accueillant le nouveau",
                "Mesurer l'impact autrement qu'en nombre de visiteurs",
            ]},
        ],
        "ar": [
            {"title": "{topic}: نظرة عامة", "bullets": [
                "الحكاية حتى الآن، في بضعة أسطر",
                "ما الذي يميّزه اليوم",
                "من يصنعه ومن يتبعه",
            ]},
            {"title": "لماذا هذا مهم", "bullets": [
                "يربط الهوية بالحياة اليومية",
                "يحمل قيمة تتجاوز الاقتصاد",
                "يتغير مع كل جيل",
            ]},
            {"title": "ما الذي يتغير", "bullets": [
                "جمهور جديد ومنصات جديدة وعادات جديدة",
                "مؤسسات قديمة تتكيّف أو لا تتكيّف",
                "أصوات محلية تصل أبعد من قبل",
            ]},
            {"title": "التوترات", "bullets": [
                "التقليد في مواجهة السرعة والحجم",
                "وصول للبعض واستبعاد للبعض الآخر",
                "تمويل يتبع الاهتمام لا القيمة",
            ]},
            {"title": "ما بعد ذلك", "bullets": [
                "دعم المبدعين لا الفعاليات فقط",
                "حفظ الذاكرة مع احتضان الجديد",
                "قياس الأثر بما هو أعمق من عدد الزوار",
            ]},
        ],
    },
    "general": {
        "keywords": [],
        "en": [
            {"title": "{topic}: An Introduction", "bullets": [
                "What it is and why people talk about it",
                "The main ideas, in plain language",
                "Where it fits in the bigger picture",
            ]},
            {"title": "Why It Matters", "bullets": [
                "It affects decisions people make every day",
                "It connects to work, money and time",
                "Ignoring it is rarely free",
            ]},
            {"title": "How It Works", "bullets": [
                "A few core principles explain most of it",
                "Simple examples make it easier to see",
                "Each part depends on the others",
            ]},
            {"title": "Challenges", "bullets": [
                "Too much information, too little time",
                "Good practice is not always obvious",
                "Progress is rarely a straight line",
            ]},
            {"title": "Where to Start", "bullets": [
                "Learn the basics before the details",
                "Try one small step this week",
                "Review what worked and repeat it",
            ]},
        ],
        "fr": [
            {"title": "{topic} : une introduction", "bullets": [
                "De quoi il s'agit et pourquoi on en parle",
                "Les idées principales, en langage simple",
                "Où cela se situe dans l'ensemble",
            ]},
            {"title": "Pourquoi c'est important", "bullets": [
                "Cela touche les décisions de tous les jours",
                "Cela rejoint le travail, l'argent et le temps",
                "L'ignorer n'est jamais gratuit",
            ]},
            {"title": "Comment cela fonctionne", "bullets": [
                "Quelques principes de base expliquent l'essentiel",
                "Des exemples simples rendent tout plus clair",
                "Chaque partie dépend des autres",
            ]},
            {"title": "Les défis", "bullets": [
                "Trop d'informations, trop peu de temps",
                "La bonne pratique n'est pas toujours évidente",
                "Le progrès n'est presque jamais une ligne droite",
            ]},
            {"title": "Par où commencer", "bullets": [
                "Apprendre les bases avant les détails",
                "Tenter un petit pas cette semaine",
                "Revoir ce qui a marché et le refaire",
            ]},
        ],
        "ar": [
            {"title": "{topic}: مقدمة", "bullets": [
                "ما هو ولماذا يتحدث عنه الناس",
                "الأفكار الأساسية بلغة بسيطة",
                "أين يقع في الصورة الكبيرة",
            ]},
            {"title": "لماذا هذا مهم", "bullets": [
                "يؤثر على قرارات الناس اليومية",
                "يرتبط بالعمل والمال والوقت",
                "تجاهله ليس مجانياً في الغالب",
            ]},
            {"title": "كيف يشتغل", "bullets": [
                "بضعة مبادئ أساسية تفسّر أغلبه",
                "أمثلة بسيطة تجعل الصورة أوضح",
                "كل جزء يعتمد على الآخر",
            ]},
            {"title": "التحديات", "bullets": [
                "معلومات كثيرة ووقت قليل",
                "الممارسة الجيدة ليست دائماً واضحة",
                "التقدّم نادراً ما يكون خطاً مستقيماً",
            ]},
            {"title": "من أين تبدأ", "bullets": [
                "تعلّم الأساسيات قبل التفاصيل",
                "جرّب خطوة صغيرة هذا الأسبوع",
                "راجع ما نجح وكرّره",
            ]},
        ],
    },
}


# --------------------------------------------------------------------------
# Deck rhythm: part names for section-break slides, and pull-quote lines
# --------------------------------------------------------------------------
PARTS = {
    "en": ["Context", "In practice"],
    "fr": ["Contexte", "En pratique"],
    "ar": ["السياق", "في التطبيق"],
}

QUOTES = {
    "en": [
        "The best deck does not say everything. It makes one thing impossible to forget.",
        "{topic} rewards the people who keep it simple.",
    ],
    "fr": [
        "Une bonne présentation ne dit pas tout. Elle rend une idée impossible à oublier.",
        "{topic} récompense ceux qui savent rester simples.",
    ],
    "ar": [
        "العرض الجيد لا يقول كل شيء، بل يجعل فكرة واحدة لا تُنسى.",
        "{topic} يكافئ من يحافظ على البساطة.",
    ],
}
