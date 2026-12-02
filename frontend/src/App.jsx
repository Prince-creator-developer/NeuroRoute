import { useState } from 'react'
import QueryPanel from './components/QueryPanel'
import ResultPanel from './components/ResultPanel'
import MetricsDashboard from './components/MetricsDashboard'
import RouteGraph from './components/RouteGraph'
import StepTimeline from './components/StepTimeline'
import Header from './components/Header'

export default function App() {
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)

  return (
    <div className="min-h-screen flex flex-col bg-gray-950 text-gray-100">
      <Header />

      <main className="flex-1 container mx-auto px-4 py-6 grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left column: Input + Answer & Complexity */}
        <div className="xl:col-span-6 flex flex-col gap-6">
          <QueryPanel onResult={setResult} onLoading={setLoading} />
          {(result || loading) && <ResultPanel result={result} loading={loading} />}
        </div>

        {/* Right column: DAG + Timeline + Live Metrics */}
        <div className="xl:col-span-6 flex flex-col gap-6">
          {result && (
            <>
              <RouteGraph graph={result.graph} tier={result.tier} reasoning={result.route_reasoning} />
              <StepTimeline steps={result.steps} />
            </>
          )}
          <MetricsDashboard />
        </div>
      </main>
    </div>
  )
}
