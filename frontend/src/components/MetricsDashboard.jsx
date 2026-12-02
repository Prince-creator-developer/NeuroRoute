import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import axios from 'axios'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  LineChart, Line, CartesianGrid,
} from 'recharts'
import { Play, Loader2 } from 'lucide-react'

const TIER_COLORS = {
  EASY: '#22c55e', MODERATE: '#f59e0b', HARD: '#f97316', CRITICAL: '#ef4444'
}

export default function MetricsDashboard() {
  const [bench, setBench] = useState(null)
  const [benchLoading, setBenchLoading] = useState(false)

  const { data: history } = useQuery({
    queryKey: ['history'],
    queryFn: () => axios.get('/api/history?limit=50').then(r => r.data.records),
    refetchInterval: 3000,
  })

  const { data: summary } = useQuery({
    queryKey: ['summary'],
    queryFn: () => axios.get('/api/metrics/summary').then(r => r.data),
    refetchInterval: 3000,
  })

  const runBenchmark = async () => {
    setBenchLoading(true)
    try {
      const { data } = await axios.post('/api/benchmark/simulate')
      setBench(data)
    } finally {
      setBenchLoading(false)
    }
  }

  const chartData = (history || []).slice(0, 20).reverse().map((r, i) => ({
    idx: i + 1,
    latency: Math.round(r.latency_ms),
    cost: parseFloat((r.cost_usd * 1000).toFixed(4)),
    tier: r.tier,
  }))

  const tierData = Object.entries(summary?.tier_distribution || {}).map(([tier, count]) => ({ tier, count }))

  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800 p-5 space-y-5 shadow-lg">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-xs text-gray-400 uppercase tracking-widest">
          Live Optimization Metrics
        </h2>
        <button
          type="button"
          onClick={runBenchmark}
          disabled={benchLoading}
          className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg bg-brand-500/20 hover:bg-brand-500/30 text-brand-500 border border-brand-500/30 font-medium transition-colors"
        >
          {benchLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
          Simulate 8-Query Benchmark
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'Queries',      value: summary?.total_queries ?? 0 },
          { label: 'Cost Saved',   value: `${summary?.avg_cost_saved_pct ?? 0}%`, accent: 'text-emerald-400' },
          { label: 'Avg Latency',  value: `${Math.round(summary?.avg_latency_ms ?? 0)} ms` },
          { label: 'Escalations',  value: summary?.escalation_count ?? 0, accent: 'text-amber-400' },
        ].map(({ label, value, accent }) => (
          <div key={label} className="bg-gray-950 border border-gray-800 rounded-lg p-3 text-center">
            <p className="text-[11px] text-gray-500 mb-1">{label}</p>
            <p className={`font-mono font-bold text-base ${accent || 'text-gray-100'}`}>{value}</p>
          </div>
        ))}
      </div>

      {chartData.length > 0 ? (
        <>
          <div>
            <p className="text-xs text-gray-500 mb-2">Latency (ms) — recent queries</p>
            <ResponsiveContainer width="100%" height={110}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis dataKey="idx" tick={{ fontSize: 10, fill: '#6b7280' }} />
                <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
                <Tooltip contentStyle={{ background: '#111827', border: '1px solid #374151', fontSize: 11 }} />
                <Line type="monotone" dataKey="latency" stroke="#4f6ef7" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div>
            <p className="text-xs text-gray-500 mb-2">Cost (milli-USD) per query</p>
            <ResponsiveContainer width="100%" height={95}>
              <BarChart data={chartData} barSize={10}>
                <XAxis dataKey="idx" tick={{ fontSize: 10, fill: '#6b7280' }} />
                <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
                <Tooltip contentStyle={{ background: '#111827', border: '1px solid #374151', fontSize: 11 }} />
                <Bar dataKey="cost" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {tierData.length > 0 && (
            <div className="flex gap-2 flex-wrap">
              {tierData.map(({ tier, count }) => (
                <div key={tier} className="flex-1 min-w-[75px] bg-gray-950 rounded-lg px-3 py-2 text-center border border-gray-800">
                  <p className="text-[11px] font-mono" style={{ color: TIER_COLORS[tier] }}>{tier}</p>
                  <p className="font-bold text-base">{count}</p>
                </div>
              ))}
            </div>
          )}
        </>
      ) : (
        <p className="text-center text-gray-500 text-xs py-2">
          Submit a query or click "Simulate 8-Query Benchmark" to see optimization telemetry.
        </p>
      )}

      {/* Benchmark Simulation Results */}
      {bench && (
        <div className="bg-gray-950 border border-gray-800 rounded-lg p-3 space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="font-semibold text-gray-300">DAG Benchmark vs Fixed GPT-4o</span>
            <span className="font-mono text-emerald-400">
              -{bench.latency_reduction_pct}% latency · -{bench.cost_reduction_pct}% cost
            </span>
          </div>
          <div className="max-h-40 overflow-y-auto space-y-1.5 text-[11px] font-mono">
            {bench.queries.map((row, idx) => (
              <div key={idx} className="flex items-center justify-between gap-2 border-b border-gray-800/70 pb-1">
                <span className="truncate text-gray-300 max-w-[200px]" title={row.query}>{row.query}</span>
                <span style={{ color: TIER_COLORS[row.tier] }}>{row.tier}</span>
                <span className="text-gray-400">{row.neuroroute_est_ms}ms · ${row.neuroroute_est_cost.toFixed(4)}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
