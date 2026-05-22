import { useEffect, useState } from 'react'
import { api } from '../api'
import Badge from '../components/Badge'
import StatCard from '../components/StatCard'

function exportCSV(queue) {
  const cols = [
    'priority', 'case_number', 'detected_plate', 'country_code', 'status',
    'confidence_score', 'flags', 'decision_reason', 'sla_deadline',
    'assigned_reviewer', 'is_resolved', 'created_at',
  ]
  const escape = v => `"${String(v ?? '').replace(/"/g, '""')}"`
  const rows = [
    cols.join(','),
    ...queue.map(item => cols.map(col => {
      if (col === 'case_number')      return escape(item.case?.case_number)
      if (col === 'detected_plate')   return escape(item.case?.detected_plate)
      if (col === 'country_code')     return escape(item.case?.country_code)
      if (col === 'status')           return escape(item.case?.status)
      if (col === 'confidence_score') return escape(item.case?.confidence_score != null ? (item.case.confidence_score * 100).toFixed(1) + '%' : '')
      if (col === 'flags')            return escape((item.case?.flags ?? []).join('; '))
      if (col === 'decision_reason')  return escape(item.case?.decision_reason)
      return escape(item[col])
    }).join(',')),
  ]
  const blob = new Blob([rows.join('\n')], { type: 'text/csv' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `tvvs-review-queue-${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

export default function ReviewQueue() {
  const [queue, setQueue] = useState([])
  const [stats, setStats] = useState(null)
  const [selected, setSelected] = useState(null)
  const [decision, setDecision] = useState({ decision: 'approved', reason_code: '', notes: '', reviewer: 'analyst' })
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [showResolved, setShowResolved] = useState(false)

  const load = () => {
    setLoading(true)
    Promise.all([api.queue(showResolved), api.queueStats()])
      .then(([q, s]) => { setQueue(q); setStats(s) })
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [showResolved])

  const submit = async () => {
    if (!selected) return
    setSubmitting(true)
    try {
      await api.decide(selected.id, decision)
      setSelected(null)
      load()
    } finally {
      setSubmitting(false)
    }
  }

  const slaColor = (deadline) => {
    if (!deadline) return 'text-gray-500'
    const mins = (new Date(deadline) - Date.now()) / 60000
    if (mins < 0) return 'text-red-400'
    if (mins < 30) return 'text-yellow-400'
    return 'text-green-400'
  }

  const formatSla = (deadline) => {
    if (!deadline) return '—'
    const mins = Math.round((new Date(deadline) - Date.now()) / 60000)
    if (mins < 0) return `${Math.abs(mins)}m overdue`
    if (mins < 60) return `${mins}m left`
    return `${Math.round(mins / 60)}h left`
  }

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Review Queue</h1>
          <p className="text-gray-600 text-sm mt-1">Human review for flagged and queued cases</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setShowResolved(r => !r)}
            className="px-3 py-2 bg-gray-100 border border-gray-300 text-xs text-gray-700 rounded-lg hover:border-gray-400 transition-colors">
            {showResolved ? 'Show Pending' : 'Show Resolved'}
          </button>
          <button
            onClick={() => exportCSV(queue)}
            className="flex items-center gap-2 px-3 py-2 bg-green-50 hover:bg-green-100 border border-green-200 text-green-700 text-xs font-medium rounded-lg transition-colors"
          >
            ↓ Export CSV ({queue.length})
          </button>
        </div>
      </div>

      {stats && (
        <div className="grid grid-cols-3 gap-4">
          <StatCard label="Pending Review" value={stats.pending} color="yellow" />
          <StatCard label="SLA Overdue" value={stats.overdue} color="red" />
          <StatCard label="Critical Priority" value={stats.critical_priority} color="red" sub="Priority ≤ 2" />
        </div>
      )}

      <div className="flex gap-6">
        {/* Queue table */}
        <div className={`flex-1 bg-white border border-gray-200 rounded-xl overflow-hidden ${selected ? 'max-w-[55%]' : ''}`}>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase tracking-wide">
                <th className="text-left px-4 py-3">Priority</th>
                <th className="text-left px-4 py-3">Case</th>
                <th className="text-left px-4 py-3">Plate</th>
                <th className="text-left px-4 py-3">Country</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-left px-4 py-3">SLA</th>
                <th className="text-left px-4 py-3">Flags</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={7} className="text-center py-10 text-gray-600">Loading...</td></tr>
              ) : queue.length === 0 ? (
                <tr><td colSpan={7} className="text-center py-10 text-gray-600">
                  {showResolved ? 'No resolved items' : 'Queue is empty'}
                </td></tr>
              ) : queue.map(item => (
                <tr key={item.id}
                  onClick={() => setSelected(selected?.id === item.id ? null : item)}
                  className={`border-b border-gray-200/50 hover:bg-gray-200/50 cursor-pointer transition-colors ${
                    selected?.id === item.id ? 'bg-gray-100' : ''
                  }`}>
                  <td className="px-4 py-3">
                    <PriorityBadge priority={item.priority} />
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-gray-600">{item.case?.case_number ?? item.case_id.slice(0, 8)}</td>
                  <td className="px-4 py-3 font-mono text-sm text-gray-900 font-semibold">{item.case?.detected_plate ?? '—'}</td>
                  <td className="px-4 py-3 text-gray-600 text-xs">{item.case?.country_code ?? '—'}</td>
                  <td className="px-4 py-3"><Badge value={item.case?.status} /></td>
                  <td className={`px-4 py-3 text-xs font-medium ${slaColor(item.sla_deadline)}`}>
                    {formatSla(item.sla_deadline)}
                  </td>
                  <td className="px-4 py-3">
                    {(item.case?.flags ?? []).length > 0
                      ? <span className="text-xs text-red-400">{item.case.flags.length} flag{item.case.flags.length > 1 ? 's' : ''}</span>
                      : <span className="text-xs text-gray-600">—</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Decision panel */}
        {selected && !showResolved && (
          <div className="w-80 shrink-0 bg-white border border-gray-200 rounded-xl p-5 space-y-4">
            <div className="flex items-start justify-between">
              <div>
                <div className="font-mono text-xs text-gray-500">{selected.case?.case_number}</div>
                <div className="font-bold text-gray-900 text-xl mt-1">{selected.case?.detected_plate ?? '—'}</div>
              </div>
              <button onClick={() => setSelected(null)} className="text-gray-600 hover:text-gray-900 text-lg">×</button>
            </div>

            <div className="space-y-1.5">
              {[
                ['Country', selected.case?.country_code],
                ['Make', selected.case?.detected_make],
                ['Color', selected.case?.detected_color],
                ['Type', selected.case?.detected_vehicle_type],
                ['Confidence', selected.case?.confidence_score != null ? `${(selected.case.confidence_score * 100).toFixed(1)}%` : null],
              ].map(([l, v]) => (
                <div key={l} className="flex justify-between">
                  <span className="text-xs text-gray-500">{l}</span>
                  <span className="text-xs text-gray-700">{v ?? '—'}</span>
                </div>
              ))}
            </div>

            {selected.case?.flags?.length > 0 && (
              <div>
                <div className="text-xs text-gray-500 mb-1.5 font-medium uppercase tracking-wide">Flags</div>
                <div className="space-y-1">
                  {selected.case.flags.map((f, i) => (
                    <div key={i} className="bg-red-900/20 border border-red-800/30 rounded px-2 py-1 text-xs text-red-300">{f}</div>
                  ))}
                </div>
              </div>
            )}

            {selected.case?.decision_reason && (
              <div className="bg-gray-100 rounded-lg p-3">
                <div className="text-xs text-gray-500 mb-1 font-medium">SYSTEM REASON</div>
                <p className="text-xs text-gray-700 leading-relaxed">{selected.case.decision_reason}</p>
              </div>
            )}

            {/* Decision form */}
            <div className="border-t border-gray-200 pt-4 space-y-3">
              <div className="text-xs text-gray-600 font-medium uppercase tracking-wide">Your Decision</div>

              <div className="flex gap-2">
                {['approved', 'rejected', 'escalate'].map(d => (
                  <button key={d} onClick={() => setDecision(dec => ({ ...dec, decision: d }))}
                    className={`flex-1 py-2 rounded-lg text-xs font-semibold border transition-colors ${
                      decision.decision === d
                        ? d === 'approved' ? 'bg-green-700 border-green-600 text-white'
                          : d === 'rejected' ? 'bg-red-700 border-red-600 text-white'
                          : 'bg-blue-700 border-blue-600 text-white'
                        : 'bg-gray-100 border-gray-300 text-gray-600 hover:border-gray-400'
                    }`}>{d}</button>
                ))}
              </div>

              <input type="text" placeholder="Reason code (e.g. PLATE_OK)"
                value={decision.reason_code}
                onChange={e => setDecision(d => ({ ...d, reason_code: e.target.value }))}
                className="w-full bg-gray-100 border border-gray-300 text-xs text-gray-900 rounded-lg px-3 py-2 focus:outline-none focus:border-brand-500" />

              <textarea placeholder="Notes (optional)"
                value={decision.notes}
                onChange={e => setDecision(d => ({ ...d, notes: e.target.value }))}
                rows={3}
                className="w-full bg-gray-100 border border-gray-300 text-xs text-gray-900 rounded-lg px-3 py-2 focus:outline-none focus:border-brand-500 resize-none" />

              <input type="text" placeholder="Reviewer name"
                value={decision.reviewer}
                onChange={e => setDecision(d => ({ ...d, reviewer: e.target.value }))}
                className="w-full bg-gray-100 border border-gray-300 text-xs text-gray-900 rounded-lg px-3 py-2 focus:outline-none focus:border-brand-500" />

              <button onClick={submit} disabled={submitting}
                className="w-full py-2.5 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-semibold rounded-lg transition-colors">
                {submitting ? 'Submitting...' : 'Submit Decision'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function PriorityBadge({ priority }) {
  const p = Number(priority)
  if (p <= 1) return <span className="text-xs font-bold text-red-400">P1 CRITICAL</span>
  if (p <= 2) return <span className="text-xs font-bold text-orange-400">P2 HIGH</span>
  if (p <= 5) return <span className="text-xs font-medium text-yellow-400">P{p} MED</span>
  return <span className="text-xs text-gray-500">P{p} LOW</span>
}
