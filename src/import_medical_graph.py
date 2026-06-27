import argparse
import json
import os
from collections import Counter, defaultdict
from pathlib import Path

from src.graph_builder import RELATION_MAPPINGS, build_graph_records

try:
    from neo4j import GraphDatabase
except ImportError:
    GraphDatabase = None


NODE_LABELS = sorted({label for _, label, _ in RELATION_MAPPINGS})
RELATIONSHIP_PAIRS = sorted({(label, rel_type) for _, label, rel_type in RELATION_MAPPINGS})


def iter_json_lines(path, encoding="utf-8"):
    with Path(path).open("r", encoding=encoding) as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at line {line_number}: {exc}") from exc


def collect_graph_stats(path, encoding="utf-8", limit=None):
    labels = defaultdict(set)
    rel_types = Counter()
    target_nodes = set()
    disease_count = 0
    relationship_count = 0

    for raw in iter_json_lines(path, encoding):
        records = build_graph_records(raw)
        disease_count += 1
        for node in records["nodes"]:
            labels[node["label"]].add(node["name"])
            target_nodes.add((node["label"], node["name"]))
        for relationship in records["relationships"]:
            rel_types[relationship["type"]] += 1
            relationship_count += 1
        if limit and disease_count >= limit:
            break

    return {
        "diseases": disease_count,
        "unique_target_nodes": len(target_nodes),
        "relationships": relationship_count,
        "labels": {label: len(names) for label, names in labels.items()},
        "relationship_types": dict(rel_types),
    }


def batched(iterable, size):
    batch = []
    for item in iterable:
        batch.append(item)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch


def create_constraints(session):
    session.run(
        "CREATE CONSTRAINT disease_name IF NOT EXISTS "
        "FOR (n:Disease) REQUIRE n.name IS UNIQUE"
    )
    for label in NODE_LABELS:
        session.run(
            f"CREATE CONSTRAINT {label.lower()}_name IF NOT EXISTS "
            f"FOR (n:{label}) REQUIRE n.name IS UNIQUE"
        )


def clear_graph(session):
    session.run("MATCH (n) DETACH DELETE n")


def import_batch(session, rows):
    diseases = [row["disease"] for row in rows]
    session.run(
        """
        UNWIND $rows AS row
        MERGE (d:Disease {name: row.name})
        SET d += row
        """,
        rows=diseases,
    )

    edges_by_pair = {(label, rel_type): [] for label, rel_type in RELATIONSHIP_PAIRS}
    for row in rows:
        disease_name = row["disease"]["name"]
        for relationship in row["relationships"]:
            pair = (relationship["target_label"], relationship["type"])
            edges_by_pair[pair].append(
                {
                    "disease_name": disease_name,
                    "target_name": relationship["target_name"],
                }
            )

    for (label, rel_type), edges in edges_by_pair.items():
        if not edges:
            continue
        session.run(
            f"""
            UNWIND $rows AS row
            MATCH (d:Disease {{name: row.disease_name}})
            MERGE (n:{label} {{name: row.target_name}})
            MERGE (d)-[:{rel_type}]->(n)
            """,
            rows=edges,
        )


def import_graph(path, uri, user, password, database=None, encoding="utf-8", batch_size=500, limit=None, clear=False):
    if GraphDatabase is None:
        raise RuntimeError("Missing dependency: install the neo4j package first.")

    driver = GraphDatabase.driver(uri, auth=(user, password))
    imported = 0
    try:
        with driver.session(database=database) if database else driver.session() as session:
            if clear:
                clear_graph(session)
            create_constraints(session)
            records = (build_graph_records(raw) for raw in iter_json_lines(path, encoding))
            for batch in batched(records, batch_size):
                if limit:
                    remaining = limit - imported
                    if remaining <= 0:
                        break
                    batch = batch[:remaining]
                import_batch(session, batch)
                imported += len(batch)
                print(f"Imported {imported} disease records")
                if limit and imported >= limit:
                    break
    finally:
        driver.close()
    return imported


def parse_args():
    parser = argparse.ArgumentParser(description="Import medical.json into Neo4j as a medical knowledge graph.")
    parser.add_argument("--file", default="medical.json", help="JSON Lines file to import.")
    parser.add_argument("--encoding", default="utf-8", help="Input file encoding. Use gb18030 for GBK files.")
    parser.add_argument("--uri", default=os.getenv("NEO4J_URI", "bolt://localhost:7687"))
    parser.add_argument("--user", default=os.getenv("NEO4J_USER", "neo4j"))
    parser.add_argument("--password", default=os.getenv("NEO4J_PASSWORD"))
    parser.add_argument("--database", default=os.getenv("NEO4J_DATABASE"))
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--clear", action="store_true", help="Delete all existing nodes before importing.")
    parser.add_argument("--dry-run", action="store_true", help="Only print graph statistics; do not connect to Neo4j.")
    return parser.parse_args()


def main():
    args = parse_args()
    if args.dry_run:
        stats = collect_graph_stats(args.file, args.encoding, args.limit)
        print(json.dumps(stats, ensure_ascii=False, indent=2))
        return

    if not args.password:
        raise SystemExit("Set --password or NEO4J_PASSWORD before importing.")

    imported = import_graph(
        path=args.file,
        uri=args.uri,
        user=args.user,
        password=args.password,
        database=args.database,
        encoding=args.encoding,
        batch_size=args.batch_size,
        limit=args.limit,
        clear=args.clear,
    )
    print(f"Done. Imported {imported} disease records.")


if __name__ == "__main__":
    main()
