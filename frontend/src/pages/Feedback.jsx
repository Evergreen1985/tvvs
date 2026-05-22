import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Feedback() {
  const [stats, setStats]     = useState(null)
  const [labels, setLabels]   = useState([])
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(false)

  const load = () => {
    setLoading(true)
    Promise.all([api.feedbackStats(), api.feedbackList(100)])
      .then(([s, l]) => { setStats(s); setLabels(l) })
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  const handleExport = async () => {
    setExporting(true)
    await api.exportFeedback().catch(e => alert(e.message))
    setExporting(false)
  }

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Feedback & Retraining</h1>
          <p className="text-gray-600 text-sm mt-1">
            Human labels on AI decisions — exported as JSONL training data
          </p>
        </div>
        <button
          onClick={handleExport}
          disabled={exporting || !stats?.total_labeled}
          className="flex items-center gap-2 px-4 py-2 bg-green-50 hover:bg-green-100 disabled:opacity-50 border border-green-200 text-green-700 text-sm font-semibold rounded-lg transition-colors"
        >
          {exporting ? '…' : '↓ Export Training Data (.jsonl)'}
        </button>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: 'Total Labeled',   value: stats.total_labeled,       color: '#6366f1' },
            { label: 'AI Accuracy',     value: `${stats.ai_accuracy_pct}%`, color: stats.ai_accuracy_pct >= 90 ? '#22c55e' : stats.ai_accuracy_pct >= 75 ? '#eab308' : '#ef4444' },
            { label: 'Correct',         value: stats.correct,             color: '#22c55e' },
            { label: 'Incorrect',       value: stats.incorrect,           color: '#ef4444' },
          ].map(({ label, value, color }) => (
            <div key={label} className="bg-white border border-gray-200 rounded-xl p-4">
              <div className="text-xs text-gray-500 uppercase tracking-wide mb-2">{label}</div>
              <div className="text-2xl font-bold" style={{ color }}>{value}</div>
            </div>
          ))}
        </div>
      )}

      {/* Correction breakdown */}
      {stats?.top_corrections && Object.keys(stats.top_corrections).length > 0 && (
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">Top AI Corrections (where AI was wrong)</h2>
          <div className="space-y-2">
            {Object.entries(stats.top_corrections).map(([key, count]) => (
              <div key={key} className="flex items-center gap-3">
                <div className="flex-1 text-xs text-gray-700 font-mono">{key}</div>
                <div className="text-xs font-semibold text-red-400">{count}×</div>
                <div className="w-24 h-1.5 bg-gray-200 rounded-full overflow-hidden">
                  <div className="h-full bg-red-500 rounded-full"
                    style={{ width: `${Math.min(100, count / Math.max(...Object.values(stats.top_corrections)) * 100)}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* How to use */}
      <div className="bg-white border border-gray-200 rounded-xl p-5">
        <h2 className="text-sm font-semibold text-gray-700 mb-3">How to Use This Data for Retraining</h2>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 text-xs text-gray-600">
          <div className="space-y-1">
            <div className="text-brand-400 font-semibold">Step 1 — Label cases</div>
            <p>Open any validation case → Feedback tab → mark AI decision as Correct or Incorrect.</p>
          </div>
          <div className="space-y-1">
            <div className="text-brand-400 font-semibold">Step 2 — Export JSONL</div>
            <p>Click "Export Training Data" to download a JSONL file with all labeled cases and their features.</p>
          </div>
          <div className="space-y-1">
            <div className="text-brand-400 font-semibold">Step 3 — Retrain</div>
            <p>Use the JSONL as labeled training data to fine-tune confidence thresholds, retrain classifiers, or improve OCR post-processing rules.</p>
          </div>
        </div>
      </div>

      {/* Labeled cases table */}
      <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
        <div className="px-5 py-3 border-b border-gray-200">
          <h2 className="text-sm font-semibold text-gray-700">Labeled Cases</h2>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase tracking-wide">
              <th className="text-left px-5 py-3">Case ID</th>
              <th className="text-left px-5 py-3">AI Decision</th>
              <th className="text-left px-5 py-3">Correct?</th>
              <th className="text-left px-5 py-3">Should Be</th>
              <th className="text-left px-5 py-3">Labeled By</th>
              <th className="text-left px-5 py-3">Notes</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={6} className="text-center py-10 text-gray-600">Loading…</td></tr>
            ) : labels.length === 0 ? (
              <tr>
                <td colSpan={6} className="text-center py-10 text-gray-600">
                  No labels yet. Open a case → Feedback tab to start labeling.
                </td>
              </tr>
            ) : labels.map(lb => (
              <tr key={lb.id} className="border-b border-gray-200/50 hover:bg-gray-100/30 transition-colors">
                <td className="px-5 py-3 font-mono text-xs text-gray-600">{lb.case_id.slice(0, 8)}…</td>
                <td className="px-5 py-3 text-xs text-gray-700">{lb.ai_decision?.replace(/_/g,' ') || '—'}</td>
                <td className="px-5 py-3">
                  <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${lb.is_correct ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                    {lb.is_correct ? '✓ Correct' : '✗ Incorrect'}
                  </span>
                </td>
                <td className="px-5 py-3 text-xs text-gray-600">{lb.correct_decision?.replace(/_/g,' ') || '—'}</td>
                <td className="px-5 py-3 text-xs text-gray-500">{lb.labeled_by}</td>
                <td className="px-5 py-3 text-xs text-gray-500 max-w-[160px] truncate">{lb.label_notes || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {labels.length > 0 && (
          <div className="px-5 py-3 text-xs text-gray-600">{labels.length} label{labels.length !== 1 ? 's' : ''}</div>
        )}
      </div>
    </div>
  )
}
