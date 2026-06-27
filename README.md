# Medical Neo4j Knowledge Graph

一个基于 Neo4j 知识图谱的医疗智能问答系统，支持疾病关系查询、症状反查和多轮对话。系统通过结构化知识图谱检索与 LLM 生成相结合，提供精准的医疗信息查询服务。

## 系统架构

```mermaid
graph TB
    A[用户输入医疗问题] --> B[前端界面 React + Vite]
    B --> C[FastAPI 后端]
    
    C --> D[会话管理 ConversationStore]
    D --> E[SQLite 存储历史对话]
    D --> F[记忆上下文管理]
    
    F --> G[问题规划器 QuestionPlanner]
    G --> H{意图识别}
    
    H -->|症状反查| I[Symptom Reverse Query]
    H -->|疾病关系| J[Disease Relations Query]
    H -->|疾病概览| K[Disease Overview Query]
    H -->|未知意图| L[LLM 通用回答]
    
    I --> M[图谱服务 GraphService]
    J --> M
    K --> M
    
    M --> N[Neo4j 知识图谱]
    N --> O[Cypher 查询执行]
    
    O --> P{图谱匹配成功?}
    P -->|是| Q[结构化结果 + 证据]
    P -->|否| L
    
    Q --> R[LLM Client]
    L --> R
    
    R --> S[GPT 模型生成回答]
    S --> T[结构化答案组装]
    
    T --> U[返回前端展示]
    U --> V[知识图谱可视化]
    U --> W[自然语言回答]
    U --> X[证据卡片]
    
    style B fill:#61DAFB,color:#fff
    style C fill:#009688,color:#fff
    style N fill:#4A90E2,color:#fff
    style R fill:#FF6B6B,color:#fff
    style G fill:#FFA500,color:#fff
    style D fill:#50C878,color:#fff
```

### 知识图谱数据模型

```mermaid
graph LR
    D[Disease 疾病<br/>8808条] --> S[Symptom 症状<br/>HAS_SYMPTOM]
    D --> C[Check 检查<br/>NEED_CHECK]
    D --> Dept[Department 科室<br/>BELONGS_TO]
    D --> Drug1[Drug 推荐药<br/>RECOMMEND_DRUG]
    D --> Drug2[Drug 常用药<br/>COMMON_DRUG]
    D --> DrugDetail[DrugDetail 药品详情<br/>DRUG_DETAIL]
    D --> Food1[Food 宜吃<br/>DO_EAT]
    D --> Food2[Food 忌吃<br/>NO_EAT]
    D --> Recipe[Recipe 推荐食谱<br/>RECOMMEND_EAT]
    D --> Comp[Complication 并发症<br/>ACOMPANY_WITH]
    D --> Cure[CureWay 治疗方式<br/>CURE_WAY]
    
    style D fill:#27c5d8,color:#fff
    style S fill:#f08db3,color:#fff
    style C fill:#f2c14e,color:#fff
    style Drug1 fill:#7eb6ff,color:#fff
    style Drug2 fill:#7eb6ff,color:#fff
    style Food1 fill:#8fd19e,color:#fff
    style Food2 fill:#8fd19e,color:#fff
```

**数据规模**：
- 疾病节点：8808 条
- 目标节点：38172 个
- 关系总数：459768 条

### 查询意图类型

#### 🔄 Symptom Reverse（症状反查）
用户输入症状，系统反查可能相关的疾病

**示例查询**：
```
"咳嗽、发热可能是什么病？"
```

**Cypher 查询**：
```cypher
MATCH (d:Disease)-[:HAS_SYMPTOM]->(s:Symptom)
WHERE s.name IN ['咳嗽', '发热']
RETURN d.name, collect(s.name) AS matchedSymptoms
ORDER BY count(s) DESC
```

#### 🔗 Disease Relations（疾病关系查询）
查询疾病的特定关系（症状、检查、药物等）

**示例查询**：
```
"百日咳有什么症状和推荐药？"
```

**Cypher 查询**：
```cypher
MATCH (d:Disease {name:'百日咳'})-[r:HAS_SYMPTOM|RECOMMEND_DRUG]->(n)
RETURN type(r), n.name
```

#### 📊 Disease Overview（疾病概览）
查询疾病的全面信息

**示例查询**：
```
"肺炎是什么？"
```

**返回信息**：
- 症状表现
- 检查项目
- 推荐药物
- 就诊科室
- 饮食建议
- 并发症

### 核心组件说明

#### 🎯 QuestionPlanner（问题规划器）
**职责**：解析用户问题，识别查询意图和实体

**能力**：
- 症状实体识别（咳嗽、发热、头痛等）
- 疾病名称提取（百日咳、肺炎、糖尿病等）
- 关系关键词匹配（症状、检查、药物、科室）
- 多轮对话上下文管理（记忆机制）

**意图类型**：
- `symptom_reverse`: 症状反查疾病
- `disease_relations`: 疾病特定关系查询
- `disease_overview`: 疾病全面概览
- `unknown`: 未识别意图（降级到 LLM）

#### 🔍 GraphService（图谱服务）
**职责**：执行 Cypher 查询，返回结构化结果

**能力**：
- 症状反查（多症状匹配评分）
- 疾病关系查询（可指定关系类型）
- 疾病概览查询（多维度信息聚合）
- 图谱可视化数据生成（节点 + 边）

**降噪处理**：
- 过滤噪声术语（如错误的作者名）
- 限制返回数量（防止前端过载）
- 关系标签中文化

#### 💬 ConversationStore（会话管理）
**职责**：管理对话历史和记忆上下文

**能力**：
- Session 创建和管理
- 消息历史存储（SQLite）
- 记忆上下文提取（最近对话摘要）
- 多轮对话实体关联（"它"、"这个病"）

#### 🤖 LLM Client（大语言模型客户端）
**职责**：生成自然语言回答

**能力**：
- 结构化回答生成（分点论述）
- 证据引用组装（知识图谱证据 + LLM 生成）
- 医疗免责声明添加
- 流式输出支持（SSE）

### 多轮对话记忆机制

```mermaid
sequenceDiagram
    participant U as 用户
    participant Q as QuestionPlanner
    participant M as Memory
    participant G as GraphService
    participant L as LLM
    
    U->>Q: "百日咳有什么症状？"
    Q->>G: Disease Relations Query
    G->>L: 症状证据
    L->>U: "百日咳的症状包括咳嗽..."
    Note over M: 记忆存储: 百日咳
    
    U->>Q: "它怎么治疗？"
    Q->>M: 检查记忆上下文
    M->>Q: "百日咳"
    Q->>Q: 替换: "百日咳怎么治疗？"
    Q->>G: Disease Relations Query
    G->>L: 治疗方式证据
    L->>U: "百日咳的治疗方式包括..."
```

**记忆机制特点**：
- ✅ 自动提取对话中的疾病实体
- ✅ 识别代词引用（"它"、"这个病"、"该病"）
- ✅ 自动补全当前问题的疾病名称
- ✅ 支持连续追问同一疾病的不同维度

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
