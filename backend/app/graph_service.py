from collections import defaultdict
from typing import Any

from neo4j import GraphDatabase

from backend.app.question_planner import QuestionPlan


RELATION_LABELS = {
    "HAS_SYMPTOM": "症状",
    "NEED_CHECK": "检查",
    "RECOMMEND_DRUG": "推荐药",
    "COMMON_DRUG": "常用药",
    "DO_EAT": "宜吃",
    "NO_EAT": "忌吃",
    "RECOMMEND_EAT": "推荐食谱",
    "BELONGS_TO": "就诊科室",
    "ACOMPANY_WITH": "并发症",
    "CURE_WAY": "治疗方式",
    "DRUG_DETAIL": "药品详情",
}

RELATION_COLORS = {
    "Disease": "#27c5d8",
    "Symptom": "#f08db3",
    "Check": "#f2c14e",
    "Drug": "#7eb6ff",
    "DrugDetail": "#8bd5ff",
    "Food": "#8fd19e",
    "Recipe": "#b99cff",
    "Department": "#86d1c8",
    "Complication": "#f6a17a",
    "CureWay": "#ff8d8d",
}

NOISE_TERMS = {"闫鹏辉", "毓卓"}


class GraphService:
    def __init__(self, uri: str, user: str, password: str, database: str):
        self.database = database
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self) -> None:
        self.driver.close()

    def answer_plan(self, plan: QuestionPlan) -> dict[str, Any]:
        if plan.intent == "symptom_reverse":
            return self._answer_symptom_reverse(plan)
        if plan.intent == "disease_relations":
            return self._answer_disease_relations(plan)
        if plan.intent == "disease_overview":
            return self._answer_disease_overview(plan)
        return {
            "title": "暂未识别问题",
            "summary": "知识图谱未命中明确实体或关系，将使用中转 API 生成通用回答。",
            "sections": [],
            "evidence": [],
            "graph": {"nodes": [], "edges": []},
            "graph_matched": False,
        }

    def overview_graph(self) -> dict[str, Any]:
        query = """
        MATCH (n)
        WITH labels(n)[0] AS label, count(*) AS count
        ORDER BY count DESC
        WITH collect({label: label, count: count}) AS labels
        MATCH ()-[r]->()
        WITH labels, type(r) AS rel, count(*) AS count
        ORDER BY count DESC
        RETURN labels, collect({type: rel, count: count}) AS relationships
        """
        with self.driver.session(database=self.database) as session:
            record = session.run(query).single()
        labels = record["labels"] if record else []
        relationships = record["relationships"] if record else []

        nodes = [
            {
                "id": f"Overview:{item['label']}",
                "name": f"{item['label']}\n{item['count']}",
                "label": item["label"],
                "symbolSize": 34 + min(42, item["count"] ** 0.35),
                "itemStyle": {"color": RELATION_COLORS.get(item["label"], "#bac7d8")},
            }
            for item in labels
            if item["label"]
        ]
        edges = []
        for item in relationships:
            rel_type = item["type"]
            source_label, target_label = overview_relation_labels(rel_type)
            edges.append(
                {
                    "id": f"Overview:{rel_type}",
                    "source": f"Overview:{source_label}",
                    "target": f"Overview:{target_label}",
                    "label": f"{rel_type} · {item['count']}",
                }
            )
        return {"nodes": nodes, "edges": edges}

    def _answer_disease_relations(self, plan: QuestionPlan) -> dict[str, Any]:
        relationships = [rel for rel in plan.relationships if rel in RELATION_LABELS]
        query = """
        MATCH (d:Disease {name: $name})-[r]->(n)
        WHERE type(r) IN $relationships
        RETURN d, type(r) AS relation, labels(n)[0] AS label, n.name AS target
        ORDER BY relation, target
        LIMIT 160
        """
        with self.driver.session(database=self.database) as session:
            rows = [dict(record) for record in session.run(query, name=plan.entity, relationships=relationships)]
        return self._format_disease_rows(plan.entity or "", rows)

    def _answer_disease_overview(self, plan: QuestionPlan) -> dict[str, Any]:
        query = """
        MATCH (d:Disease {name: $name})
        OPTIONAL MATCH (d)-[r]->(n)
        WHERE type(r) IN ["HAS_SYMPTOM", "NEED_CHECK", "RECOMMEND_DRUG", "BELONGS_TO", "NO_EAT"]
        RETURN d, type(r) AS relation, labels(n)[0] AS label, n.name AS target
        ORDER BY relation, target
        LIMIT 180
        """
        with self.driver.session(database=self.database) as session:
            rows = [dict(record) for record in session.run(query, name=plan.entity)]
        return self._format_disease_rows(plan.entity or "", rows)

    def _answer_symptom_reverse(self, plan: QuestionPlan) -> dict[str, Any]:
        query = """
        MATCH (d:Disease)-[:HAS_SYMPTOM]->(s:Symptom)
        WHERE s.name IN $symptoms
        WITH d, collect(DISTINCT s.name) AS matchedSymptoms, count(DISTINCT s) AS score
        RETURN d.name AS disease, d.desc AS desc, matchedSymptoms, score
        ORDER BY score DESC, disease
        LIMIT 20
        """
        with self.driver.session(database=self.database) as session:
            rows = [dict(record) for record in session.run(query, symptoms=plan.symptoms)]

        nodes = []
        edges = []
        seen = set()
        for symptom in plan.symptoms:
            add_node(nodes, seen, f"Symptom:{symptom}", symptom, "Symptom")
        for row in rows:
            disease = row["disease"]
            add_node(nodes, seen, f"Disease:{disease}", disease, "Disease")
            for symptom in row["matchedSymptoms"]:
                edges.append(
                    {
                        "id": f"{disease}-HAS_SYMPTOM-{symptom}",
                        "source": f"Disease:{disease}",
                        "target": f"Symptom:{symptom}",
                        "label": "HAS_SYMPTOM",
                    }
                )

        sections = [
            {
                "heading": "可能相关疾病",
                "items": [
                    f"{row['disease']}：匹配症状 {', '.join(row['matchedSymptoms'])}"
                    for row in rows[:10]
                ],
            }
        ]
        return {
            "title": f"{'、'.join(plan.symptoms)} 相关疾病",
            "summary": f"根据症状关系，找到 {len(rows)} 个可能相关疾病。结果仅用于知识库检索展示，不作为诊断依据。",
            "sections": sections,
            "evidence": [
                {"title": row["disease"], "text": row.get("desc") or "", "type": "Disease"}
                for row in rows[:8]
            ],
            "graph": {"nodes": nodes, "edges": edges},
            "graph_matched": bool(rows),
        }

    def _format_disease_rows(self, disease_name: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
        grouped: dict[str, list[str]] = defaultdict(list)
        disease_props = {}
        for row in rows:
            disease = row.get("d")
            if disease and not disease_props:
                disease_props = dict(disease)
            relation = row.get("relation")
            target = row.get("target")
            if relation and target and target not in NOISE_TERMS and target not in grouped[relation]:
                grouped[relation].append(target)

        nodes = []
        edges = []
        seen = set()
        add_node(nodes, seen, f"Disease:{disease_name}", disease_name, "Disease")
        for row in rows:
            relation = row.get("relation")
            target = row.get("target")
            label = row.get("label")
            if not relation or not target or not label or target in NOISE_TERMS:
                continue
            target_id = f"{label}:{target}"
            add_node(nodes, seen, target_id, target, label)
            edges.append(
                {
                    "id": f"{disease_name}-{relation}-{target}",
                    "source": f"Disease:{disease_name}",
                    "target": target_id,
                    "label": relation,
                }
            )

        sections = [
            {"heading": RELATION_LABELS.get(relation, relation), "items": values[:16]}
            for relation, values in grouped.items()
        ]
        summary = disease_props.get("desc") or f"已从知识图谱中检索到 {disease_name} 的相关关系。"
        evidence = [
            {"title": disease_name, "text": summary, "type": "Disease"},
            *[
                {"title": section["heading"], "text": "、".join(section["items"]), "type": "GraphRelation"}
                for section in sections[:8]
            ],
        ]
        return {
            "title": disease_name,
            "summary": summary,
            "sections": sections,
            "evidence": evidence,
            "graph": {"nodes": nodes, "edges": edges},
            "graph_matched": bool(rows),
        }


def add_node(nodes: list[dict[str, Any]], seen: set[str], node_id: str, name: str, label: str) -> None:
    if node_id in seen:
        return
    seen.add(node_id)
    nodes.append(
        {
            "id": node_id,
            "name": name,
            "label": label,
            "symbolSize": 54 if label == "Disease" else 38,
            "itemStyle": {"color": RELATION_COLORS.get(label, "#bac7d8")},
        }
    )


def overview_relation_labels(rel_type: str) -> tuple[str, str]:
    targets = {
        "HAS_SYMPTOM": "Symptom",
        "NEED_CHECK": "Check",
        "BELONGS_TO": "Department",
        "CURE_WAY": "CureWay",
        "COMMON_DRUG": "Drug",
        "RECOMMEND_DRUG": "Drug",
        "DRUG_DETAIL": "DrugDetail",
        "DO_EAT": "Food",
        "NO_EAT": "Food",
        "RECOMMEND_EAT": "Recipe",
        "ACOMPANY_WITH": "Complication",
    }
    return "Disease", targets.get(rel_type, "Disease")
