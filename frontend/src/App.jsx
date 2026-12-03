import { useState } from 'react'
import QueryPanel from './components/QueryPanel'
import ResultPanel from './components/ResultPanel'
import MetricsDashboard from './components/MetricsDashboard'
import RouteGraph from './components/RouteGraph'
import StepTimeline from './components/StepTimeline'
import Header from './components/Header'
import AnalyticsView from './components/AnalyticsView'
import BenchmarkView from './components/BenchmarkView'
import GovernanceView from './components/GovernanceView'

export default function App() {
  const [activeTab, setActiveTab] = useState('studio')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)

  return (
    <div className="min-h-screen flex flex-col bg-gray-950 text-gray-100">
      <Header activeTab={activeTab} onTabChange={setActiveTab} />

      <main className="flex-1 container mx-auto px-4 py-6">
        {activeTab === 'studio' && (
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
            <div className="xl:col-span-6 flex flex-col gap-6">
              <QueryPanel onResult={setResult} onLoading={setLoading} />
              {(result || loading) && <ResultPanel result={result} loading={loading} />}
            </div>

            <div className="xl:col-span-6 flex flex-col gap-6">
              {result && (
                <>
                  <RouteGraph graph={result.graph} tier={result.tier} reasoning={result.route_reasoning} />
                  <StepTimeline steps={result.steps} />
                </>
              )}
              <MetricsDashboard />
            </div>
          </div>
        )}

        {activeTab === 'analytics' && <AnalyticsView />}
        {activeTab === 'benchmark' && <BenchmarkView />}
        {activeTab === 'governance' && <GovernanceView />}
      </main>
    </div>
  )
}
