import clsx from 'clsx'
import { ArrowUpRight, Sparkles, ShieldAlert, TrendingDown, CheckCircle2 } from 'lucide-react'

export default function ResultPanel({ result, loading }) {
  if (loading && !result) {
    return (
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-6 text-center text-sm text-gray-400 animate-pulse">
        Estimating query complexity & executing optimal DAG…
      </div>
    )
  }
  if (!result) return null

  const activeFlags = Object.entries(result.complexity?.flags || {})
    .filter(([, v]) => v)
    .map(([k]) => k.replace('needs_', '').replace('_', ' '))

  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800 p-5 space-y-4 shadow-lg">
      {/* Header badges */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-brand-500" />
          <h2 className="font-semibold text-xs text-gray-400 uppercase tracking-widest">
            Inference Output
          </h2>
          {result.request_id && (
            <span className="text-[10px] font-mono text-gray-500 bg-gray-950 px-2 py-0.5 rounded border border-gray-800">
              {result.request_id}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          {result.verifier_verdict && (
            <span className={clsx(
              'flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full font-mono border',
              result.verifier_verdict === 'VERIFIED'
                ? 'bg-emerald-950/60 text-emerald-400 border-emerald-700/50'
                : 'bg-red-950/60 text-red-400 border-red-700/50'
            )}>
              <CheckCircle2 className="w-3 h-3" />
              {result.verifier_verdict}
            </span>
          )}
          <span className={clsx('text-xs px-2.5 py-0.5 rounded-full font-mono font-semibold', `tier-${result.tier}`)}>
            {result.tier}
          </span>
          <span className={clsx('text-xs font-mono font-semibold', `conf-${result.confidence_label}`)}>
            {(result.confidence_score * 100).toFixed(0)}% ({result.confidence_label})
          </span>
        </div>
      </div>

      {/* Escalation banner */}
      {result.escalated && (
        <div className="flex items-center gap-2 text-xs bg-amber-950/50 border border-amber-700/60 text-amber-300 rounded-lg px-3 py-2 font-mono">
          <ArrowUpRight className="w-4 h-4 shrink-0" />
          <span>
            Auto-escalated: {result.initial_tier} → {result.tier} ({result.escalation_history?.length} passes)
          </span>
        </div>
      )}

      {/* Savings banner vs Fixed GPT-4o */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs bg-emerald-950/40 border border-emerald-800/50 text-emerald-300 rounded-lg px-3 py-2">
        <div className="flex items-center gap-1.5">
          <TrendingDown className="w-4 h-4 shrink-0" />
          <span>vs Fixed GPT-4o (${result.baseline_cost_usd?.toFixed(4)} / {result.baseline_latency_ms} ms):</span>
        </div>
        <div className="font-mono font-semibold">
          {result.cost_saved_pct}% cost saved · {result.latency_saved_pct > 0 ? `${result.latency_saved_pct}% faster` : 'deep verified pass'}
        </div>
      </div>

      {/* Answer */}
      <div className="bg-gray-950 border border-gray-800 rounded-lg p-4 text-sm leading-relaxed whitespace-pre-wrap text-gray-100">
        {result.answer}
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'Total Latency', value: `${result.total_latency_ms.toFixed(0)} ms` },
          { label: 'Total Cost',    value: `$${result.total_cost_usd.toFixed(5)}` },
          { label: 'Tokens Used',   value: result.total_tokens.toLocaleString() },
          { label: 'Budget Used',   value: `${result.budget_utilization_pct ?? 0}%` },
        ].map(({ label, value }) => (
          <div key={label} className="bg-gray-950 border border-gray-800 rounded-lg p-3 text-center">
            <p className="text-[11px] text-gray-500 mb-1">{label}</p>
            <p className="font-mono font-semibold text-sm text-gray-100">{value}</p>
          </div>
        ))}
      </div>

      {/* Complexity breakdown bars */}
      <div className="bg-gray-950/60 border border-gray-800 rounded-lg p-3 space-y-2">
        <div className="flex justify-between text-xs text-gray-400 font-mono mb-1">
          <span>Complexity: {(result.complexity?.score * 100).toFixed(0)}% · Policy: {result.policy_mode}</span>
          <span>Estimator: {result.complexity?.estimator_latency_ms ?? '—'} ms</span>
        </div>
        <div className="grid grid-cols-3 gap-3">
          {[
            { name: 'Semantic',    val: result.complexity?.semantic || 0 },
            { name: 'Domain Risk', val: result.complexity?.domain || 0 },
            { name: 'Ambiguity',   val: result.complexity?.ambiguity || 0 },
          ].map(({ name, val }) => (
            <div key={name}>
              <div className="flex justify-between text-[11px] text-gray-400 mb-1">
                <span>{name}</span>
                <span className="font-mono">{(val * 100).toFixed(0)}%</span>
              </div>
              <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
                <div className="h-full bg-brand-500 rounded-full" style={{ width: `${Math.min(val * 100, 100)}%` }} />
              </div>
            </div>
          ))}
        </div>

        {activeFlags.length > 0 && (
          <div className="flex flex-wrap gap-1.5 pt-2">
            {activeFlags.map(f => (
              <span key={f} className="text-[11px] px-2 py-0.5 rounded bg-brand-500/15 text-brand-500 border border-brand-500/30 font-mono">
                +{f}
              </span>
            ))}
          </div>
        )}
      </div>

      {result.should_escalate && (
        <div className="flex items-center gap-2 text-xs bg-red-950/40 border border-red-800 text-red-300 rounded-lg px-3 py-2">
          <ShieldAlert className="w-4 h-4 shrink-0" />
          <span>Confidence remained below escalation threshold (55%). Enterprise audit review advised.</span>
        </div>
      )}
    </div>
  )
}
