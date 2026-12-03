export default function StepTimeline({ steps }) {
  if (!steps?.length) return null

  const totalSpan = Math.max(
    ...steps.map(s => (s.start_offset_ms || 0) + Math.max(s.latency_ms, 1)),
    1
  )

  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800 p-5 shadow-lg">
      <div className="flex items-center justify-between mb-4">
        <h2 className="font-semibold text-xs text-gray-400 uppercase tracking-widest">
          Execution Concurrency Waterfall
        </h2>
        <span className="text-[11px] font-mono text-gray-500">
          Parallel DAG Span: {totalSpan.toFixed(0)} ms
        </span>
      </div>

      <div className="space-y-3">
        {steps.map((step, i) => {
          const leftPct = Math.min(((step.start_offset_ms || 0) / totalSpan) * 100, 96)
          const widthPct = Math.max((step.latency_ms / totalSpan) * 100, 3)

          return (
            <div key={`${step.step_id}-${i}`} className="bg-gray-950/60 border border-gray-800/80 rounded-lg p-2.5">
              <div className="flex justify-between items-center text-xs mb-1.5">
                <div className="flex items-center gap-2">
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-gray-800 text-gray-400 font-mono">
                    L{step.layer ?? 0}
                  </span>
                  <span className="font-mono text-gray-200 font-medium">{step.step_id}</span>
                </div>
                <span className="text-gray-400 font-mono text-[11px]">
                  +{(step.start_offset_ms || 0).toFixed(0)}ms · {step.latency_ms.toFixed(1)}ms · {step.tokens} tok · ${step.cost_usd.toFixed(5)}
                </span>
              </div>

              {/* Gantt waterfall bar */}
              <div className="h-2.5 bg-gray-900 rounded-full relative overflow-hidden border border-gray-800">
                <div
                  className={`h-full rounded-full absolute top-0 transition-all ${step.error ? 'bg-red-500' : 'bg-brand-500'}`}
                  style={{ left: `${leftPct}%`, width: `${Math.min(widthPct, 100 - leftPct)}%` }}
                />
              </div>

              {step.output_preview && (
                <p className="text-[11px] text-gray-500 font-mono mt-1.5 truncate" title={step.output_preview}>
                  {step.output_preview}
                </p>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
