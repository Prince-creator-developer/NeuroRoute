import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import axios from 'axios'
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid, PieChart, Pie, Cell, Legend, LineChart, Line,
} from 'recharts'
import { DollarSign, TrendingUp, Cpu, AlertTriangle } from 'lucide-react'

const TIER_COLORS = {
  EASY: '#22c55e',
  MODERATE: '#f59e0b',
  HARD: '#f97316',
  CRITICAL: '#ef4444',
}

export default function AnalyticsView() {
  const [monthlyVolume, setMonthlyVolume] = useState(500000)

  const { data: history = [] } = useQuery({
    queryKey: ['history'],
    queryFn: () => axios.get('/api/history?limit=100').then(r => r.data.records),
    refetchInterval: 3000,
  })

  const { data: summary } = useQuery({
    queryKey: ['summary'],
    queryFn: () => axios.get('/api/metrics/summary').then(r => r.data),
    refetchInterval: 3000,
  })

  // Build cumulative cost savings chart
  let cumActual = 0
  let cumBaseline = 0
  const cumulativeData = [...history].reverse().map((r, i) => {
    cumActual += r.cost_usd || 0
    cumBaseline += r.baseline_cost_usd || 0.0085
    return {
      idx: i + 1,
      actualMilli: parseFloat((cumActual * 1000).toFixed(3)),
      baselineMilli: parseFloat((cumBaseline * 1000).toFixed(3)),
      latency: Math.round(r.latency_ms),
    }
  })

  const tierPie = Object.entries(summary?.tier_distribution || {}).map(([name, value]) => ({
    name,
    value,
  }))

  const avgBaselineCost = 0.0085
  const avgNrCost = summary?.total_queries > 0 ? summary.avg_cost_usd : 0.0018
  const monthlyBaseline = monthlyVolume * avgBaselineCost
  const monthlyNeuroRoute = monthlyVolume * avgNrCost
  const monthlySaved = Math.max(0, monthlyBaseline - monthlyNeuroRoute)

  return (
    <div className="space-y-6">
      {/* Executive KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        {[
          { label: 'Total Requests',    value: summary?.total_queries ?? 0, icon: Cpu, color: 'text-brand-500' },
          { label: 'Cost Saved',        value: `${summary?.avg_cost_saved_pct ?? 0}%`, icon: TrendingUp, color: 'text-emerald-400' },
          { label: 'Cumulative Saved',  value: `$${(summary?.total_cost_saved_usd ?? 0).toFixed(4)}`, icon: DollarSign, color: 'text-emerald-400' },
          { label: 'Avg Confidence',    value: `${((summary?.avg_confidence ?? 0) * 100).toFixed(1)}%`, icon: TrendingUp, color: 'text-sky-400' },
          { label: 'Escalation Rate',   value: `${summary?.escalation_rate_pct ?? 0}%`, icon: AlertTriangle, color: 'text-amber-400' },
        ].map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="bg-gray-900 border border-gray-800 rounded-xl p-4 shadow">
            <div className="flex items-center justify-between text-xs text-gray-400 mb-2">
              <span>{label}</span>
              <Icon className={`w-4 h-4 ${color}`} />
            </div>
            <p className={`text-xl font-mono font-bold ${color}`}>{value}</p>
          </div>
        ))}
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-gray-900 border border-gray-800 rounded-xl p-5 shadow">
          <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-widest mb-4">
            Cumulative Spend: NeuroRoute vs Fixed GPT-4o (milli-USD)
          </h3>
          {cumulativeData.length > 0 ? (
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={cumulativeData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis dataKey="idx" tick={{ fontSize: 11, fill: '#6b7280' }} />
                <YAxis tick={{ fontSize: 11, fill: '#6b7280' }} />
                <Tooltip contentStyle={{ background: '#111827', border: '1px solid #374151', fontSize: 12 }} />
                <Legend />
                <Area type="monotone" dataKey="baselineMilli" name="Fixed GPT-4o" stroke="#ef4444" fill="#ef4444" fillOpacity={0.15} />
                <Area type="monotone" dataKey="actualMilli" name="NeuroRoute" stroke="#22c55e" fill="#22c55e" fillOpacity={0.25} />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[240px] flex items-center justify-center text-sm text-gray-500">
              Run queries in Inference Studio to populate cumulative spend comparison.
            </div>
          )}
        </div>

        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 shadow">
          <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-widest mb-4">
            Routing Tier Mix
          </h3>
          {tierPie.length > 0 ? (
            <ResponsiveContainer width="100%" height={240}>
              <PieChart>
                <Pie data={tierPie} dataKey="value" nameKey="name" innerRadius={50} outerRadius={80} paddingAngle={3}>
                  {tierPie.map(entry => (
                    <Cell key={entry.name} fill={TIER_COLORS[entry.name] || '#4f6ef7'} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: '#111827', border: '1px solid #374151', fontSize: 12 }} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[240px] flex items-center justify-center text-sm text-gray-500">
              No routing telemetry yet.
            </div>
          )}
        </div>
      </div>

      {/* Latency Trend + Enterprise ROI Simulator */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 shadow">
          <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-widest mb-4">
            End-to-End Inference Latency (ms)
          </h3>
          {cumulativeData.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={cumulativeData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis dataKey="idx" tick={{ fontSize: 11, fill: '#6b7280' }} />
                <YAxis tick={{ fontSize: 11, fill: '#6b7280' }} />
                <Tooltip contentStyle={{ background: '#111827', border: '1px solid #374151', fontSize: 12 }} />
                <Line type="monotone" dataKey="latency" name="Latency (ms)" stroke="#4f6ef7" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[200px] flex items-center justify-center text-sm text-gray-500">
              No latency records yet.
            </div>
          )}
        </div>

        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 shadow space-y-4">
          <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-widest">
            Enterprise Monthly ROI Estimator
          </h3>
          <div className="space-y-2">
            <div className="flex justify-between text-xs text-gray-300">
              <span>Monthly Query Volume</span>
              <span className="font-mono font-semibold text-brand-500">
                {monthlyVolume.toLocaleString()} queries/mo
              </span>
            </div>
            <input
              type="range"
              min="50000"
              max="5000000"
              step="50000"
              value={monthlyVolume}
              onChange={e => setMonthlyVolume(Number(e.target.value))}
              className="w-full accent-brand-500"
            />
          </div>

          <div className="grid grid-cols-3 gap-3 pt-2">
            <div className="bg-gray-950 border border-gray-800 rounded-lg p-3">
              <p className="text-[11px] text-gray-500">Fixed GPT-4o / mo</p>
              <p className="font-mono font-bold text-red-400 text-base">${monthlyBaseline.toLocaleString(undefined, { maximumFractionDigits: 0 })}</p>
            </div>
            <div className="bg-gray-950 border border-gray-800 rounded-lg p-3">
              <p className="text-[11px] text-gray-500">NeuroRoute / mo</p>
              <p className="font-mono font-bold text-gray-100 text-base">${monthlyNeuroRoute.toLocaleString(undefined, { maximumFractionDigits: 0 })}</p>
            </div>
            <div className="bg-emerald-950/40 border border-emerald-800/60 rounded-lg p-3">
              <p className="text-[11px] text-emerald-400">Annual Savings</p>
              <p className="font-mono font-bold text-emerald-300 text-base">${(monthlySaved * 12).toLocaleString(undefined, { maximumFractionDigits: 0 })}</p>
            </div>
          </div>
          <p className="text-[11px] text-gray-500">
            * Projected from {summary?.total_queries > 0 ? 'live observed session average' : 'default mixed-tier baseline ($0.0018 vs $0.0085/query)'}.
          </p>
        </div>
      </div>
    </div>
  )
}
