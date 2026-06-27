from pathlib import Path


source = Path(__file__).resolve().parents[1] / "src" / "KnowledgeGraph.tsx"
text = source.read_text(encoding="utf-8")

assert "}, [nodes.length]);" in text, (
    "KnowledgeGraph 首次 nodes 为空时不会渲染 canvas；nodes 后续加载出来后，"
    "初始化 ECharts 的 effect 必须依赖 nodes.length 再执行一次"
)
