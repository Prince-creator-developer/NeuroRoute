import { Zap, Activity, BarChart3, ShieldCheck, FlaskConical } from 'lucide-react'
import clsx from 'clsx'

const TABS = [
  { id: 'studio',     label: 'Inference Studio',    icon: Activity },
  { id: 'analytics',  label: 'ROI & Analytics',     icon: BarChart3 },
  { id: 'benchmark',  label: 'Evaluator Benchmark', icon: FlaskConical },
  { id: 'governance', label: 'Governance & Corpus', icon: ShieldCheck },
]

export default function Header({ activeTab, onTabChange }) {
  return (
    <header className="border-b border-gray-800 bg-gray-900/90 backdrop-blur sticky top-0 z-20">
      <div className="container mx-auto px-4 min-h-14 py-2 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-brand-500/20 border border-brand-500/40 flex items-center justify-center">
            <Zap className="text-brand-500 w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-bold text-base tracking-tight text-white">NeuroRoute</span>
              <span className="text-[10px] font-mono uppercase px-1.5 py-0.5 rounded bg-brand-500/15 text-brand-500 border border-brand-500/30">
                Enterprise Control Plane
              </span>
            </div>
            <p className="text-[11px] text-gray-500 hidden sm:block">
              Self-Optimizing AI Inference & Governance Architecture · SNH-AI-02
            </p>
          </div>
        </div>

        <nav className="flex items-center gap-1 bg-gray-950 p-1 rounded-lg border border-gray-800">
          {TABS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => onTabChange(id)}
              className={clsx(
                'flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors',
                activeTab === id
                  ? 'bg-brand-500 text-white shadow'
                  : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800/70'
              )}
            >
              <Icon className="w-3.5 h-3.5" />
              <span className="hidden md:inline">{label}</span>
            </button>
          ))}
        </nav>

        <div className="flex items-center gap-3 text-xs text-gray-400">
          <span className="flex items-center gap-1.5 px-2 py-1 rounded bg-emerald-950/60 border border-emerald-800/50 text-emerald-400 font-mono text-[11px]">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
            SLA Active
          </span>
          <a
            href="/api/docs"
            target="_blank"
            rel="noreferrer"
            className="hover:text-gray-200 transition-colors font-mono"
          >
            API Docs ↗
          </a>
        </div>
      </div>
    </header>
  )
}
