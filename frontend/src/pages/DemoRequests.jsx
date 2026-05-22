import { useState, useEffect, useCallback } from 'react'
import { api } from '../api'

const STATUS_COLORS = {
  pending:   'bg-yellow-100 text-yellow-700 border-yellow-200/40',
  scheduled: 'bg-blue-100 text-blue-700 border-blue-200/40',
  completed: 'bg-green-100 text-green-700 border-green-700/40',
  analyzed:  'bg-purple-100 text-purple-700 border-purple-200/40',
  cancelled: 'bg-gray-100/40 text-gray-600 border-gray-300/40',
}

const SERVICE_LABELS = {
  vehicle_validation: 'Vehicle Validation',
  traffic_studies:    'Traffic Studies',
  analytics:          'Analytics',
  full_suite:         'Full Suite',
}

function Badge({ status }) {
  return (
    <span className={`text-xs font-medium px-2 py-0.5 rounded-full border capitalize ${STATUS_COLORS[status] ?? STATUS_COLORS.pending}`}>
      {status}
    </span>
  )
}

function GoogleConnect() {
  const [status, setStatus] = useState(null)
  const [exchanging, setExchanging] = useState(false)

  const load = () => {
    api.demoGoogleStatus()
       .then(setStatus)
       .catch(() => setStatus({ connected: false, reason: 'Failed to check' }))
  }

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const code = params.get('code')
    const googleConnected = params.get('google_connected')

    if (code) {
      // Google redirected back to http://localhost?code=... — exchange the code
      window.history.replaceState({}, '', window.location.pathname)
      setExchanging(true)
      api.demoGoogleAuthCode(code)
        .then(() => load())
        .catch(() => setStatus({ connected: false, reason: 'Code exchange failed — try again' }))
        .finally(() => setExchanging(false))
    } else {
      load()
      if (googleConnected) {
        window.history.replaceState({}, '', window.location.pathname)
      }
    }
  }, [])

  if (exchanging) return <div className="text-xs text-gray-500">Connecting Google Calendar…</div>
  if (!status) return <div className="text-xs text-gray-500">Checking Google connection…</div>

  if (status.connected) {
    return (
      <div className="flex items-center gap-2 text-xs text-green-600">
        <span className="w-2 h-2 rounded-full bg-green-500"></span>
        Google Calendar connected — Meet scheduling is ready
      </div>
    )
  }

  return (
    <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 space-y-3">
      <div className="text-sm font-medium text-yellow-700">Google Calendar not connected</div>
      {status.needs_auth && status.auth_url ? (
        <>
          <p className="text-xs text-gray-600">
            Click the button below, sign in with <strong className="text-gray-900">gowrisainath@intelliverify.ai</strong>,
            and approve access. You'll be redirected back automatically.
          </p>
          <a
            href={status.auth_url}
            className="inline-block bg-brand-600 hover:bg-brand-700 text-white text-xs font-medium px-4 py-2 rounded-lg transition-colors"
          >
            Connect Google Calendar →
          </a>
        </>
      ) : (
        <p className="text-xs text-gray-600">{status.reason || 'Set GOOGLE_CREDENTIALS_FILE in .env'}</p>
      )}
    </div>
  )
}

