import { useState, useRef } from 'react'
import axios from 'axios'
import { Send, Loader2, ImagePlus, Mic, X, SlidersHorizontal, Shield } from 'lucide-react'

const SAMPLE_QUERIES = [
  { label: 'Easy · Arithmetic',   q: 'What is 2 + 2?' },
  { label: 'Easy · Percentage',   q: 'Calculate 15% of 24000.' },
  { label: 'Moderate · RAG',      q: 'Summarize recent research on transformer attention mechanisms.' },
  { label: 'Hard · Strategy',     q: 'Compare the financial risk of investing in US tech stocks vs emerging market bonds.' },
  { label: 'Critical · Audit',    q: 'Analyze the legal and medical implications of a HIPAA breach in a hospital that also involves financial fraud.' },
]

const POLICIES = [
  { id: 'balanced',       label: 'Balanced SLA' },
  { id: 'cost_saver',     label: 'Cost Saver' },
  { id: 'high_assurance', label: 'High Assurance' },
]

export default function QueryPanel({ onResult, onLoading }) {
  const [query, setQuery] = useState('')
  const [maxBudget, setMaxBudget] = useState(0.05)
  const [autoEscalate, setAutoEscalate] = useState(true)
  const [policyMode, setPolicyMode] = useState('balanced')
  const [imageB64, setImageB64] = useState(null)
  const [imageName, setImageName] = useState('')
  const [audioB64, setAudioB64] = useState(null)
  const [audioName, setAudioName] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const imgRef = useRef(null)
  const audRef = useRef(null)

  const readAttachment = (file, setData, setName) => {
    if (!file) return
    setName(file.name)
    const reader = new FileReader()
    reader.onload = () => setData(reader.result)
    reader.readAsDataURL(file)
  }

  const submit = async (overrideQuery) => {
    const q = (overrideQuery ?? query).trim()
    if (!q) return
    setLoading(true)
    onLoading(true)
    setError(null)
    try {
      const { data } = await axios.post('/api/query', {
        query: q,
        max_budget_usd: maxBudget,
        auto_escalate: autoEscalate,
        policy_mode: policyMode,
        image_base64: imageB64 || undefined,
        audio_base64: audioB64 || undefined,
      })
      onResult(data)
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    } finally {
      setLoading(false)
      onLoading(false)
    }
  }

  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800 p-5 shadow-lg">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <h2 className="font-semibold text-xs text-gray-400 uppercase tracking-widest">
          Inference Request & Policy Controls
        </h2>
        <div className="flex items-center gap-1.5">
          <Shield className="w-3.5 h-3.5 text-brand-500" />
          <select
            value={policyMode}
            onChange={e => setPolicyMode(e.target.value)}
            className="bg-gray-950 border border-gray-700 rounded-md px-2 py-1 text-xs text-gray-200 focus:outline-none focus:border-brand-500"
          >
            {POLICIES.map(p => (
              <option key={p.id} value={p.id}>{p.label}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Sample queries */}
      <div className="flex flex-wrap gap-2 mb-4">
        {SAMPLE_QUERIES.map(({ label, q }) => (
          <button
            key={label}
            type="button"
            onClick={() => { setQuery(q); submit(q) }}
            className="text-xs px-3 py-1.5 rounded-full bg-gray-800 hover:bg-gray-700 text-gray-200 border border-gray-700 transition-colors"
          >
            {label}
          </button>
        ))}
      </div>

      <textarea
        value={query}
        onChange={e => setQuery(e.target.value)}
        onKeyDown={e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) submit() }}
        rows={4}
        placeholder="Enter an enterprise prompt… NeuroRoute dynamically allocates models, RAG, web search, calculator, vision, audio, and verification."
        className="w-full bg-gray-950 border border-gray-700 rounded-lg px-4 py-3 text-sm text-gray-100 resize-none focus:outline-none focus:border-brand-500 font-mono placeholder-gray-600"
      />

      {/* Budget + Auto-Escalation + Multimodal controls */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-xs text-gray-400 bg-gray-950/60 border border-gray-800 rounded-lg px-3 py-2.5">
        <div className="flex items-center gap-2">
          <SlidersHorizontal className="w-3.5 h-3.5 text-brand-500" />
          <span>Budget Cap:</span>
          <input
            type="range"
            min="0.001"
            max="0.05"
            step="0.001"
            value={maxBudget}
            onChange={e => setMaxBudget(parseFloat(e.target.value))}
            className="w-24 accent-brand-500"
          />
          <span className="font-mono text-gray-200">${maxBudget.toFixed(3)}</span>
        </div>

        <label className="flex items-center gap-2 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={autoEscalate}
            onChange={e => setAutoEscalate(e.target.checked)}
            className="accent-brand-500 rounded"
          />
          <span>Auto-Escalate</span>
        </label>

        <div className="flex items-center gap-2 flex-wrap">
          <input
            ref={imgRef}
            type="file"
            accept="image/*"
            onChange={e => readAttachment(e.target.files?.[0], setImageB64, setImageName)}
            className="hidden"
          />
          <button
            type="button"
            onClick={() => imgRef.current?.click()}
            className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-gray-800 hover:bg-gray-700 border border-gray-700 text-gray-300"
          >
            <ImagePlus className="w-3.5 h-3.5" />
            {imageName ? imageName.slice(0, 12) : 'Image'}
          </button>
          {imageB64 && (
            <button type="button" onClick={() => { setImageB64(null); setImageName('') }} className="text-gray-500 hover:text-red-400">
              <X className="w-3.5 h-3.5" />
            </button>
          )}

          <input
            ref={audRef}
            type="file"
            accept="audio/*"
            onChange={e => readAttachment(e.target.files?.[0], setAudioB64, setAudioName)}
            className="hidden"
          />
          <button
            type="button"
            onClick={() => audRef.current?.click()}
            className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-gray-800 hover:bg-gray-700 border border-gray-700 text-gray-300"
          >
            <Mic className="w-3.5 h-3.5" />
            {audioName ? audioName.slice(0, 12) : 'Audio'}
          </button>
          {audioB64 && (
            <button type="button" onClick={() => { setAudioB64(null); setAudioName('') }} className="text-gray-500 hover:text-red-400">
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="mt-3 text-xs bg-red-950/50 border border-red-800 text-red-300 rounded-lg px-3 py-2 font-mono">
          {error}
        </div>
      )}

      <div className="flex justify-between items-center mt-3">
        <span className="text-xs text-gray-500">Ctrl+Enter to execute</span>
        <button
          type="button"
          onClick={() => submit()}
          disabled={loading || !query.trim()}
          className="flex items-center gap-2 px-5 py-2 bg-brand-500 hover:bg-brand-700 disabled:opacity-40 text-white rounded-lg text-sm font-medium transition-colors"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
          {loading ? 'Orchestrating…' : 'Run Inference'}
        </button>
      </div>
    </div>
  )
}
