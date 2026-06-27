from pathlib import Path


source = Path(__file__).resolve().parents[1] / "src" / "KnowledgeGraph.tsx"
text = source.read_text(encoding="utf-8")

assert "ResizeObserver" in text, "手机端图谱在抽屉打开后需要监听容器尺寸变化并触发 chart.resize()"
assert ".resize()" in text, "图谱容器尺寸变化后必须调用 ECharts resize，否则手机端可能显示空白"
