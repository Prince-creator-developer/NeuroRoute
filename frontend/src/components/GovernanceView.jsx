import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import axios from 'axios'
import { Download, Trash2, PlusCircle, FileText, ShieldCheck } from 'lucide-react'
import clsx from 'clsx'

export default function GovernanceView() {
  const qc = useQueryClient()
  const [title, setTitle] = useState('')
  const [content, setContent] = useState('')
  const [statusMsg, setStatusMsg] = useState('')
  const [tierFilter, setTierFilter] = useState('ALL')

  const { data: policy } = useQuery({
    queryKey: ['policy'],
    queryFn: () => axios.get('/api/policy').then(r => r.data),
  })

  const { data: corpus } = useQuery({
    queryKey: ['corpus'],
    queryFn: () => axios.get('/api/corpus').then(r => r.data.documents),
  })

  const { data: history = [] } = useQuery({
    queryKey: ['history'],
    queryFn: () => axios.get('/api/history?limit=100').then(r => r.data.records),
    refetchInterval: 4000,
  })

  const addDoc = async (e) => {
    e.preventDefault()
    if (!title.trim() || content.trim().length < 10) return
    await axios.post('/api/corpus', { title: title.trim(), content: content.trim() })
    setTitle('')
    setContent('')
    setStatusMsg('Document indexed into live RAG store.')
    qc.invalidateQueries({ queryKey: ['corpus'] })
  }

  const clearHistory = async () => {
    await axios.delete('/api/history')
    qc.invalidateQueries({ queryKey: ['history'] })
    qc.invalidateQueries({ queryKey: ['summary'] })
  }

  const filteredHistory = tierFilter === 'ALL'
    ? history
    : history.filter(r => r.tier === tierFilter)

  return (
    <div className="space-y-6">
      {/* Policy & SLA Matrix */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 shadow space-y-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-brand-500" />
            <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-widest">
              Active Routing Policy & SLA Tiers
            </h2>
          </div>

          <div className="space-y-2">
            {(policy?.tiers || []).map(t => (
              <div key={t.tier} className="flex items-center justify-between bg-gray-950 border border-gray-800 rounded-lg px-3 py-2 text-xs">
                <div className="flex items-center gap-2">
                  <span className={clsx('px-2 py-0.5 rounded font-mono', `tier-${t.tier}`)}>{t.tier}</span>
                  <span className="font-mono text-gray-400">{t.score_range}</span>
                </div>
                <span className="text-gray-200">{t.primary_model}</span>
                <span className="font-mono text-gray-500">SLA {t.sla_ms}ms</span>
              </div>
            ))}
          </div>

          <div className="text-[11px] text-gray-400 bg-gray-950/60 border border-gray-800 rounded-lg p-3 space-y-1">
            <p className="font-semibold text-gray-300">Escalation Confidence Threshold: {((policy?.escalation_threshold ?? 0.55) * 100).toFixed(0)}%</p>
            <p>Queries scoring below threshold automatically escalate to the next tier when budget permits.</p>
          </div>
        </div>

        {/* Corporate RAG Knowledge Base Manager */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 shadow space-y-4">
          <div className="flex items-center gap-2">
            <FileText className="w-4 h-4 text-brand-500" />
            <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-widest">
              Corporate RAG Corpus ({corpus?.length ?? 0} docs)
            </h2>
          </div>

          <div className="max-h-36 overflow-y-auto space-y-2">
            {(corpus || []).map(doc => (
              <div key={doc.id} className="bg-gray-950 border border-gray-800 rounded-lg p-2.5 text-xs">
                <div className="flex justify-between font-mono text-gray-300 mb-1">
                  <span>{doc.title}</span>
                  <span className="text-gray-500">{doc.chars} chars · {doc.source}</span>
                </div>
                <p className="text-gray-500 truncate">{doc.preview}</p>
              </div>
            ))}
          </div>

          <form onSubmit={addDoc} className="space-y-2 pt-2 border-t border-gray-800">
            <input
              value={title}
              onChange={e => setTitle(e.target.value)}
              placeholder="New policy doc title (e.g. soc2_controls)"
              className="w-full bg-gray-950 border border-gray-700 rounded-lg px-3 py-1.5 text-xs text-gray-100"
            />
            <textarea
              value={content}
              onChange={e => setContent(e.target.value)}
              rows={2}
              placeholder="Paste corporate policy or technical reference text (min 10 chars)…"
              className="w-full bg-gray-950 border border-gray-700 rounded-lg px-3 py-1.5 text-xs text-gray-100 resize-none"
            />
            <div className="flex items-center justify-between">
              <span className="text-[11px] text-emerald-400">{statusMsg}</span>
              <button
                type="submit"
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-brand-500 hover:bg-brand-700 text-white text-xs font-medium"
              >
                <PlusCircle className="w-3.5 h-3.5" />
                Index Document
              </button>
            </div>
          </form>
        </div>
      </div>

      {/* Audit Log Table */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden shadow">
        <div className="p-4 border-b border-gray-800 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-widest">
            Inference Audit Trail ({filteredHistory.length})
          </h2>
          <div className="flex items-center gap-2">
            <select
              value={tierFilter}
              onChange={e => setTierFilter(e.target.value)}
              className="bg-gray-950 border border-gray-700 rounded-lg px-2.5 py-1.5 text-xs text-gray-200"
            >
              <option value="ALL">All Tiers</option>
              <option value="EASY">EASY</option>
              <option value="MODERATE">MODERATE</option>
              <option value="HARD">HARD</option>
              <option value="CRITICAL">CRITICAL</option>
            </select>
            <a
              href="/api/history/export"
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gray-800 hover:bg-gray-700 border border-gray-700 text-xs text-gray-200"
            >
              <Download className="w-3.5 h-3.5" />
              Export CSV
            </a>
            <button
              type="button"
              onClick={clearHistory}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-red-950/50 hover:bg-red-900/60 border border-red-800/60 text-xs text-red-300"
            >
              <Trash2 className="w-3.5 h-3.5" />
              Clear
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-gray-950 text-gray-400 font-mono uppercase border-b border-gray-800">
              <tr>
                <th className="px-4 py-2.5">Req ID</th>
                <th className="px-4 py-2.5">Query</th>
                <th className="px-4 py-2.5">Tier</th>
                <th className="px-4 py-2.5">Policy</th>
                <th className="px-4 py-2.5">Confidence</th>
                <th className="px-4 py-2.5 text-right">Latency</th>
                <th className="px-4 py-2.5 text-right">Cost</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800">
              {filteredHistory.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-gray-500">
                    No audit records found.
                  </td>
                </tr>
              ) : (
                filteredHistory.map((r, idx) => (
                  <tr key={r.request_id || idx} className="hover:bg-gray-800/30">
                    <td className="px-4 py-2.5 font-mono text-gray-400">{r.request_id || '—'}</td>
                    <td className="px-4 py-2.5 text-gray-200 max-w-xs truncate" title={r.query}>{r.query}</td>
                    <td className="px-4 py-2.5">
                      <span className={clsx('px-2 py-0.5 rounded-full font-mono text-[11px]', `tier-${r.tier}`)}>
                        {r.tier}{r.escalated ? ' ↑' : ''}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 font-mono text-gray-400">{r.policy_mode || 'balanced'}</td>
                    <td className="px-4 py-2.5 font-mono text-gray-300">{((r.confidence || 0) * 100).toFixed(0)}%</td>
                    <td className="px-4 py-2.5 font-mono text-right text-gray-300">{Math.round(r.latency_ms)} ms</td>
                    <td className="px-4 py-2.5 font-mono text-right text-emerald-400">${(r.cost_usd || 0).toFixed(5)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
