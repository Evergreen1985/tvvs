import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'

function MetricCard({ label, value, subtitle, color = 'text-gray-900', bg = 'bg-gray-100' }) {
  const display = value === null || value === undefined ? '—' : typeof value === 'number' ? (value * 100).toFixed(1) + '%' : value
  return (
    <div className={`${bg} rounded-xl p-5 border border-gray-300`}>
      <div className="text-xs text-gray-600 uppercase tracking-wider mb-1">{label}</div>
      <div className={`text-3xl font-bold ${color} mb-1`}>{display}</div>
      {subtitle && <div className="text-xs text-gray-500">{subtitle}</div>}
    </div>
  )
}

function ConfusionMatrix({ tp, fp, fn, tn }) {
  const total = tp + fp + fn + tn
  const pct = v => total > 0 ? ((v / total) * 100).toFixed(1) + '%' : '—'
  const Cell = ({ v, label, bg }) => (
    <div className={`${bg} rounded-lg p-4 text-center`}>
      <div className="text-2xl font-bold text-gray-900">{v}</div>
      <div className="text-xs text-gray-700 mt-1">{pct(v)}</div>
      <div className="text-xs text-gray-600 mt-0.5">{label}</div>
    </div>
  )
  return (
    <div className="bg-gray-100 rounded-xl p-5 border border-gray-300">
      <h3 className="text-sm font-semibold text-gray-700 mb-4">Confusion Matrix</h3>
      <div className="grid grid-cols-2 gap-3 mb-2">
        <Cell v={tp} label="True Positive" bg="bg-green-900/60 border border-green-700" />
        <Cell v={fp} label="False Positive" bg="bg-red-900/60 border border-red-700" />
        <Cell v={fn} label="False Negative" bg="bg-yellow-900/60 border border-yellow-700" />
        <Cell v={tn} label="True Negative" bg="bg-blue-900/60 border border-blue-700" />
      </div>
      <div className="text-xs text-gray-500 text-center mt-2">Total labeled: {tp + fp + fn + tn}</div>
    </div>
  )
}

function GaugeBar({ value, label, color = 'bg-brand-500' }) {
  const pct = value !== null && value !== undefined ? Math.round(value * 100) : null
  return (
    <div className="mb-3">
      <div className="flex justify-between text-xs text-gray-600 mb-1">
        <span>{label}</span>
        <span className="font-mono font-semibold text-gray-900">{pct !== null ? pct + '%' : '—'}</span>
      </div>
      <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
        <div className={`h-2 ${color} rounded-full transition-all`} style={{ width: pct !== null ? pct + '%' : '0%' }} />
      </div>
    </div>
  )
}

