DISEASE_PROPERTIES = [
    "desc",
    "category",
    "prevent",
    "cause",
    "yibao_status",
    "get_prob",
    "get_way",
    "easy_get",
    "cure_lasttime",
    "cured_prob",
    "cost_money",
]

RELATION_MAPPINGS = [
    ("symptom", "Symptom", "HAS_SYMPTOM"),
    ("check", "Check", "NEED_CHECK"),
    ("cure_department", "Department", "BELONGS_TO"),
    ("cure_way", "CureWay", "CURE_WAY"),
    ("common_drug", "Drug", "COMMON_DRUG"),
    ("recommand_drug", "Drug", "RECOMMEND_DRUG"),
    ("drug_detail", "DrugDetail", "DRUG_DETAIL"),
    ("do_eat", "Food", "DO_EAT"),
    ("not_eat", "Food", "NO_EAT"),
    ("recommand_eat", "Recipe", "RECOMMEND_EAT"),
    ("acompany", "Complication", "ACOMPANY_WITH"),
]


def normalize_name(value):
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def unique_names(values):
    if not values:
        return []
    seen = set()
    names = []
    for value in values:
        name = normalize_name(value)
        if name and name not in seen:
            seen.add(name)
            names.append(name)
    return names


def disease_id(raw):
    value = raw.get("_id")
    if isinstance(value, dict):
        return normalize_name(value.get("$oid"))
    return normalize_name(value)


def build_graph_records(raw):
    disease_name = normalize_name(raw.get("name"))
    if not disease_name:
        raise ValueError("Disease record is missing a non-empty name")

    disease = {"id": disease_id(raw), "name": disease_name}
    for key in DISEASE_PROPERTIES:
        value = raw.get(key)
        if value is not None:
            disease[key] = value

    node_keys = set()
    nodes = []
    relationships = []

    for source_field, label, relationship_type in RELATION_MAPPINGS:
        for target_name in unique_names(raw.get(source_field)):
            node_key = (label, target_name)
            if node_key not in node_keys:
                node_keys.add(node_key)
                nodes.append({"label": label, "name": target_name})
            relationships.append(
                {
                    "type": relationship_type,
                    "target_label": label,
                    "target_name": target_name,
                }
            )

    return {
        "disease": disease,
        "nodes": nodes,
        "relationships": relationships,
    }
