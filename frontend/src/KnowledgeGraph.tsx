import { useEffect, useMemo, useRef } from 'react';
import * as echarts from 'echarts';
import type { GraphEdge, GraphNode } from './types';

type Props = {
  nodes: GraphNode[];
  edges: GraphEdge[];
  focusNodeIds?: string[];
};

export function KnowledgeGraph({ nodes, edges, focusNodeIds = [] }: Props) {
  const ref = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);
  const focusSet = useMemo(() => new Set(focusNodeIds), [focusNodeIds]);

  const option = useMemo(() => {
    return {
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'item',
        formatter: (params: { data?: { name?: string; label?: string } }) => {
          const data = params.data;
          if (!data) return '';
          return `${data.name || ''}<br/>${data.label || ''}`;
        },
      },
      series: [
        {
          type: 'graph',
          layout: 'circular',
          roam: true,
          draggable: true,
          circular: {
            rotateLabel: false,
          },
          data: nodes.map((node) => {
            const focused = focusSet.has(node.id);
            const baseSize = node.symbolSize ?? 36;
            return {
              ...node,
              symbolSize: focused ? baseSize + 5 : baseSize,
              itemStyle: {
                ...(node.itemStyle ?? {}),
                borderColor: focused ? '#f4fff8' : 'rgba(238, 248, 255, 0.28)',
                borderWidth: focused ? 3 : 1,
                shadowBlur: focused ? 7 : 0,
                shadowColor: focused ? 'rgba(137, 217, 190, 0.32)' : 'transparent',
              },
              category: node.label,
              label: {
                show: true,
                color: '#f7fffb',
                fontSize: node.label === 'Disease' ? 13 : 11,
                fontWeight: focused || node.label === 'Disease' ? 700 : 500,
                lineHeight: 15,
                width: 104,
                overflow: 'truncate',
                position: node.label === 'Disease' ? 'inside' : 'bottom',
                textBorderColor: 'rgba(7, 14, 14, 0.85)',
                textBorderWidth: 2,
              },
            };
          }),
          links: edges.map((edge) => ({
            ...edge,
            lineStyle: { color: 'rgba(196, 219, 226, 0.56)', width: 1.25, curveness: 0.08 },
            label: {
              show: true,
              formatter: edge.label,
              color: 'rgba(221, 235, 231, 0.78)',
              fontSize: 9,
              textBorderColor: 'rgba(7, 14, 14, 0.9)',
              textBorderWidth: 2,
            },
          })),
          categories: Array.from(new Set(nodes.map((node) => node.label))).map((label) => ({ name: label })),
          animation: false,
          emphasis: {
            focus: 'adjacency',
            lineStyle: { width: 3 },
          },
          edgeSymbol: ['none', 'arrow'],
          edgeSymbolSize: [0, 7],
        },
      ],
    };
  }, [nodes, edges, focusSet]);

  useEffect(() => {
    if (!ref.current) return;
    if (nodes.length === 0) return;
    const container = ref.current;
    const chart = echarts.init(ref.current);
    chartRef.current = chart;
    const resize = () => chart.resize();
    const resizeObserver = new ResizeObserver((entries) => {
      const box = entries[0]?.contentRect;
      if (!box || box.width <= 0 || box.height <= 0) return;
      chart.resize();
    });
    resizeObserver.observe(container);
    window.addEventListener('resize', resize, { passive: true });
    return () => {
      resizeObserver.disconnect();
      window.removeEventListener('resize', resize);
      chart.dispose();
      chartRef.current = null;
    };
  }, [nodes.length]);

  useEffect(() => {
    chartRef.current?.setOption(option, { notMerge: true, lazyUpdate: true });
  }, [option]);

  if (nodes.length === 0) {
    return (
      <div className="graph-empty">
        <span>等待知识图谱检索</span>
      </div>
    );
  }

  return <div className="graph-canvas" ref={ref} />;
}
