from dataclasses import dataclass, field


RELATION_KEYWORDS = [
    ("HAS_SYMPTOM", ("症状", "表现", "体征")),
    ("NEED_CHECK", ("检查", "化验", "检测", "检验")),
    ("RECOMMEND_DRUG", ("推荐药", "推荐什么药", "用什么药", "吃什么药", "药物", "治疗药")),
    ("COMMON_DRUG", ("常用药",)),
    ("DO_EAT", ("宜吃", "能吃", "适合吃")),
    ("NO_EAT", ("不能吃", "忌吃", "禁忌", "不可以吃")),
    ("RECOMMEND_EAT", ("食谱", "推荐吃", "饮食")),
    ("BELONGS_TO", ("科室", "挂什么科", "哪个科")),
    ("ACOMPANY_WITH", ("并发症", "伴随", "并发")),
    ("CURE_WAY", ("怎么治", "治疗方式", "治疗方法")),
]

KNOWN_DISEASE_HINTS = [
    "百日咳",
    "肺炎",
    "苯中毒",
    "肺气肿",
    "糖尿病",
    "高血压",
]

KNOWN_SYMPTOMS = [
    "咳嗽",
    "低热",
    "胸闷",
    "呼吸困难",
    "抽搐",
    "头痛",
    "恶心",
    "胸痛",
    "发热",
    "乏力",
]


@dataclass
class QuestionPlan:
    intent: str
    entity: str | None = None
    relationships: list[str] = field(default_factory=list)
    symptoms: list[str] = field(default_factory=list)
    question: str = ""


def plan_question(question: str) -> QuestionPlan:
    text = question.strip()
    symptoms = [symptom for symptom in KNOWN_SYMPTOMS if symptom in text]
    if symptoms and any(keyword in text for keyword in ("可能", "什么病", "哪些病", "疾病")):
        return QuestionPlan(intent="symptom_reverse", symptoms=symptoms, question=text)

    disease = extract_disease_name(text)
    relationships = extract_relationships(text)
    if disease and relationships:
        return QuestionPlan(
            intent="disease_relations",
            entity=disease,
            relationships=relationships,
            question=text,
        )
    if disease:
        return QuestionPlan(intent="disease_overview", entity=disease, question=text)
    return QuestionPlan(intent="unknown", question=text)


def apply_memory_context(question: str, memory: str) -> str:
    text = question.strip()
    if not memory:
        return text
    if extract_disease_name(text) in KNOWN_DISEASE_HINTS:
        return text
    for disease in sorted(KNOWN_DISEASE_HINTS, key=len, reverse=True):
        if disease in memory and disease not in text:
            if any(word in text for word in ("它", "这个病", "该病", "还", "那", "这种病")):
                return f"{disease}{text}"
    return text


def extract_disease_name(text: str) -> str | None:
    for disease in sorted(KNOWN_DISEASE_HINTS, key=len, reverse=True):
        if disease in text:
            return disease

    stop_words = [
        "有什么症状",
        "有哪些症状",
        "需要做什么检查",
        "推荐什么药",
        "不能吃什么",
        "可以吃什么",
        "挂什么科",
        "怎么治疗",
        "是什么",
        "？",
        "?",
    ]
    candidate = text
    for word in stop_words:
        candidate = candidate.replace(word, "")
    candidate = candidate.strip(" ，,。")
    return candidate or None


def extract_relationships(text: str) -> list[str]:
    relationships = []
    for relation, keywords in RELATION_KEYWORDS:
        if any(keyword in text for keyword in keywords):
            relationships.append(relation)
    return relationships
