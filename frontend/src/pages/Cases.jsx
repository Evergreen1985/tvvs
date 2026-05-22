import { useEffect, useState, useRef } from 'react'
import { api } from '../api'
import Badge from '../components/Badge'
import FileUpload from '../components/FileUpload'
import RegistryLookupTool, { CaseRegistryPanel } from '../components/RegistryPanel'
import { useAuth } from '../context/AuthContext'

const STATUSES = ['', 'auto_approved', 'soft_flagged', 'human_queue', 'hard_blocked', 'reviewed_approved', 'reviewed_rejected']
const COUNTRIES = ['', 'USA', 'UK', 'DEU', 'IND', 'UAE', 'AUS']

function exportCSV(cases) {
  const cols = [
    'case_number', 'input_type', 'country_code', 'status',
    'detected_plate', 'detected_make', 'detected_model', 'detected_color', 'detected_vehicle_type',
    'confidence_score', 'score_lpr', 'score_doc_parse', 'score_cross_ref', 'score_visual',
    'processing_time_ms', 'decision_reason', 'flags', 'notes', 'created_at',
  ]
  const escape = v => `"${String(v ?? '').replace(/"/g, '""')}"`
  const rows = [
    cols.join(','),
    ...cases.map(c => cols.map(col => {
      if (col === 'flags') return escape((c.flags ?? []).join('; '))
      if (col === 'confidence_score' || col.startsWith('score_'))
        return escape(c[col] != null ? (c[col] * 100).toFixed(1) + '%' : '')
      return escape(c[col])
    }).join(',')),
  ]
  const blob = new Blob([rows.join('\n')], { type: 'text/csv' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `tvvs-cases-${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

export default function Cases() {
  const { user } = useAuth()
  const [cases, setCases] = useState([])
  const [filter, setFilter] = useState({ status: '', country_code: '' })
  const [selected, setSelected] = useState(null)
  const [audit, setAudit] = useState([])
  const [notesDraft, setNotesDraft] = useState('')
  const [notesSaving, setNotesSaving] = useState(false)
  const [notesSaved, setNotesSaved] = useState(false)
  const [loading, setLoading] = useState(true)
  const [showUpload, setShowUpload] = useState(false)
  const [showRegistry, setShowRegistry] = useState(false)
  const [showBulk, setShowBulk] = useState(false)
  const [detailTab, setDetailTab] = useState('details')
  const [pdfLoading, setPdfLoading] = useState(false)
  const [caseLabel, setCaseLabel] = useState(null)
  const [labelSaving, setLabelSaving] = useState(false)
  const [caseDocs, setCaseDocs] = useState([])

  useEffect(() => {
    setLoading(true)
    const params = {}
    if (filter.status) params.status = filter.status
    if (filter.country_code) params.country_code = filter.country_code
    api.cases(params).then(setCases).finally(() => setLoading(false))
  }, [filter])

  const openCase = async (c) => {
    if (selected?.id === c.id) { setSelected(null); return }
    setSelected(c)
    setNotesDraft(c.notes ?? '')
    setNotesSaved(false)
    setCaseLabel(null)
    setCaseDocs([])
    setDetailTab('details')
    const [logs, label, docs] = await Promise.all([
      api.auditTrail(c.id),
      api.getLabel(c.id),
      api.caseDocuments(c.id),
    ])
    setAudit(logs)
    setCaseLabel(label)
    setCaseDocs(docs || [])
  }

  const saveLabel = async (isCorrect, correctDecision = null) => {
    if (!selected) return
    setLabelSaving(true)
    const label = await api.labelCase(selected.id, { is_correct: isCorrect, correct_decision: correctDecision })
    setCaseLabel(label)
    setLabelSaving(false)
  }

  const refreshCases = () => {
    const params = {}
    if (filter.status) params.status = filter.status
    if (filter.country_code) params.country_code = filter.country_code
    api.cases(params).then(setCases)
  }

  const saveNotes = async () => {
    if (!selected) return
    setNotesSaving(true)
    await api.updateCaseNotes(selected.id, notesDraft)
    setCases(prev => prev.map(c => c.id === selected.id ? { ...c, notes: notesDraft } : c))
    setSelected(prev => ({ ...prev, notes: notesDraft }))
    setNotesSaving(false)
    setNotesSaved(true)
    setTimeout(() => setNotesSaved(false), 2000)
  }

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Validation Cases</h1>
          <p className="text-gray-600 text-sm mt-1">All vehicle validation submissions and their pipeline decisions</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => { setShowRegistry(v => !v); setShowUpload(false) }}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition-colors ${
              showRegistry ? 'bg-gray-900 text-white border border-gray-900' : 'bg-white hover:bg-gray-50 border border-gray-300 text-gray-700'
            }`}
          >
            ⬡ Registry Lookup
          </button>
          <button
            onClick={() => { setShowBulk(v => !v); setShowUpload(false); setShowRegistry(false) }}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition-colors ${
              showBulk ? 'bg-gray-900 text-white border border-gray-900' : 'bg-white hover:bg-gray-50 border border-gray-300 text-gray-700'
            }`}
          >
            ⊞ Bulk Upload
          </button>
          <button
            onClick={() => { setShowUpload(v => !v); setShowRegistry(false); setShowBulk(false) }}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold transition-colors ${
              showUpload ? 'bg-brand-700 text-white' : 'bg-brand-600 hover:bg-brand-700 text-white'
            }`}
          >
            ↑ Upload File
          </button>
        </div>
      </div>

      {/* Registry lookup tool */}
      {showRegistry && (
        <RegistryLookupTool onClose={() => setShowRegistry(false)} />
      )}

      {/* Bulk upload panel */}
      {showBulk && <BulkUploadPanel onDone={() => { setShowBulk(false); setTimeout(refreshCases, 2000) }} />}

      {/* Upload panel */}
      {showUpload && (
        <FileUpload
          onSubmitted={() => {
            setTimeout(refreshCases, 1500)
          }}
          onClose={() => setShowUpload(false)}
        />
      )}

      {/* Filters */}
      <div className="flex gap-3 flex-wrap items-center">
        <select value={filter.status} onChange={e => setFilter(f => ({ ...f, status: e.target.value }))}
          className="bg-gray-100 border border-gray-300 text-sm text-gray-900 rounded-lg px-3 py-2 focus:outline-none focus:border-brand-500">
          {STATUSES.map(s => <option key={s} value={s}>{s ? s.replace(/_/g, ' ') : 'All Statuses'}</option>)}
        </select>
        <select value={filter.country_code} onChange={e => setFilter(f => ({ ...f, country_code: e.target.value }))}
          className="bg-gray-100 border border-gray-300 text-sm text-gray-900 rounded-lg px-3 py-2 focus:outline-none focus:border-brand-500">
          {COUNTRIES.map(c => <option key={c} value={c}>{c || 'All Countries'}</option>)}
        </select>
        <div className="text-xs text-gray-500">{cases.length} cases</div>
        <div className="flex-1" />
        <button
          onClick={() => exportCSV(cases)}
          className="flex items-center gap-2 px-3 py-2 bg-green-50 hover:bg-green-100 border border-green-200 text-green-700 text-xs font-medium rounded-lg transition-colors"
        >
          ↓ Export CSV ({cases.length})
        </button>
      </div>

      <div className="flex gap-6">
        {/* Table */}
        <div className={`flex-1 bg-white border border-gray-200 rounded-xl overflow-hidden ${selected ? 'max-w-[58%]' : ''}`}>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase tracking-wide">
                <th className="text-left px-4 py-3">Case #</th>
                <th className="text-left px-4 py-3">Plate</th>
                <th className="text-left px-4 py-3">Country</th>
                <th className="text-left px-4 py-3">Type</th>
                <th className="text-left px-4 py-3">Confidence</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-left px-4 py-3">Flags</th>
                <th className="text-left px-4 py-3">Notes</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={7} className="text-center py-10 text-gray-600">Loading...</td></tr>
              ) : cases.length === 0 ? (
                <tr><td colSpan={7} className="text-center py-10 text-gray-600">No cases found</td></tr>
              ) : cases.map(c => (
                <tr key={c.id}
                  onClick={() => openCase(c)}
                  className={`border-b border-gray-200/50 hover:bg-gray-200/50 cursor-pointer transition-colors ${
                    selected?.id === c.id ? 'bg-gray-100' : ''
                  }`}>
                  <td className="px-4 py-3 font-mono text-xs text-gray-600">{c.case_number}</td>
                  <td className="px-4 py-3 font-mono text-sm text-gray-900 font-semibold">{c.detected_plate ?? '—'}</td>
                  <td className="px-4 py-3 text-gray-600 text-xs">{c.country_code}</td>
                  <td className="px-4 py-3 text-gray-600 text-xs">{c.input_type}</td>
                  <td className="px-4 py-3">
                    <ConfBar score={c.confidence_score} />
                  </td>
                  <td className="px-4 py-3"><Badge value={c.status} /></td>
                  <td className="px-4 py-3">
                    {(c.flags ?? []).length > 0
                      ? <span className="text-xs text-red-400">{c.flags.length} flag{c.flags.length > 1 ? 's' : ''}</span>
                      : <span className="text-xs text-gray-600">—</span>}
                  </td>
                  <td className="px-4 py-3 max-w-[180px]">
                    {c.notes
                      ? <span className="text-xs text-gray-600 truncate block" title={c.notes}>{c.notes}</span>
                      : <span className="text-xs text-gray-600">—</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Detail panel */}
        {selected && (
          <div className="w-80 shrink-0 bg-white border border-gray-200 rounded-xl overflow-y-auto max-h-[75vh] flex flex-col">
            {/* Panel header */}
            <div className="p-4 pb-0 shrink-0">
              <div className="flex items-start justify-between mb-3">
                <div>
                  <div className="font-mono text-xs text-gray-500">{selected.case_number}</div>
                  <div className="font-bold text-gray-900 text-xl mt-1">{selected.detected_plate ?? 'No plate'}</div>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={async () => { setPdfLoading(true); await api.downloadCasePdf(selected.id); setPdfLoading(false) }}
                    disabled={pdfLoading}
                    title="Download PDF report"
                    className="text-xs px-2 py-1 rounded bg-gray-200 hover:bg-gray-600 text-gray-700 disabled:opacity-50 transition-colors"
                  >
                    {pdfLoading ? '…' : '↓ PDF'}
                  </button>
                  <button onClick={() => setSelected(null)} className="text-gray-600 hover:text-gray-900 text-lg">×</button>
                </div>
              </div>
              <div className="flex items-center gap-2 flex-wrap mt-1">
                <Badge value={selected.status} />
                {selected.manual_review_required && (
                  <span className="text-xs px-2 py-0.5 rounded-full bg-orange-50 border border-orange-200 text-orange-700 font-medium">
                    Review Required
                  </span>
                )}
                {selected.is_duplicate && (
                  <span className="text-xs px-2 py-0.5 rounded-full bg-red-50 border border-red-200 text-red-700 font-medium">
                    ⚠ Duplicate
                  </span>
                )}
              </div>
              {/* Tabs */}
              <div className="flex gap-0 mt-3 border-b border-gray-200">
                {[['details','Details'],['evidence','Evidence'],['reasoning','AI Reason'],['registry','Registry'],['notes','Notes'],['audit','Audit'],['feedback','Feedback']].map(([t,l]) => (
                  <button key={t} onClick={() => setDetailTab(t)}
                    className={`px-3 py-1.5 text-xs font-medium transition-colors border-b-2 -mb-px ${
                      detailTab === t ? 'border-brand-500 text-brand-400' : 'border-transparent text-gray-500 hover:text-gray-700'
                    }`}>
                    {l}
                  </button>
                ))}
              </div>
            </div>

            {/* Tab content */}
            <div className="p-4 pt-3 space-y-3 flex-1 overflow-y-auto">

              {detailTab === 'details' && <>
                <div className="space-y-2">
                  <SRow label="Country" value={selected.country_code} />
                  <SRow label="Input Type" value={selected.input_type} />
                  <SRow label="Make" value={selected.detected_make} />
                  <SRow label="Color" value={selected.detected_color} />
                  <SRow label="Vehicle Type" value={selected.detected_vehicle_type} />
                  <SRow label="Processing" value={selected.processing_time_ms ? `${selected.processing_time_ms}ms` : null} />
                </div>
                <div>
                  <div className="text-xs text-gray-500 uppercase tracking-wide mb-2 font-medium">Confidence Scores</div>
                  <div className="space-y-2">
                    {[['LPR',selected.score_lpr],['Doc Parse',selected.score_doc_parse],['Cross-Ref',selected.score_cross_ref],['Visual',selected.score_visual],['Final',selected.confidence_score]].map(([label,val]) => val != null && (
                      <div key={label} className="flex items-center gap-2">
                        <div className="text-xs text-gray-500 w-16">{label}</div>
                        <div className="flex-1 h-1.5 bg-gray-200 rounded-full overflow-hidden">
                          <div className="h-full bg-brand-500 rounded-full" style={{ width:`${val*100}%` }} />
                        </div>
                        <div className="text-xs text-gray-700 w-10 text-right">{(val*100).toFixed(0)}%</div>
                      </div>
                    ))}
                  </div>
                </div>
                {selected.flags?.length > 0 && (
                  <div>
                    <div className="text-xs text-gray-500 uppercase tracking-wide mb-2 font-medium">Flags</div>
                    <div className="space-y-1">
                      {selected.flags.map((f,i) => (
                        <div key={i} className="bg-red-900/20 border border-red-800/30 rounded px-2 py-1 text-xs text-red-300">{f}</div>
                      ))}
                    </div>
                  </div>
                )}
                {selected.decision_reason && (
                  <div className="bg-gray-100 rounded-lg p-3">
                    <div className="text-xs text-gray-500 mb-1 font-medium">DECISION REASON</div>
                    <p className="text-xs text-gray-700 leading-relaxed">{selected.decision_reason}</p>
                  </div>
                )}
              </>}

              {detailTab === 'evidence' && (
                <EvidencePanel
                  caseData={selected}
                  docs={caseDocs}
                  currentUser={user}
                  onDocsChange={docs => setCaseDocs(docs)}
                />
              )}

              {detailTab === 'reasoning' && (
                <div className="space-y-3">
                  {selected.reasoning_summary ? (
                    <div className="bg-gray-100 rounded-lg p-3">
                      <div className="text-xs text-brand-400 font-semibold mb-2 uppercase tracking-wide">AI Reasoning Summary</div>
                      <p className="text-xs text-gray-200 leading-relaxed">{selected.reasoning_summary}</p>
                    </div>
                  ) : (
                    <p className="text-xs text-gray-600 text-center py-6">Reasoning summary not yet generated.</p>
                  )}
                  {selected.is_duplicate && (
                    <div className="bg-red-900/20 border border-red-800/40 rounded-lg p-3">
                      <div className="text-xs text-red-400 font-semibold mb-1">Duplicate Detected</div>
                      <p className="text-xs text-red-300">This plate was submitted within the last 24 hours. Original case ID: <span className="font-mono">{selected.duplicate_of?.slice(0,8) ?? '—'}</span></p>
                    </div>
                  )}
                  <div className="space-y-1.5">
                    <div className="text-xs text-gray-500 uppercase tracking-wide font-medium">Master Prompt Output Schema</div>
                    {[
                      ['vehicle_number', selected.vehicle_number],
                      ['vehicle_type', selected.vehicle_type],
                      ['country', selected.country_code],
                      ['validation_status', selected.validation_status],
                      ['confidence_score', selected.confidence_score != null ? `${(selected.confidence_score*100).toFixed(1)}%` : null],
                      ['manual_review_required', selected.manual_review_required ? 'Yes' : 'No'],
                    ].map(([k,v]) => (
                      <div key={k} className="flex justify-between text-xs bg-gray-200/50 rounded px-2 py-1">
                        <span className="text-gray-500 font-mono">{k}</span>
                        <span className="text-gray-200">{v ?? '—'}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {detailTab === 'registry' && (
                <CaseRegistryPanel caseData={selected} />
              )}

              {detailTab === 'notes' && (
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <div className="text-xs text-gray-500 font-medium uppercase tracking-wide">Notes</div>
                    {notesSaved && <span className="text-xs text-green-400">Saved!</span>}
                  </div>
                  <textarea
                    value={notesDraft}
                    onChange={e => { setNotesDraft(e.target.value); setNotesSaved(false) }}
                    placeholder="Add notes about this case..."
                    rows={6}
                    className="w-full rounded-lg px-3 py-2 text-xs text-gray-200 placeholder-gray-600 resize-none focus:outline-none focus:border-brand-500 border border-gray-300"
                  />
                  <button onClick={saveNotes} disabled={notesSaving}
                    className="mt-2 w-full py-1.5 bg-gray-200 hover:bg-gray-600 disabled:opacity-50 text-gray-900 text-xs font-medium rounded-lg transition-colors">
                    {notesSaving ? 'Saving...' : 'Save Notes'}
                  </button>
                </div>
              )}

              {detailTab === 'audit' && (
                <div className="space-y-2">
                  {audit.length === 0
                    ? <p className="text-xs text-gray-600 py-4 text-center">No audit entries.</p>
                    : audit.map(log => (
                      <div key={log.id} className="bg-gray-100 rounded p-2">
                        <div className="flex justify-between items-center">
                          <span className="text-xs text-blue-400 font-medium">{log.action}</span>
                          <span className="text-xs text-gray-600">{log.actor}</span>
                        </div>
                        <div className="text-xs text-gray-500 mt-0.5">{new Date(log.timestamp).toLocaleString()}</div>
                      </div>
                    ))
                  }
                </div>
              )}

              {detailTab === 'feedback' && (
                <div className="space-y-4">
                  <div className="text-xs text-gray-600 leading-relaxed">
                    Label this case to help improve the AI model. Your feedback is exported as training data.
                  </div>
                  {caseLabel && (
                    <div className={`text-xs px-3 py-2 rounded-lg border ${caseLabel.is_correct ? 'bg-green-50 border-green-200 text-green-700' : 'bg-red-50 border-red-200 text-red-700'}`}>
                      Currently labeled: <strong>{caseLabel.is_correct ? 'AI was correct' : 'AI was incorrect'}</strong>
                      {caseLabel.correct_decision && <> → should be <strong>{caseLabel.correct_decision}</strong></>}
                    </div>
                  )}
                  <div className="space-y-2">
                    <div className="text-xs text-gray-500 font-medium uppercase tracking-wide">Was the AI decision correct?</div>
                    <div className="flex gap-2">
                      <button onClick={() => saveLabel(true)} disabled={labelSaving}
                        className="flex-1 py-2 text-xs font-semibold bg-green-50 hover:bg-green-100 border border-green-200 text-green-700 rounded-lg transition-colors disabled:opacity-50">
                        ✓ Correct
                      </button>
                      <button onClick={() => saveLabel(false)} disabled={labelSaving}
                        className="flex-1 py-2 text-xs font-semibold bg-red-50 hover:bg-red-100 border border-red-200 text-red-700 rounded-lg transition-colors disabled:opacity-50">
                        ✗ Incorrect
                      </button>
                    </div>
                  </div>
                  {caseLabel && !caseLabel.is_correct && (
                    <div className="space-y-2">
                      <div className="text-xs text-gray-500 font-medium">What should the decision have been?</div>
                      <select
                        onChange={e => saveLabel(false, e.target.value)}
                        defaultValue={caseLabel.correct_decision || ''}
                        className="w-full bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-xs text-gray-900 focus:outline-none focus:border-brand-500"
                      >
                        <option value="">Select correct decision…</option>
                        {['auto_approved','soft_flagged','human_queue','hard_blocked','reviewed_approved','reviewed_rejected'].map(d => (
                          <option key={d} value={d}>{d.replace(/_/g,' ')}</option>
                        ))}
                      </select>
                    </div>
                  )}
                </div>
              )}

            </div>
          </div>
        )}
      </div>
    </div>
  )
}

const DOC_TYPE_LABELS = {
  evidence: { label: 'Evidence', cls: 'bg-blue-100 text-blue-700 border-blue-200' },
  screenshot: { label: 'Screenshot', cls: 'bg-purple-100 text-purple-700 border-purple-200' },
  permit: { label: 'Permit', cls: 'bg-green-100 text-green-700 border-green-700' },
  report: { label: 'Report', cls: 'bg-yellow-100 text-yellow-700 border-yellow-200' },
  other: { label: 'Other', cls: 'bg-gray-100 text-gray-600 border-gray-300' },
}

function AuthImage({ url, alt, className }) {
  const [src, setSrc] = useState(null)
  const [err, setErr] = useState(false)
  const objUrl = useRef(null)
  useEffect(() => {
    setSrc(null); setErr(false)
    const token = localStorage.getItem('tvvs_token')
    fetch(url, { headers: token ? { Authorization: `Bearer ${token}` } : {} })
      .then(r => r.ok ? r.blob() : Promise.reject())
      .then(blob => { objUrl.current = URL.createObjectURL(blob); setSrc(objUrl.current) })
      .catch(() => setErr(true))
    return () => { if (objUrl.current) URL.revokeObjectURL(objUrl.current) }
  }, [url])
  if (err) return <div className={`${className} flex items-center justify-center text-gray-600 text-xs`}>Image not available</div>
  if (!src) return <div className={`${className} flex items-center justify-center text-gray-600 text-xs animate-pulse bg-white`}>Loading…</div>
  return <img src={src} alt={alt} className={className} />
}

function EvidencePanel({ caseData, docs, currentUser, onDocsChange }) {
  const [uploading, setUploading] = useState(false)
  const [docType, setDocType] = useState('evidence')
  const [description, setDescription] = useState('')
  const [lightbox, setLightbox] = useState(null)
  const fileRef = useRef()

  const primaryUrl = api.primaryFileUrl(caseData.id)
  const hasPrimary = caseData.file_path || caseData.input_type !== 'structured'
  const primaryIsImage = ['image', 'video_frame'].includes(caseData.input_type)
  const primaryIsPdf = caseData.input_type === 'pdf'

  const handleUpload = async (e) => {
    const file = e.target.files[0]
    if (!file) return
    setUploading(true)
    try {
      await api.uploadDocument(caseData.id, file, docType, description)
      const updated = await api.caseDocuments(caseData.id)
      onDocsChange(updated)
      setDescription('')
      fileRef.current.value = ''
    } catch (err) {
      alert(err.message)
    } finally {
      setUploading(false)
    }
  }

  const handleDelete = async (docId) => {
    if (!confirm('Delete this document?')) return
    await api.deleteDocument(docId).catch(e => alert(e.message))
    const updated = await api.caseDocuments(caseData.id)
    onDocsChange(updated)
  }

  const openFile = (doc) => {
    if (doc.is_image) { setLightbox(doc); return }
    const token = localStorage.getItem('tvvs_token')
    fetch(api.documentFileUrl(doc.id), { headers: token ? { Authorization: `Bearer ${token}` } : {} })
      .then(r => r.blob())
      .then(blob => {
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url; a.download = doc.original_filename; a.click()
        URL.revokeObjectURL(url)
      })
  }

  return (
    <div className="space-y-4">
      {/* Lightbox */}
      {lightbox && (
        <div className="fixed inset-0 bg-black/80 z-50 flex items-center justify-center p-4"
          onClick={() => setLightbox(null)}>
          <div className="relative max-w-3xl w-full" onClick={e => e.stopPropagation()}>
            {lightbox._blob_url
              ? <img src={lightbox._blob_url} alt={lightbox.original_filename} className="w-full rounded-xl object-contain max-h-[80vh]" />
              : <AuthImage url={api.documentFileUrl(lightbox.id)} alt={lightbox.original_filename} className="w-full rounded-xl object-contain max-h-[80vh]" />
            }
            <div className="absolute top-2 right-2 flex gap-2">
              <span className="text-xs bg-black/60 text-white px-2 py-1 rounded">{lightbox.original_filename}</span>
              <button onClick={() => setLightbox(null)} className="text-gray-900 bg-black/60 rounded px-2 py-1 text-xs">✕ Close</button>
            </div>
          </div>
        </div>
      )}

      {/* Primary submission file */}
      <div>
        <div className="text-xs text-gray-500 uppercase tracking-wide font-medium mb-2">Primary Submission File</div>
        {hasPrimary ? (
          <div className="bg-gray-100 rounded-xl overflow-hidden">
            {primaryIsImage ? (
              <div className="relative cursor-pointer" onClick={() => {
                const token = localStorage.getItem('tvvs_token')
                fetch(primaryUrl, { headers: token ? { Authorization: `Bearer ${token}` } : {} })
                  .then(r => r.blob()).then(blob => {
                    setLightbox({ id: null, _blob_url: URL.createObjectURL(blob), original_filename: caseData.original_filename || 'submission' })
                  })
              }}>
                <AuthImage
                  url={primaryUrl}
                  alt="Submission"
                  className="w-full max-h-48 object-contain bg-white rounded-xl"
                />
                <div className="absolute inset-0 flex items-center justify-center opacity-0 hover:opacity-100 transition-opacity bg-black/40 rounded-xl">
                  <span className="text-gray-900 text-xs font-medium">Click to enlarge</span>
                </div>
              </div>
            ) : primaryIsPdf ? (
              <div className="flex items-center gap-3 p-3">
                <div className="w-10 h-10 bg-red-900/40 border border-red-700 rounded-lg flex items-center justify-center text-red-300 text-lg font-bold">PDF</div>
                <div className="flex-1 min-w-0">
                  <div className="text-xs text-gray-900 truncate">{caseData.original_filename || 'submission.pdf'}</div>
                  <div className="text-xs text-gray-500">{caseData.input_type}</div>
                </div>
                <a href={primaryUrl} target="_blank" rel="noreferrer"
                  className="text-xs px-2 py-1 bg-gray-200 hover:bg-gray-600 text-gray-700 rounded transition-colors">View</a>
              </div>
            ) : (
              <div className="flex items-center gap-3 p-3">
                <div className="w-10 h-10 bg-gray-200 rounded-lg flex items-center justify-center text-gray-600 text-xs">FILE</div>
                <div className="text-xs text-gray-600">{caseData.original_filename || 'No preview available'}</div>
              </div>
            )}
          </div>
        ) : (
          <p className="text-xs text-gray-600 py-3">No primary file — structured data input.</p>
        )}
      </div>

      {/* Additional evidence documents */}
      <div>
        <div className="text-xs text-gray-500 uppercase tracking-wide font-medium mb-2">
          Attached Evidence ({docs.length})
        </div>
        {docs.length === 0 ? (
          <p className="text-xs text-gray-600 py-2">No documents attached yet.</p>
        ) : (
          <div className="space-y-2">
            {docs.map(doc => {
              const badge = DOC_TYPE_LABELS[doc.doc_type] || DOC_TYPE_LABELS.other
              return (
                <div key={doc.id} className="bg-gray-100 rounded-lg overflow-hidden">
                  {doc.is_image && (
                    <div className="cursor-pointer" onClick={() => openFile(doc)}>
                      <AuthImage
                        url={api.documentFileUrl(doc.id)}
                        alt={doc.original_filename}
                        className="w-full max-h-32 object-contain bg-white"
                      />
                    </div>
                  )}
                  <div className="flex items-center gap-2 px-3 py-2">
                    {!doc.is_image && (
                      <div className={`text-xs px-1.5 py-0.5 rounded font-bold uppercase ${doc.is_pdf ? 'bg-red-900/40 text-red-400' : 'bg-gray-200 text-gray-600'}`}>
                        {doc.is_pdf ? 'PDF' : (doc.mime_type?.split('/')[1]?.toUpperCase() || 'FILE')}
                      </div>
                    )}
                    <div className="flex-1 min-w-0">
                      <div className="text-xs text-gray-900 truncate">{doc.original_filename}</div>
                      <div className="text-xs text-gray-500">{doc.uploaded_by} · {new Date(doc.created_at).toLocaleDateString()}</div>
                    </div>
                    <span className={`text-xs px-1.5 py-0.5 rounded border ${badge.cls} shrink-0`}>{badge.label}</span>
                    <button onClick={() => openFile(doc)}
                      className="text-xs text-gray-500 hover:text-gray-900 transition-colors shrink-0">↓</button>
                    {(currentUser?.role === 'admin' || doc.uploaded_by === currentUser?.email) && (
                      <button onClick={() => handleDelete(doc.id)}
                        className="text-xs text-gray-600 hover:text-red-400 transition-colors shrink-0">✕</button>
                    )}
                  </div>
                  {doc.description && (
                    <div className="px-3 pb-2 text-xs text-gray-500 italic">{doc.description}</div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Upload form */}
      <div className="border-t border-gray-200 pt-3 space-y-2">
        <div className="text-xs text-gray-500 uppercase tracking-wide font-medium">Attach Document</div>
        <div className="flex gap-2">
          <select value={docType} onChange={e => setDocType(e.target.value)}
            className="bg-gray-100 border border-gray-300 text-xs text-gray-900 rounded-lg px-2 py-1.5 focus:outline-none focus:border-brand-500">
            {Object.entries(DOC_TYPE_LABELS).map(([v, { label }]) => (
              <option key={v} value={v}>{label}</option>
            ))}
          </select>
          <input
            type="text"
            placeholder="Description (optional)"
            value={description}
            onChange={e => setDescription(e.target.value)}
            className="flex-1 px-2 py-1.5 bg-gray-100 border border-gray-300 text-xs text-gray-900 rounded-lg focus:outline-none focus:border-brand-500 placeholder-gray-600"
          />
        </div>
        <label className={`flex items-center gap-2 w-full py-2 px-3 rounded-lg border border-dashed border-gray-300 hover:border-brand-500 text-xs text-gray-600 hover:text-gray-200 cursor-pointer transition-colors ${uploading ? 'opacity-50 pointer-events-none' : ''}`}>
          <span>{uploading ? 'Uploading…' : '↑ Click to attach file (image, PDF, screenshot)'}</span>
          <input ref={fileRef} type="file" className="hidden"
            accept="image/*,.pdf,.png,.jpg,.jpeg,.webp,.gif"
            onChange={handleUpload} disabled={uploading} />
        </label>
      </div>
    </div>
  )
}

function BulkUploadPanel({ onDone }) {
  const [file, setFile] = useState(null)
  const [country, setCountry] = useState('AUS')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  const submit = async () => {
    if (!file) return
    setLoading(true); setError(''); setResult(null)
    try {
      const res = await api.bulkUpload(file, country)
      setResult(res)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-white border border-gray-300 rounded-xl p-5">
      <h2 className="text-sm font-semibold text-gray-900 mb-4">⊞ Bulk Upload — CSV / Excel</h2>
      <p className="text-xs text-gray-600 mb-4">
        Upload a CSV or Excel file. Each row becomes one validation case. Required columns: <span className="font-mono text-gray-700">plate_number</span>, <span className="font-mono text-gray-700">country_code</span> (optional if set below). Max 1,000 rows.
      </p>
      <div className="flex gap-3 items-end flex-wrap">
        <div>
          <label className="text-xs text-gray-600 block mb-1">File</label>
          <input type="file" accept=".csv,.xlsx,.xls"
            onChange={e => setFile(e.target.files[0])}
            className="text-xs text-gray-700 file:mr-2 file:px-3 file:py-1.5 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-gray-200 file:text-gray-200 hover:file:bg-gray-600" />
        </div>
        <div>
          <label className="text-xs text-gray-600 block mb-1">Default Country</label>
          <select value={country} onChange={e => setCountry(e.target.value)}
            className="bg-gray-100 border border-gray-300 text-sm text-gray-900 rounded-lg px-3 py-2 focus:outline-none focus:border-brand-500">
            {['AUS','USA','UK','DEU','IND','UAE'].map(c => <option key={c}>{c}</option>)}
          </select>
        </div>
        <button onClick={submit} disabled={!file || loading}
          className="px-4 py-2 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-semibold rounded-lg transition-colors">
          {loading ? 'Uploading…' : 'Upload & Process'}
        </button>
        <button onClick={onDone} className="px-4 py-2 text-sm text-gray-600 hover:text-gray-900 transition-colors">Cancel</button>
      </div>
      {error && <p className="text-xs text-red-400 mt-3">{error}</p>}
      {result && (
        <div className="mt-4 bg-gray-100 rounded-lg p-3 text-xs">
          <div className="font-semibold text-green-400 mb-2">✓ {result.message}</div>
          <div className="grid grid-cols-3 gap-2">
            {[['Total Rows', result.total_rows], ['Queued', result.queued], ['Skipped', result.skipped]].map(([l,v]) => (
              <div key={l} className="text-center">
                <div className="text-lg font-bold text-gray-900">{v}</div>
                <div className="text-gray-500">{l}</div>
              </div>
            ))}
          </div>
          <p className="text-gray-500 mt-2">Cases are processing in the background — results will appear in the table.</p>
        </div>
      )}
    </div>
  )
}

function SRow({ label, value }) {
  return (
    <div className="flex justify-between">
      <span className="text-xs text-gray-500">{label}</span>
      <span className="text-xs text-gray-700">{value ?? '—'}</span>
    </div>
  )
}

function ConfBar({ score }) {
  if (score == null) return <span className="text-gray-600 text-xs">—</span>
  const pct = score * 100
  const color = pct >= 90 ? 'bg-green-500' : pct >= 70 ? 'bg-yellow-500' : pct >= 50 ? 'bg-orange-500' : 'bg-red-500'
  return (
    <div className="flex items-center gap-2">
      <div className="w-16 h-1.5 bg-gray-200 rounded-full overflow-hidden">
        <div className={`h-full ${color} rounded-full`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-gray-700">{pct.toFixed(0)}%</span>
    </div>
  )
}
