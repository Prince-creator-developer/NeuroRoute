import ReactFlow, { Background, Controls } from 'reactflow'
import 'reactflow/dist/style.css'
import clsx from 'clsx'

const TIER_COLOR = {
  EASY:     '#22c55e',
  MODERATE: '#f59e0b',
  HARD:     '#f97316',
  CRITICAL: '#ef4444',
}

const COMPONENT_EMOJI = {
  small_llm:  '🤖',
  medium_llm: '🧠',
  large_llm:  '🔮',
  rag:        '📚',
  web_search: '🌐',
  calculator: '🔢',
  vision:     '👁️',
  audio:      '🎙️',
  verifier:   '✅',
  aggregator: '🔀',
}

export default function RouteGraph({ graph, tier, reasoning }) {
  if (!graph) return null

  const color = TIER_COLOR[tier] || '#4f6ef7'

  // Group nodes by topological layer for clean parallel DAG layout
  const layerGroups = {}
  graph.nodes.forEach((n, idx) => {
    const layer = n.layer ?? idx
    if (!layerGroups[layer]) layerGroups[layer] = []
    layerGroups[layer].push(n)
  })

  const rfNodes = []
  Object.entries(layerGroups).forEach(([layerStr, nodesInLayer]) => {
    const layer = Number(layerStr)
    nodesInLayer.forEach((n, rowIdx) => {
      const yOffset = (rowIdx - (nodesInLayer.length - 1) / 2) * 70
      rfNodes.push({
        id: n.id,
        data: {
          label: `${COMPONENT_EMOJI[n.component] || '⚙️'} ${n.component}${n.model_id ? ` (${n.model_id})` : ''}`,
        },
        position: { x: 40 + layer * 220, y: 90 + yOffset },
        style: {
          background: '#111827',
          color: '#f3f4f6',
          border: `1.5px solid ${color}`,
          borderRadius: 10,
          fontSize: 11,
          fontFamily: 'JetBrains Mono, monospace',
          padding: '8px 12px',
          minWidth: 165,
          textAlign: 'center',
        },
      })
    })
  })

  const rfEdges = graph.edges.map((e, i) => ({
    id: `e-${i}`,
    source: e.from,
    target: e.to,
    animated: true,
    style: { stroke: color, strokeWidth: 2 },
  }))

  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800 p-5 shadow-lg">
      <div className="flex items-center justify-between mb-2">
        <h2 className="font-semibold text-xs text-gray-400 uppercase tracking-widest">
          Generated Execution DAG
        </h2>
        <span className={clsx('text-xs px-2 py-0.5 rounded font-mono', `tier-${tier}`)}>{tier}</span>
      </div>
      {reasoning && (
        <p className="text-xs text-gray-500 font-mono mb-3 truncate" title={reasoning}>{reasoning}</p>
      )}
      <div className="rounded-lg overflow-hidden border border-gray-800 bg-gray-950" style={{ height: 220 }}>
        <ReactFlow nodes={rfNodes} edges={rfEdges} fitView proOptions={{ hideAttribution: true }}>
          <Background color="#1f2937" gap={16} />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
    </div>
  )
}
