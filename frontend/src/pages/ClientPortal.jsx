import { useState, useEffect, useRef } from 'react'
import { useAuth } from '../context/AuthContext'

const STATUS_COLORS = {
  auto_approved:     'text-green-700 bg-green-100 border border-green-200',
  soft_flagged:      'text-yellow-700 bg-yellow-100 border border-yellow-200',
  reviewed_approved: 'text-green-700 bg-green-100 border border-green-200',
  human_queue:       'text-blue-700 bg-blue-100 border border-blue-200',
  hard_blocked:      'text-red-700 bg-red-100 border border-red-200',
  reviewed_rejected: 'text-red-700 bg-red-100 border border-red-200',
  pending:           'text-gray-600 bg-gray-100 border border-gray-200',
  processing:        'text-purple-700 bg-purple-100 border border-purple-200',
}

function StatCard({ label, value, color = 'text-gray-900' }) {
  return (
    <div className="bg-white rounded-xl p-5 border border-gray-200">
      <div className="text-xs text-gray-600 uppercase tracking-wider mb-1">{label}</div>
      <div className={`text-3xl font-bold ${color}`}>{value ?? '—'}</div>
    </div>
  )
}

export default function ClientPortal() {
  const { user, token } = useAuth()
  const [stats, setStats] = useState(null)
  const [cases, setCases] = useState([])
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [uploadMsg, setUploadMsg] = useState(null)
  const [countryCode, setCountryCode] = useState('')
  const fileRef = useRef()

  const headers = { Authorization: `Bearer ${token}` }

  const loadData = () => {
    setLoading(true)
    Promise.all([
      fetch('/api/client/stats', { headers }).then(r => r.json()),
      fetch('/api/client/cases?limit=20', { headers }).then(r => r.json()),
    ]).then(([s, c]) => {
      setStats(s)
      setCases(Array.isArray(c) ? c : [])
    }).catch(console.error)
      .finally(() => setLoading(false))
  }

  useEffect(loadData, [])

  const handleUpload = async (e) => {
    e.preventDefault()
    const file = fileRef.current?.files?.[0]
    if (!file) return
    setUploading(true)
    setUploadMsg(null)
    const fd = new FormData()
    fd.append('file', file)
    if (countryCode) fd.append('country_code', countryCode)
    try {
      const res = await fetch('/api/client/submit', { method: 'POST', headers, body: fd })
      const data = await res.json()
      if (res.ok) {
        setUploadMsg({ type: 'success', text: `Case ${data.case_number} submitted successfully` })
        fileRef.current.value = ''
        loadData()
      } else {
        setUploadMsg({ type: 'error', text: data.detail || 'Upload failed' })
      }
    } catch (err) {
      setUploadMsg({ type: 'error', text: String(err) })
    } finally {
      setUploading(false)
    }
  }

  if (loading) return <div className="p-8 text-gray-600">Loading client portal…</div>

  return (
    <div className="p-6 space-y-6 max-w-5xl">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-gray-900">Client Portal</h1>
        <p className="text-sm text-gray-600 mt-0.5">
          Organisation: <span className="text-brand-400 font-medium">{user?.client_org || stats?.client_org || '—'}</span>
        </p>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard label="Total Cases"    value={stats.total} />
          <StatCard label="Approved"       value={stats.approved}       color="text-green-600" />
          <StatCard label="Pending Review" value={stats.pending_review} color="text-blue-600" />
          <StatCard label="Blocked"        value={stats.blocked}        color="text-red-600" />
        </div>
      )}

      {/* Upload */}
      <div className="bg-white rounded-xl p-5 border border-gray-200">
        <h2 className="text-sm font-semibold text-gray-900 mb-3">Submit a New Case</h2>
        <form onSubmit={handleUpload} className="flex flex-wrap items-end gap-3">
          <div className="flex-1 min-w-48">
            <label className="block text-xs text-gray-600 mb-1">File (image / PDF)</label>
            <input
              ref={fileRef}
              type="file"
              accept=".jpg,.jpeg,.png,.pdf"
              className="block w-full text-sm text-gray-700 file:mr-3 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:bg-brand-600 file:text-white hover:file:bg-brand-500 cursor-pointer"
            />
          </div>
          <div className="w-28">
            <label className="block text-xs text-gray-600 mb-1">Country code</label>
            <input
              type="text"
              maxLength={3}
              placeholder="e.g. UK"
              value={countryCode}
              onChange={e => setCountryCode(e.target.value.toUpperCase())}
              className="w-full bg-white border border-gray-300 rounded-md px-2 py-1.5 text-sm text-gray-900 placeholder-gray-400 focus:outline-none focus:border-brand-500"
            />
          </div>
          <button
            type="submit"
            disabled={uploading}
            className="bg-brand-600 hover:bg-brand-500 disabled:opacity-50 text-white text-sm font-medium px-4 py-1.5 rounded-md transition"
          >
            {uploading ? 'Uploading…' : 'Submit'}
          </button>
        </form>
        {uploadMsg && (
          <div className={`mt-3 text-sm px-3 py-2 rounded-md ${uploadMsg.type === 'success' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
            {uploadMsg.text}
          </div>
        )}
      </div>

      {/* Cases table */}
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        <div className="px-5 py-3 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-gray-900">Your Cases</h2>
          <button onClick={loadData} className="text-xs text-gray-600 hover:text-gray-900 transition">Refresh</button>
        </div>
        {cases.length === 0 ? (
          <div className="p-8 text-center text-gray-500">No cases submitted yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-gray-500 border-b border-gray-200">
                  <th className="px-4 py-2">Case #</th>
                  <th className="px-4 py-2">Plate</th>
                  <th className="px-4 py-2">Type</th>
                  <th className="px-4 py-2">Country</th>
                  <th className="px-4 py-2">Confidence</th>
                  <th className="px-4 py-2">Status</th>
                  <th className="px-4 py-2">Submitted</th>
                </tr>
              </thead>
              <tbody>
                {cases.map(c => (
                  <tr key={c.id} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="px-4 py-2.5 font-mono text-xs text-gray-700">{c.case_number}</td>
                    <td className="px-4 py-2.5 font-mono text-xs text-gray-900">{c.detected_plate || '—'}</td>
                    <td className="px-4 py-2.5 text-xs text-gray-600 capitalize">{c.input_type}</td>
                    <td className="px-4 py-2.5 text-xs text-gray-600">{c.country_code || '—'}</td>
                    <td className="px-4 py-2.5 text-xs text-gray-700">
                      {c.confidence_score != null ? (c.confidence_score * 100).toFixed(1) + '%' : '—'}
                    </td>
                    <td className="px-4 py-2.5">
                      <span className={`px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[c.status] || 'text-gray-600 bg-gray-100'}`}>
                        {c.status?.replace(/_/g, ' ')}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-xs text-gray-500">
                      {new Date(c.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
