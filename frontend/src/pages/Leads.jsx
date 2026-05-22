import { useEffect, useState } from 'react'
import { api } from '../api'
import Badge from '../components/Badge'
import StatCard from '../components/StatCard'
import EmailModal from '../components/EmailModal'

const STATUSES = ['new', 'contacted', 'qualified', 'closed']

function exportCSV(leads) {
  const cols = [
    'name', 'title', 'organization', 'org_type', 'country',
    'priority', 'total_score', 'fit_score', 'intent_score',
    'budget_signal', 'status', 'email', 'phone', 'linkedin_url',
    'source', 'source_url', 'hook', 'trigger_event', 'notes',
  ]
  const escape = v => `"${String(v ?? '').replace(/"/g, '""')}"`
  const rows = [
    cols.join(','),
    ...leads.map(l => cols.map(c => escape(l[c])).join(',')),
  ]
  const blob = new Blob([rows.join('\n')], { type: 'text/csv' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `tvvs-leads-${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

export default function Leads() {
  const [leads, setLeads] = useState([])
  const [stats, setStats] = useState(null)
  const [filter, setFilter] = useState({ priority: '', search: '' })
  const [selected, setSelected] = useState(null)
  const [notesDraft, setNotesDraft] = useState('')
  const [notesSaving, setNotesSaving] = useState(false)
  const [notesSaved, setNotesSaved] = useState(false)
  const [emailLead, setEmailLead] = useState(null)
  const [loading, setLoading] = useState(true)

  const load = () => {
    const params = {}
    if (filter.priority) params.priority = filter.priority
    Promise.all([api.leads(params), api.leadStats()])
      .then(([l, s]) => { setLeads(l); setStats(s) })
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [filter.priority])

  const filtered = filter.search
    ? leads.filter(l =>
        l.name.toLowerCase().includes(filter.search.toLowerCase()) ||
        l.organization.toLowerCase().includes(filter.search.toLowerCase()) ||
        l.country.toLowerCase().includes(filter.search.toLowerCase())
      )
    : leads

  const openLead = (lead) => {
    if (selected?.id === lead.id) { setSelected(null); return }
    setSelected(lead)
    setNotesDraft(lead.notes ?? '')
    setNotesSaved(false)
  }

  const saveNotes = async () => {
    if (!selected) return
    setNotesSaving(true)
    await api.updateLeadNotes(selected.id, notesDraft)
    setLeads(prev => prev.map(l => l.id === selected.id ? { ...l, notes: notesDraft } : l))
    setSelected(prev => ({ ...prev, notes: notesDraft }))
    setNotesSaving(false)
    setNotesSaved(true)
    setTimeout(() => setNotesSaved(false), 2000)
  }

  const changeStatus = async (lead, status) => {
    await api.updateLeadStatus(lead.id, status)
    setLeads(prev => prev.map(l => l.id === lead.id ? { ...l, status } : l))
    if (selected?.id === lead.id) setSelected(prev => ({ ...prev, status }))
  }

  return (
    <>
    {emailLead && (
      <EmailModal
        lead={emailLead}
        onClose={() => setEmailLead(null)}
        onNotesSaved={(merged) => {
          setLeads(prev => prev.map(l => l.id === emailLead.id ? { ...l, notes: merged } : l))
          if (selected?.id === emailLead.id) setSelected(prev => ({ ...prev, notes: merged }))
          setNotesDraft(merged)
        }}
      />
    )}
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Leads CRM</h1>
          <p className="text-gray-600 text-sm mt-1">Pipeline of qualified government & enterprise prospects</p>
        </div>
      </div>

      {stats && (
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          <StatCard label="Total Leads" value={stats.total} color="blue" />
          <StatCard label="Hot" value={stats.hot} color="red" sub="Score ≥ 75" />
          <StatCard label="Warm" value={stats.warm} color="yellow" sub="Score 50–74" />
          <StatCard label="Cold" value={stats.cold} color="gray" sub="Score < 50" />
          <StatCard label="Avg Score" value={stats.avg_score} color="purple" />
        </div>
      )}

      {/* Filters */}
      <div className="flex gap-3 flex-wrap items-center">
        <input
          type="text" placeholder="Search name, org, country..."
          value={filter.search}
          onChange={e => setFilter(f => ({ ...f, search: e.target.value }))}
          className="bg-gray-100 border border-gray-300 text-sm text-gray-900 rounded-lg px-3 py-2 w-64 focus:outline-none focus:border-brand-500"
        />
        {['', 'hot', 'warm', 'cold'].map(p => (
          <button key={p} onClick={() => setFilter(f => ({ ...f, priority: p }))}
            className={`px-3 py-2 rounded-lg text-xs font-medium border transition-colors ${
              filter.priority === p
                ? 'bg-brand-600 border-brand-500 text-white'
                : 'bg-gray-100 border-gray-300 text-gray-600 hover:border-gray-400'
            }`}>
            {p ? p.charAt(0).toUpperCase() + p.slice(1) : 'All'}
          </button>
        ))}
        <div className="flex-1" />
        <button
          onClick={() => exportCSV(filtered)}
          className="flex items-center gap-2 px-3 py-2 bg-green-50 hover:bg-green-100 border border-green-200 text-green-700 text-xs font-medium rounded-lg transition-colors"
        >
          ↓ Export CSV ({filtered.length})
        </button>
      </div>

      <div className="flex gap-6">
        {/* Table */}
        <div className={`flex-1 bg-white border border-gray-200 rounded-xl overflow-hidden ${selected ? 'max-w-[60%]' : ''}`}>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase tracking-wide">
                <th className="text-left px-4 py-3">Lead</th>
                <th className="text-left px-4 py-3">Organization</th>
                <th className="text-left px-4 py-3">Country</th>
                <th className="text-left px-4 py-3">Score</th>
                <th className="text-left px-4 py-3">Priority</th>
                <th className="text-left px-4 py-3">Budget</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-left px-4 py-3">Notes</th>
                <th className="px-4 py-3"></th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={7} className="text-center py-10 text-gray-600">Loading...</td></tr>
              ) : filtered.length === 0 ? (
                <tr><td colSpan={7} className="text-center py-10 text-gray-600">No leads found</td></tr>
              ) : filtered.map(lead => (
                <tr key={lead.id}
                  onClick={() => openLead(lead)}
                  className={`border-b border-gray-200/50 hover:bg-gray-200/50 cursor-pointer transition-colors ${
                    selected?.id === lead.id ? 'bg-gray-100' : ''
                  }`}>
                  <td className="px-4 py-3">
                    <div className="font-medium text-gray-900">{lead.name}</div>
                    <div className="text-xs text-gray-500">{lead.title}</div>
                  </td>
                  <td className="px-4 py-3 text-gray-700 text-xs max-w-[160px] truncate">{lead.organization}</td>
                  <td className="px-4 py-3 text-gray-600 text-xs">{lead.country}</td>
                  <td className="px-4 py-3">
                    <ScoreBar score={lead.total_score} />
                  </td>
                  <td className="px-4 py-3"><Badge value={lead.priority} /></td>
                  <td className="px-4 py-3 text-xs text-gray-700 font-medium">{lead.budget_signal ?? '—'}</td>
                  <td className="px-4 py-3"><Badge value={lead.status} /></td>
                  <td className="px-4 py-3 max-w-[180px]">
                    {lead.notes
                      ? <span className="text-xs text-gray-600 truncate block" title={lead.notes}>{lead.notes}</span>
                      : <span className="text-xs text-gray-600">—</span>}
                  </td>
                  <td className="px-4 py-3" onClick={e => e.stopPropagation()}>
                    <button
                      onClick={() => setEmailLead(lead)}
                      title="Generate outreach email"
                      className="px-2 py-1 bg-brand-600/20 hover:bg-brand-600 border border-brand-700 hover:border-brand-500 text-brand-400 hover:text-white text-xs rounded-lg transition-colors whitespace-nowrap"
                    >
                      ✉ Email
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Detail panel */}
        {selected && (
          <div className="w-80 shrink-0 bg-white border border-gray-200 rounded-xl p-5 space-y-4 overflow-y-auto max-h-[70vh]">
            <div className="flex items-start justify-between">
              <div>
                <div className="font-bold text-gray-900 text-base">{selected.name}</div>
                <div className="text-xs text-gray-600 mt-0.5">{selected.title}</div>
              </div>
              <button onClick={() => setSelected(null)} className="text-gray-600 hover:text-gray-900 text-lg leading-none">×</button>
            </div>

            <button
              onClick={() => setEmailLead(selected)}
              className="w-full flex items-center justify-center gap-2 py-2 bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold rounded-lg transition-colors"
            >
              ✉ Generate Outreach Email
            </button>

            <div className="space-y-2 text-sm">
              <Row label="Organization" value={selected.organization} />
              <Row label="Type" value={selected.org_type} />
              <Row label="Country" value={selected.country} />
              <Row label="Email" value={selected.email} />
              <Row label="Phone" value={selected.phone} />
              <Row label="Budget" value={selected.budget_signal} highlight />
              <Row label="Fit Score" value={`${selected.fit_score}/100`} />
              <Row label="Intent Score" value={`${selected.intent_score}/100`} />
              <Row label="Total Score" value={`${selected.total_score}/100`} highlight />
            </div>

            {/* Clickable links */}
            <div className="space-y-2">
              {selected.source_url && (
                <a href={selected.source_url} target="_blank" rel="noreferrer"
                  className="flex items-center gap-2 bg-blue-50 border border-blue-200 hover:border-blue-600 rounded-lg px-3 py-2 transition-colors group">
                  <span className="text-blue-400 text-base">🔗</span>
                  <div className="flex-1 min-w-0">
                    <div className="text-xs text-blue-300 font-medium group-hover:text-blue-200">View Source / Tender</div>
                    <div className="text-xs text-gray-500 truncate">{selected.source}</div>
                  </div>
                  <span className="text-gray-600 group-hover:text-blue-400 text-xs">↗</span>
                </a>
              )}
              {selected.linkedin_url && (
                <a href={selected.linkedin_url.startsWith('http') ? selected.linkedin_url : `https://${selected.linkedin_url}`}
                  target="_blank" rel="noreferrer"
                  className="flex items-center gap-2 bg-sky-50 border border-sky-200 hover:border-sky-600 rounded-lg px-3 py-2 transition-colors group">
                  <span className="text-sky-400 text-base">in</span>
                  <div className="flex-1 min-w-0">
                    <div className="text-xs text-sky-300 font-medium group-hover:text-sky-200">LinkedIn Profile</div>
                    <div className="text-xs text-gray-500 truncate">{selected.name}</div>
                  </div>
                  <span className="text-gray-600 group-hover:text-sky-400 text-xs">↗</span>
                </a>
              )}
              {selected.email && (
                <a href={`mailto:${selected.email}`}
                  className="flex items-center gap-2 bg-gray-100 border border-gray-300 hover:border-gray-400 rounded-lg px-3 py-2 transition-colors group">
                  <span className="text-gray-600 text-base">✉</span>
                  <div className="flex-1 min-w-0">
                    <div className="text-xs text-gray-700 font-medium group-hover:text-gray-900">Send Email</div>
                    <div className="text-xs text-gray-500 truncate">{selected.email}</div>
                  </div>
                  <span className="text-gray-600 group-hover:text-gray-600 text-xs">↗</span>
                </a>
              )}
            </div>

            <div className="bg-gray-100 rounded-lg p-3">
              <div className="text-xs text-gray-500 mb-1 font-medium">HOOK</div>
              <p className="text-xs text-gray-700 leading-relaxed">{selected.hook}</p>
            </div>

            {selected.trigger_event && (
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                <div className="text-xs text-blue-400 mb-1 font-medium">TRIGGER EVENT</div>
                <p className="text-xs text-gray-700 leading-relaxed">{selected.trigger_event}</p>
              </div>
            )}

            {/* Notes */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <div className="text-xs text-gray-500 font-medium uppercase tracking-wide">Notes</div>
                {notesSaved && <span className="text-xs text-green-400">Saved!</span>}
              </div>
              <textarea
                value={notesDraft}
                onChange={e => { setNotesDraft(e.target.value); setNotesSaved(false) }}
                placeholder="Add your notes about this lead..."
                rows={4}
                className="w-full rounded-lg px-3 py-2 text-xs text-gray-200 placeholder-gray-600 resize-none focus:outline-none focus:border-brand-500 border border-gray-300"
              />
              <button
                onClick={saveNotes}
                disabled={notesSaving}
                className="mt-2 w-full py-1.5 bg-gray-200 hover:bg-gray-600 disabled:opacity-50 text-gray-900 text-xs font-medium rounded-lg transition-colors"
              >
                {notesSaving ? 'Saving...' : 'Save Notes'}
              </button>
            </div>

            {/* Status */}
            <div>
              <div className="text-xs text-gray-500 mb-2 font-medium uppercase tracking-wide">Update Status</div>
              <div className="flex flex-wrap gap-2">
                {STATUSES.map(s => (
                  <button key={s} onClick={() => changeStatus(selected, s)}
                    className={`px-2.5 py-1 rounded-lg text-xs font-medium border transition-colors ${
                      selected.status === s
                        ? 'bg-brand-600 border-brand-500 text-white'
                        : 'bg-gray-100 border-gray-300 text-gray-600 hover:border-gray-400'
                    }`}>{s}</button>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
    </>
  )
}

function Row({ label, value, highlight }) {
  return (
    <div className="flex justify-between gap-2">
      <span className="text-gray-500 text-xs shrink-0">{label}</span>
      <span className={`text-xs text-right ${highlight ? 'text-gray-900 font-semibold' : 'text-gray-700'}`}>
        {value ?? '—'}
      </span>
    </div>
  )
}

function ScoreBar({ score }) {
  const color = score >= 75 ? 'bg-red-500' : score >= 50 ? 'bg-yellow-500' : 'bg-sky-500'
  return (
    <div className="flex items-center gap-2">
      <div className="w-16 h-1.5 bg-gray-200 rounded-full overflow-hidden">
        <div className={`h-full ${color} rounded-full`} style={{ width: `${score}%` }} />
      </div>
      <span className="text-xs text-gray-700 w-6">{score}</span>
    </div>
  )
}