export default function PerformanceMetrics() {
  const { token } = useAuth()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const load = () => {
    setLoading(true)
    fetch('/api/analytics/ml-metrics', { headers: { Authorization: `Bearer ${token}` } })
      .then(r => r.ok ? r.json() : Promise.reject(r.statusText))
      .then(d => { setData(d); setError(null) })
      .catch(e => setError(String(e)))
      .finally(() => setLoading(false))
  }

  useEffect(load, [])

  if (loading) return <div className="p-8 text-gray-600">Loading metrics…</div>
  if (error)   return <div className="p-8 text-red-400">Error: {error}</div>

  const noData = !data || data.total_labeled === 0

  return (
    <div className="p-6 space-y-6 max-w-5xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">ML Performance Metrics</h1>
          <p className="text-sm text-gray-600 mt-0.5">Computed from {data?.total_labeled ?? 0} human-labeled feedback records</p>
        </div>
        <button onClick={load} className="text-xs bg-gray-100 hover:bg-gray-200 text-gray-700 px-3 py-1.5 rounded-lg border border-gray-300 transition">
          Refresh
        </button>
      </div>

      {noData ? (
        <div className="bg-gray-100 rounded-xl p-10 text-center border border-gray-300">
          <div className="text-4xl mb-3">📊</div>
          <div className="text-gray-700 font-medium">No labeled feedback yet</div>
          <div className="text-sm text-gray-500 mt-1">Label cases in the Feedback &amp; Retrain module to see precision / recall metrics here.</div>
        </div>
      ) : (
        <>
          {/* Primary metrics */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <MetricCard label="Accuracy"  value={data.accuracy}   subtitle="Overall correct decisions" color="text-green-400" />
            <MetricCard label="Precision" value={data.precision}  subtitle="Of approvals, how many were right" color="text-blue-400" />
            <MetricCard label="Recall"    value={data.recall}     subtitle="Of good cases, how many approved" color="text-purple-400" />
            <MetricCard label="F1 Score"  value={data.f1}         subtitle="Harmonic mean of P & R" color="text-brand-400" />
          </div>

          {/* Error rates */}
          <div className="grid grid-cols-2 gap-4">
            <MetricCard label="False Positive Rate" value={data.fp_rate} subtitle={`${data.fp} false approvals`} color="text-red-400" bg="bg-gray-100" />
            <MetricCard label="False Negative Rate" value={data.fn_rate} subtitle={`${data.fn} missed rejections`} color="text-yellow-400" bg="bg-gray-100" />
          </div>

          {/* Visual bars + confusion matrix */}
          <div className="grid md:grid-cols-2 gap-4">
            <div className="bg-gray-100 rounded-xl p-5 border border-gray-300">
              <h3 className="text-sm font-semibold text-gray-700 mb-4">Score Overview</h3>
              <GaugeBar value={data.accuracy}  label="Accuracy"  color="bg-green-500" />
              <GaugeBar value={data.precision} label="Precision" color="bg-blue-500" />
              <GaugeBar value={data.recall}    label="Recall"    color="bg-purple-500" />
              <GaugeBar value={data.f1}        label="F1 Score"  color="bg-brand-500" />
            </div>
            <ConfusionMatrix tp={data.tp} fp={data.fp} fn={data.fn} tn={data.tn} />
          </div>

          {/* Per-decision confusion */}
          {data.confusion_by_decision && Object.keys(data.confusion_by_decision).length > 0 && (
            <div className="bg-gray-100 rounded-xl p-5 border border-gray-300">
              <h3 className="text-sm font-semibold text-gray-700 mb-3">Accuracy by AI Decision</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-xs text-gray-500 border-b border-gray-300">
                      <th className="pb-2 pr-4">AI Decision</th>
                      <th className="pb-2 pr-4 text-right">Correct</th>
                      <th className="pb-2 pr-4 text-right">Incorrect</th>
                      <th className="pb-2 text-right">Accuracy</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(data.confusion_by_decision).map(([decision, counts]) => {
                      const total = counts.correct + counts.incorrect
                      const acc = total > 0 ? ((counts.correct / total) * 100).toFixed(1) : '—'
                      return (
                        <tr key={decision} className="border-b border-gray-300/50">
                          <td className="py-2 pr-4 text-gray-700 font-mono text-xs">{decision}</td>
                          <td className="py-2 pr-4 text-right text-green-400">{counts.correct}</td>
                          <td className="py-2 pr-4 text-right text-red-400">{counts.incorrect}</td>
                          <td className="py-2 text-right text-gray-900 font-semibold">{acc}%</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Interpretation guide */}
          <div className="bg-white rounded-xl p-4 border border-gray-200 text-xs text-gray-500 space-y-1">
            <div className="font-semibold text-gray-600 mb-2">Metric definitions</div>
            <div><span className="text-gray-700">Precision</span> — of all cases the AI approved, what fraction was actually correct?</div>
            <div><span className="text-gray-700">Recall</span> — of all truly-good cases, what fraction did the AI approve?</div>
            <div><span className="text-gray-700">FP Rate</span> — how often does the AI incorrectly approve a bad case?</div>
            <div><span className="text-gray-700">FN Rate</span> — how often does the AI incorrectly reject a good case?</div>
          </div>
        </>
      )}
    </div>
  )
}
