import { useState } from 'react'
import axios from 'axios'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend } from 'recharts'
import { Play, Loader2 } from 'lucide-react'
import clsx from 'clsx'

export default function BenchmarkView() {
  const [policy, setPolicy] = useState('balanced')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)

  const runSuite = async (mode = policy) => {
    setLoading(true)
    try {
      const res = await axios.post(`/api/benchmark/simulate?policy_mode=${mode}`)
      setData(res.data)
    } finally {
      setLoading(false)
    }
  }

  const chartData = (data?.queries || []).map((q, idx) => ({
    name: `Q${idx + 1} (${q.tier})`,
    NeuroRoute: q.neuroroute_est_ms,
    FixedGPT4o: q.baseline_est_ms,
  }))

  return (
    <div className="space-y-6">
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 shadow flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-sm font-semibold text-white">Evaluator Benchmark Suite (8 Representative Workloads)</h2>
          <p className="text-xs text-gray-400 mt-0.5">
            Compare NeuroRoute dynamic DAG routing against a static GPT-4o single-model architecture across Easy, Moderate, Hard, and Critical queries.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={policy}
            onChange={e => setPolicy(e.target.value)}
            className="bg-gray-950 border border-gray-700 rounded-lg px-3 py-2 text-xs text-gray-200"
          >
            <option value="balanced">Policy: Balanced SLA</option>
            <option value="cost_saver">Policy: Cost Saver</option>
            <option value="high_assurance">Policy: High Assurance</option>
          </select>
          <button
            type="button"
            onClick={() => runSuite(policy)}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-brand-500 hover:bg-brand-700 text-white text-xs font-medium"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            Run Evaluation Suite
          </button>
        </div>
      </div>

      {data && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-gray-900 border border-gray-800 rounded-xl p-4">
              <p className="text-xs text-gray-400">Active Policy</p>
              <p className="text-lg font-mono font-bold text-white mt-1">{data.policy_mode}</p>
            </div>
            <div className="bg-emerald-950/30 border border-emerald-800/50 rounded-xl p-4">
              <p className="text-xs text-emerald-400">Average Cost Reduction</p>
              <p className="text-2xl font-mono font-bold text-emerald-300 mt-1">-{data.cost_reduction_pct}%</p>
            </div>
            <div className="bg-sky-950/30 border border-sky-800/50 rounded-xl p-4">
              <p className="text-xs text-sky-400">Average Latency Reduction</p>
              <p className="text-2xl font-mono font-bold text-sky-300 mt-1">-{data.latency_reduction_pct}%</p>
            </div>
          </div>

          <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
            <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-widest mb-4">
              Estimated Latency Comparison (ms)
            </h3>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#9ca3af' }} />
                <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} />
                <Tooltip contentStyle={{ background: '#111827', border: '1px solid #374151', fontSize: 12 }} />
                <Legend />
                <Bar dataKey="NeuroRoute" fill="#4f6ef7" radius={[4, 4, 0, 0]} />
                <Bar dataKey="FixedGPT4o" name="Fixed GPT-4o" fill="#374151" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-gray-950 text-gray-400 uppercase font-mono border-b border-gray-800">
                <tr>
                  <th className="px-4 py-3">Query</th>
                  <th className="px-4 py-3">Tier</th>
                  <th className="px-4 py-3">Dynamic DAG Pipeline</th>
                  <th className="px-4 py-3 text-right">Est. Latency</th>
                  <th className="px-4 py-3 text-right">Est. Cost</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800">
                {data.queries.map((row, i) => (
                  <tr key={i} className="hover:bg-gray-800/40">
                    <td className="px-4 py-3 text-gray-200 max-w-xs truncate" title={row.query}>{row.query}</td>
                    <td className="px-4 py-3">
                      <span className={clsx('px-2 py-0.5 rounded-full font-mono text-[11px]', `tier-${row.tier}`)}>
                        {row.tier}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-gray-400">{row.components.join(' → ')}</td>
                    <td className="px-4 py-3 font-mono text-right text-gray-200">{row.neuroroute_est_ms} ms</td>
                    <td className="px-4 py-3 font-mono text-right text-emerald-400">${row.neuroroute_est_cost.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
