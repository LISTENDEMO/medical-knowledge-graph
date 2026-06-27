from pathlib import Path


source = Path(__file__).resolve().parents[1] / "src" / "KnowledgeGraph.tsx"
text = source.read_text(encoding="utf-8")

assert "layout: 'force'" not in text, "知识图谱不应使用 force 布局，提问后会持续重算并快速跳动"
assert "requestAnimationFrame" not in text, "知识图谱不应使用 requestAnimationFrame 高频刷新高亮样式"
assert "layout: 'circular'" in text, "知识图谱应使用稳定布局，避免回答生成后节点快速跳动"
