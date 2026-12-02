export default function StepTimeline({ steps }) {
  if (!steps?.length) return null

  const maxMs = Math.max(...steps.map(s => s.latency_ms), 1)

  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
      <h2 className="font-semibold text-sm text-gray-400 uppercase tracking-widest mb-4">
        Step Timeline
      </h2>
      <div className="space-y-3">
        {steps.map((step, i) => (
          <div key={step.step_id}>
            <div className="flex justify-between text-xs mb-1">
              <span className="font-mono text-gray-300">{step.step_id}</span>
              <span className="text-gray-500">
                {step.latency_ms.toFixed(0)} ms · {step.tokens} tok · ${step.cost_usd.toFixed(5)}
              </span>
            </div>
            <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
              <div
                className="h-full rounded-full bg-brand-500 transition-all"
                style={{ width: `${(step.latency_ms / maxMs) * 100}%` }}
              />
            </div>
            {step.output_preview && (
              <p className="text-xs text-gray-600 font-mono mt-1 truncate">{step.output_preview}</p>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
