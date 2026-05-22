import { useState, useEffect } from 'react'
import { generateEmail } from '../utils/emailGenerator'
import { api } from '../api'

export default function EmailModal({ lead, onClose, onNotesSaved }) {
  const { subject, body } = generateEmail(lead)
  const [editableBody, setEditableBody] = useState(body)
  const [copied, setCopied] = useState(false)
  const [noteSaved, setNoteSaved] = useState(false)
  const [sending, setSending] = useState(false)
  const [sendResult, setSendResult] = useState(null) // { success, message, mode }
  const [emailConfig, setEmailConfig] = useState(null)

  // Auto-save generated email to lead notes on open
  useEffect(() => {
    const emailEntry = `--- Outreach Email (${new Date().toLocaleDateString()}) ---\nSubject: ${subject}\n\n${body}`
    const merged = lead.notes ? `${lead.notes}\n\n${emailEntry}` : emailEntry
    api.updateLeadNotes(lead.id, merged).then(() => {
      setNoteSaved(true)
      onNotesSaved?.(merged)
    })
    api.emailConfig().then(setEmailConfig).catch(() => {})
  }, [])

  const copyAll = () => {
    navigator.clipboard.writeText(`Subject: ${subject}\n\n${editableBody}`)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const openMailto = () => {
    const mailto = `mailto:${lead.email ?? ''}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(editableBody)}`
    window.open(mailto)
  }

  const sendEmail = async () => {
    setSending(true)
    setSendResult(null)
    try {
      const result = await api.sendEmail({
        to_email: lead.email,
        to_name: lead.name,
        subject,
        body: editableBody,
        lead_id: lead.id,
      })
      setSendResult(result)
    } catch (err) {
      setSendResult({ success: false, message: err.message, mode: 'error' })
    } finally {
      setSending(false)
    }
  }

  const smtpConfigured = emailConfig?.configured
  const canSend = lead.email && !sending

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-6">
      <div className="bg-white border border-gray-300 rounded-2xl w-full max-w-3xl max-h-[90vh] flex flex-col shadow-2xl">

        {/* Header */}
        <div className="flex items-start justify-between px-6 py-4 border-b border-gray-200">
          <div>
            <div className="flex items-center gap-3 mb-1">
              <div className="text-xs text-brand-400 font-semibold uppercase tracking-widest">Auto-Generated Outreach</div>
              {noteSaved && <span className="text-xs text-green-400">✓ Saved to notes</span>}
            </div>
            <div className="font-bold text-gray-900 text-lg leading-tight">{lead.name}</div>
            <div className="text-xs text-gray-600 mt-0.5">{lead.title} · {lead.organization}</div>
          </div>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-900 text-2xl leading-none mt-1">×</button>
        </div>

        {/* Lead intelligence strip */}
        <div className="px-6 py-3 bg-gray-200/50 border-b border-gray-200 grid grid-cols-3 gap-4">
          <div>
            <div className="text-xs text-gray-500 mb-0.5">What they need</div>
            <div className="text-xs text-gray-200 leading-relaxed line-clamp-2">{lead.hook}</div>
          </div>
          <div>
            <div className="text-xs text-gray-500 mb-0.5">Trigger event</div>
            <div className="text-xs text-gray-200 leading-relaxed line-clamp-2">{lead.trigger_event ?? '—'}</div>
          </div>
          <div>
            <div className="text-xs text-gray-500 mb-0.5">Budget · Score</div>
            <div className="text-xs text-gray-900 font-semibold">{lead.budget_signal ?? '—'}</div>
            <div className="text-xs text-gray-600">{lead.total_score}/100 · <span className="capitalize">{lead.priority}</span></div>
          </div>
        </div>

        {/* Subject line */}
        <div className="px-6 pt-4 pb-2">
          <div className="text-xs text-gray-500 uppercase tracking-wide mb-1 font-medium">Subject</div>
          <div className="bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 font-medium">
            {subject}
          </div>
        </div>

        {/* Body — now editable */}
        <div className="px-6 pb-2 flex-1 min-h-0">
          <div className="flex items-center justify-between mb-1">
            <div className="text-xs text-gray-500 uppercase tracking-wide font-medium">Email Body</div>
            <div className="text-xs text-gray-600">Editable — personalised for {lead.org_type}</div>
          </div>
          <textarea
            value={editableBody}
            onChange={e => setEditableBody(e.target.value)}
            className="w-full h-56 bg-gray-100 border border-gray-300 rounded-lg px-3 py-3 text-xs text-gray-200 leading-relaxed resize-none focus:outline-none focus:border-brand-500 font-mono"
          />
        </div>

        {/* Send result banner */}
        {sendResult && (
          <div className={`mx-6 mb-2 px-4 py-2.5 rounded-lg text-xs font-medium ${
            sendResult.success
              ? sendResult.mode === 'sent'
                ? 'bg-green-900/40 border border-green-700 text-green-300'
                : 'bg-yellow-900/30 border border-yellow-700 text-yellow-300'
              : 'bg-red-900/30 border border-red-800 text-red-400'
          }`}>
            {sendResult.success
              ? sendResult.mode === 'sent' ? `✓ ${sendResult.message}` : `⚠ ${sendResult.message}`
              : `✗ ${sendResult.message}`}
          </div>
        )}

        {/* Actions */}
        <div className="px-6 py-4 border-t border-gray-200 flex items-center gap-3 flex-wrap">
          <button onClick={copyAll}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium border transition-colors ${
              copied
                ? 'bg-green-800/50 border-green-600 text-green-300'
                : 'bg-gray-100 border-gray-300 text-gray-200 hover:border-gray-400'
            }`}>
            {copied ? '✓ Copied!' : '⎘ Copy Email'}
          </button>

          {lead.email && (
            <button onClick={openMailto}
              className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 border border-gray-300 text-gray-200 text-sm font-medium rounded-lg transition-colors">
              ✉ Open in Mail Client
            </button>
          )}

          {lead.linkedin_url && (
            <a href={lead.linkedin_url.startsWith('http') ? lead.linkedin_url : `https://${lead.linkedin_url}`}
              target="_blank" rel="noreferrer"
              className="flex items-center gap-2 px-4 py-2 bg-sky-900/40 hover:bg-sky-800/50 border border-sky-700 text-sky-300 text-sm font-medium rounded-lg transition-colors">
              in LinkedIn
            </a>
          )}

          <div className="flex-1" />

          {/* Send button */}
          {lead.email ? (
            <button
              onClick={sendEmail}
              disabled={!canSend || (sendResult?.success && sendResult?.mode === 'sent')}
              title={!smtpConfigured ? 'SMTP not configured — add credentials to .env to send live' : ''}
              className={`flex items-center gap-2 px-5 py-2 rounded-lg text-sm font-semibold transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                smtpConfigured
                  ? 'bg-brand-600 hover:bg-brand-700 text-white'
                  : 'bg-gray-200 hover:bg-gray-600 text-gray-200 border border-gray-300'
              }`}
            >
              {sending ? (
                <>
                  <span className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Sending…
                </>
              ) : sendResult?.success && sendResult?.mode === 'sent' ? (
                '✓ Sent'
              ) : (
                <>
                  {smtpConfigured ? '✉ Send Email' : '✉ Send (Dev Mode)'}
                </>
              )}
            </button>
          ) : (
            <div className="text-xs text-gray-600">No email address on this lead</div>
          )}
        </div>
      </div>
    </div>
  )
}
