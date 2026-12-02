import { Zap } from 'lucide-react'

export default function Header() {
  return (
    <header className="border-b border-gray-800 bg-gray-900/80 backdrop-blur sticky top-0 z-10">
      <div className="container mx-auto px-4 h-14 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Zap className="text-brand-500 w-5 h-5" />
          <span className="font-bold text-lg tracking-tight">NeuroRoute</span>
          <span className="text-xs text-gray-500 ml-1">Self-Optimizing AI Inference</span>
        </div>
        <div className="flex items-center gap-3 text-xs text-gray-500">
          <span className="px-2 py-1 rounded bg-gray-800">SNH-AI-02</span>
          <a href="http://localhost:8000/docs" target="_blank" rel="noreferrer"
             className="hover:text-gray-300 transition-colors">API Docs ↗</a>
        </div>
      </div>
    </header>
  )
}
