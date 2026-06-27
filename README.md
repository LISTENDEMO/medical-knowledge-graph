# Medical Neo4j Knowledge Graph

This project imports `medical.json` into Neo4j as a medical knowledge graph.

## Data Model

Main node labels:

- `Disease`
- `Symptom`
- `Check`
- `Department`
- `CureWay`
- `Drug`
- `DrugDetail`
- `Food`
- `Recipe`
- `Complication`

Relationship types:

- `(:Disease)-[:HAS_SYMPTOM]->(:Symptom)`
- `(:Disease)-[:NEED_CHECK]->(:Check)`
- `(:Disease)-[:BELONGS_TO]->(:Department)`
- `(:Disease)-[:CURE_WAY]->(:CureWay)`
- `(:Disease)-[:COMMON_DRUG]->(:Drug)`
- `(:Disease)-[:RECOMMEND_DRUG]->(:Drug)`
- `(:Disease)-[:DRUG_DETAIL]->(:DrugDetail)`
- `(:Disease)-[:DO_EAT]->(:Food)`
- `(:Disease)-[:NO_EAT]->(:Food)`
- `(:Disease)-[:RECOMMEND_EAT]->(:Recipe)`
- `(:Disease)-[:ACOMPANY_WITH]->(:Complication)`

## Install

```powershell
python -m pip install -r requirements.txt
```

## Check Data Before Import

```powershell
python -m src.import_medical_graph --file medical.json --dry-run
```

Expected current scale:

```text
Disease records: 8808
Unique target nodes: 38172
Relationships: 459768
```

## Import Into Neo4j

Start Neo4j first. Then run:

```powershell
$env:NEO4J_PASSWORD="your-password"
python -m src.import_medical_graph --file medical.json --uri bolt://localhost:7687 --user neo4j
```

To clear the current database before importing:

```powershell
$env:NEO4J_PASSWORD="your-password"
python -m src.import_medical_graph --file medical.json --uri bolt://localhost:7687 --user neo4j --clear
```

For a small test import:

```powershell
$env:NEO4J_PASSWORD="your-password"
python -m src.import_medical_graph --file medical.json --limit 20
```

If your source file is GBK/GB18030 encoded:

```powershell
python -m src.import_medical_graph --file medical2.json --encoding gb18030 --dry-run
```

## Browser Queries

Show the graph around one disease:

```cypher
MATCH p=(d:Disease {name:"百日咳"})-[r]->(n)
RETURN p
LIMIT 100;
```

Find diseases by symptom:

```cypher
MATCH (d:Disease)-[:HAS_SYMPTOM]->(:Symptom {name:"咳嗽"})
RETURN d.name, d.desc
LIMIT 20;
```

Find recommended drugs:

```cypher
MATCH (:Disease {name:"百日咳"})-[:RECOMMEND_DRUG]->(drug:Drug)
RETURN drug.name
ORDER BY drug.name;
```

Find checks and departments:

```cypher
MATCH (:Disease {name:"百日咳"})-[r:NEED_CHECK|BELONGS_TO]->(n)
RETURN type(r) AS relation, n.name AS name
ORDER BY relation, name;
```

## Run Tests

```powershell
python -m unittest discover
```

## Run The QA Web App

Install backend dependencies:

```powershell
python -m pip install -r backend/requirements.txt
```

Install frontend dependencies:

```powershell
cd frontend
npm install
cd ..
```

Start the backend API:

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Start the frontend in another terminal:

```powershell
cd frontend
npm run dev
```

Open:

```text
http://127.0.0.1:5173/
```

Set your OpenAI-compatible relay in `.env`:

```text
LLM_BASE_URL=https://your-relay.example.com/v1
LLM_API_KEY=your-api-key
LLM_MODEL=gpt-4o-mini
```