function AnalysisPanel({ analysis }) {
  if (!analysis) return null

  const sections = [
    { key: 'summary',               label: 'Summary',               isText: true },
    { key: 'sentiment',             label: 'Sentiment',             isText: true },
    { key: 'new_requirements',      label: 'New Requirements',      isText: false },
    { key: 'pain_points',           label: 'Pain Points',           isText: false },
    { key: 'upgrade_opportunities', label: 'Upgrade Opportunities', isText: false },
    { key: 'next_steps',            label: 'Next Steps',            isText: false },
    { key: 'objections',            label: 'Objections',            isText: false },
    { key: 'budget_signals',        label: 'Budget Signals',        isText: false },
  ]

  if (analysis.raw) {
    return (
      <pre className="text-xs text-gray-700 bg-gray-100 rounded p-3 whitespace-pre-wrap">{analysis.raw}</pre>
    )
  }

  return (
    <div className="space-y-3">
      {sections.map(({ key, label, isText }) => {
        const val = analysis[key]
        if (!val || (Array.isArray(val) && val.length === 0)) return null
        return (
          <div key={key}>
            <div className="text-xs font-semibold text-gray-600 uppercase tracking-wider mb-1">{label}</div>
            {isText ? (
              <p className="text-sm text-gray-900">{val}</p>
            ) : (
              <ul className="space-y-1">
                {val.map((item, i) => (
                  <li key={i} className="text-sm text-gray-700 flex gap-2">
                    <span className="text-brand-400 shrink-0">•</span>{item}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )
      })}
    </div>
  )
}

function DemoRow({ req, onAction }) {
  const [expanded, setExpanded] = useState(false)
  const [transcript, setTranscript] = useState('')
  const [transcriptMode, setTranscriptMode] = useState(false)
  const [loading, setLoading] = useState('')
  const [msg, setMsg] = useState('')

  const act = async (label, fn) => {
    setLoading(label); setMsg('')
    try {
      const res = await fn()
      setMsg(res.message || res.status || JSON.stringify(res))
      onAction()
    } catch (e) {
      setMsg(`Error: ${e.message}`)
    } finally {
      setLoading('')
    }
  }

  return (
    <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
      <div className="px-4 py-3 flex items-center gap-3 cursor-pointer hover:bg-gray-200/50 transition-colors"
           onClick={() => setExpanded(e => !e)}>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-medium text-gray-900 text-sm">{req.name}</span>
            <span className="text-gray-500 text-xs">·</span>
            <span className="text-gray-600 text-xs">{req.organization}</span>
            <Badge status={req.status} />
            <span className="text-xs text-gray-600 bg-gray-100 px-2 py-0.5 rounded-full">
              {SERVICE_LABELS[req.service_type] ?? req.service_type}
            </span>
          </div>
          <div className="text-xs text-gray-500 mt-0.5">
            {req.preferred_date} {req.preferred_time} {req.timezone} · {req.email}
          </div>
        </div>
        <span className="text-gray-600 text-sm">{expanded ? '▲' : '▼'}</span>
      </div>

      {expanded && (
        <div className="border-t border-gray-200 px-4 py-4 space-y-4">
          {req.message && (
            <div className="text-sm text-gray-600 bg-gray-200/50 rounded-lg p-3">
              "{req.message}"
            </div>
          )}

          {/* Action buttons */}
          <div className="flex flex-wrap gap-2">
            <ActionBtn
              label="Schedule Meet"
              active={loading === 'schedule'}
              disabled={['scheduled', 'completed', 'analyzed'].includes(req.status)}
              onClick={() => act('schedule', () => api.demoSchedule(req.id))}
            />
            <ActionBtn
              label="Generate PPT"
              active={loading === 'ppt'}
              onClick={() => act('ppt', () => api.demoGeneratePPT(req.id))}
            />
            {req.ppt_path && (
              <a href={`/api/demo/requests/${req.id}/ppt/download`}
                 className="text-xs bg-green-50 hover:bg-green-100 border border-green-200 text-green-700 px-3 py-1.5 rounded-lg transition-colors">
                ⬇ Download PPT
              </a>
            )}
            <ActionBtn
              label="Analyse Transcript"
              active={loading === 'analyze'}
              onClick={() => setTranscriptMode(t => !t)}
            />
            <ActionBtn
              label="Mark Completed"
              active={loading === 'complete'}
              disabled={req.status === 'completed' || req.status === 'analyzed'}
              onClick={() => act('complete', () => api.demoUpdateStatus(req.id, 'completed'))}
            />
            <ActionBtn
              label="Cancel"
              active={loading === 'cancel'}
              disabled={req.status === 'cancelled'}
              danger
              onClick={() => act('cancel', () => api.demoUpdateStatus(req.id, 'cancelled'))}
            />
          </div>

          {req.meet_link && (
            <div className="flex items-center gap-2 text-xs">
              <span className="text-gray-500">Meet link:</span>
              <a href={req.meet_link} target="_blank" rel="noreferrer"
                 className="text-brand-400 hover:underline truncate">{req.meet_link}</a>
            </div>
          )}

          {msg && (
            <p className={`text-xs ${msg.startsWith('Error') ? 'text-red-400' : 'text-green-400'}`}>{msg}</p>
          )}

          {transcriptMode && (
            <div className="space-y-2">
              <label className="block text-xs text-gray-600">Paste meeting transcript</label>
              <textarea
                value={transcript}
                onChange={e => setTranscript(e.target.value)}
                rows={6}
                placeholder="Paste the Google Meet transcript here…"
                className="w-full bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-xs text-gray-900 resize-none focus:outline-none focus:border-brand-500"
              />
              <button
                disabled={!transcript.trim() || loading === 'analyze'}
                onClick={() => act('analyze', () => api.demoAnalyzeTranscript(req.id, transcript))}
                className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-xs px-4 py-1.5 rounded-lg transition-colors"
              >
                {loading === 'analyze' ? 'Analysing…' : 'Analyse with Claude AI'}
              </button>
            </div>
          )}

          {req.ai_analysis && (
            <div className="bg-gray-200/50 rounded-xl p-4">
              <div className="text-xs font-semibold text-brand-400 uppercase tracking-wider mb-3">
                AI Analysis
              </div>
              <AnalysisPanel analysis={req.ai_analysis} />
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function ActionBtn({ label, onClick, active, disabled, danger }) {
  return (
    <button
      onClick={onClick}
      disabled={disabled || active}
      className={`text-xs px-3 py-1.5 rounded-lg border transition-colors disabled:opacity-40 disabled:cursor-not-allowed ${
        danger
          ? 'bg-red-50 hover:bg-red-100 border-red-200 text-red-700'
          : 'bg-gray-100 hover:bg-gray-200 border-gray-300 text-gray-700 hover:text-gray-900'
      }`}
    >
      {active ? '…' : label}
    </button>
  )
}

export default function DemoRequests() {
  const [requests, setRequests] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')

  const load = useCallback(() => {
    setLoading(true)
    api.demoRequests(filter === 'all' ? null : filter)
       .then(setRequests)
       .catch(console.error)
       .finally(() => setLoading(false))
  }, [filter])

  useEffect(() => { load() }, [load])

  const counts = requests.reduce((acc, r) => {
    acc[r.status] = (acc[r.status] || 0) + 1
    return acc
  }, {})

  const FILTERS = ['all', 'pending', 'scheduled', 'completed', 'analyzed', 'cancelled']

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Demo Requests</h1>
          <p className="text-sm text-gray-500 mt-0.5">{requests.length} total</p>
        </div>
        <button onClick={load}
                className="text-xs bg-gray-100 hover:bg-gray-200 border border-gray-300 text-gray-600 hover:text-gray-900 px-3 py-1.5 rounded-lg transition-colors">
          Refresh
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {['pending', 'scheduled', 'completed', 'analyzed', 'cancelled'].map(s => (
          <div key={s} className="bg-white border border-gray-200 rounded-xl p-3">
            <div className="text-xl font-bold text-gray-900">{counts[s] || 0}</div>
            <div className="text-xs text-gray-500 capitalize">{s}</div>
          </div>
        ))}
      </div>

      {/* Google connection */}
      <GoogleConnect />

      {/* Filter tabs */}
      <div className="flex gap-1 flex-wrap">
        {FILTERS.map(f => (
          <button key={f}
                  onClick={() => setFilter(f)}
                  className={`text-xs px-3 py-1.5 rounded-lg capitalize transition-colors ${
                    filter === f
                      ? 'bg-brand-600 text-white'
                      : 'bg-gray-100 text-gray-600 hover:text-gray-900'
                  }`}>
            {f}
          </button>
        ))}
      </div>

      {/* List */}
      {loading ? (
        <div className="text-center py-12 text-gray-600">Loading…</div>
      ) : requests.length === 0 ? (
        <div className="text-center py-12 space-y-2">
          <div className="text-3xl text-gray-700">◎</div>
          <div className="text-gray-500 text-sm">No demo requests yet</div>
          <div className="text-xs text-gray-600">Share your demo booking link: <span className="text-brand-400">intelliverify.ai/demo</span></div>
        </div>
      ) : (
        <div className="space-y-3">
          {requests.map(req => (
            <DemoRow key={req.id} req={req} onAction={load} />
          ))}
        </div>
      )}
    </div>
  )
}
