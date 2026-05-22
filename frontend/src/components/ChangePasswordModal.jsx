import { useState } from 'react'

export default function ChangePasswordModal({ onClose }) {
  const [form, setForm] = useState({ current: '', next: '', confirm: '' })
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)
  const [loading, setLoading] = useState(false)

  const handle = e => setForm(f => ({ ...f, [e.target.name]: e.target.value }))

  const submit = async e => {
    e.preventDefault()
    setError('')
    if (form.next !== form.confirm) { setError('New passwords do not match'); return }
    if (form.next.length < 8) { setError('New password must be at least 8 characters'); return }
    setLoading(true)
    try {
      const token = localStorage.getItem('tvvs_token')
      const res = await fetch('/api/auth/change-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ current_password: form.current, new_password: form.next }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Failed')
      setSuccess(true)
      setTimeout(onClose, 1500)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60" onClick={onClose}>
      <div className="bg-white border border-gray-300 rounded-xl p-6 w-full max-w-sm shadow-2xl"
           onClick={e => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-5">
          <h2 className="text-gray-900 font-semibold text-base">Change Password</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-900 text-lg leading-none">✕</button>
        </div>

        {success ? (
          <div className="text-green-400 text-sm text-center py-4">Password changed successfully!</div>
        ) : (
          <form onSubmit={submit} className="space-y-4">
            {[
              { name: 'current', label: 'Current Password' },
              { name: 'next',    label: 'New Password' },
              { name: 'confirm', label: 'Confirm New Password' },
            ].map(({ name, label }) => (
              <div key={name}>
                <label className="block text-xs text-gray-600 mb-1">{label}</label>
                <input
                  type="password"
                  name={name}
                  value={form[name]}
                  onChange={handle}
                  required
                  className="w-full bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-brand-500"
                />
              </div>
            ))}

            {error && <p className="text-red-400 text-xs">{error}</p>}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-medium py-2 rounded-lg transition-colors"
            >
              {loading ? 'Changing…' : 'Change Password'}
            </button>
          </form>
        )}
      </div>
    </div>
  )
}
