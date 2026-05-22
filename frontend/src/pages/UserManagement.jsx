import { useEffect, useState } from 'react'
import { api } from '../api'

const ROLES = ['analyst', 'reviewer', 'admin']
const ROLE_COLORS = {
  admin:    'bg-red-100 text-red-700 border-red-700',
  reviewer: 'bg-yellow-100 text-yellow-700 border-yellow-200',
  analyst:  'bg-blue-100 text-blue-700 border-blue-200',
}

const EMPTY_FORM = { full_name: '', email: '', password: '', role: 'analyst' }

export default function UserManagement() {
  const [users, setUsers]     = useState([])
  const [loading, setLoading] = useState(true)
  const [showCreate, setShowCreate] = useState(false)
  const [form, setForm]       = useState(EMPTY_FORM)
  const [saving, setSaving]   = useState(false)
  const [error, setError]     = useState('')
  const [editId, setEditId]   = useState(null)
  const [editData, setEditData] = useState({})

  const load = () => {
    setLoading(true)
    api.users().then(setUsers).finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  const createUser = async (e) => {
    e.preventDefault()
    if (!form.full_name || !form.email || !form.password) return setError('All fields required.')
    setSaving(true); setError('')
    try {
      await api.createUser(form)
      setShowCreate(false); setForm(EMPTY_FORM); load()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const saveEdit = async (id) => {
    setSaving(true)
    try {
      await api.updateUser(id, editData)
      setEditId(null); load()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const toggle = async (id) => {
    await api.toggleUser(id)
    load()
  }

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">User Management</h1>
          <p className="text-gray-600 text-sm mt-1">Manage system users, roles, and access</p>
        </div>
        <button
          onClick={() => { setShowCreate(v => !v); setError('') }}
          className="px-4 py-2 rounded-lg text-sm font-semibold bg-brand-600 hover:bg-brand-700 text-white transition-colors"
        >
          + New User
        </button>
      </div>

      {/* Create user form */}
      {showCreate && (
        <div className="bg-white border border-gray-300 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-900 mb-4">Create New User</h2>
          <form onSubmit={createUser} className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-gray-600 block mb-1">Full Name</label>
              <input
                value={form.full_name}
                onChange={e => setForm(f => ({ ...f, full_name: e.target.value }))}
                className="w-full bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-brand-500"
                placeholder="Jane Smith"
              />
            </div>
            <div>
              <label className="text-xs text-gray-600 block mb-1">Email</label>
              <input
                type="email"
                value={form.email}
                onChange={e => setForm(f => ({ ...f, email: e.target.value }))}
                className="w-full bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-brand-500"
                placeholder="jane@example.com"
              />
            </div>
            <div>
              <label className="text-xs text-gray-600 block mb-1">Password</label>
              <input
                type="password"
                value={form.password}
                onChange={e => setForm(f => ({ ...f, password: e.target.value }))}
                className="w-full bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-brand-500"
                placeholder="••••••••"
              />
            </div>
            <div>
              <label className="text-xs text-gray-600 block mb-1">Role</label>
              <select
                value={form.role}
                onChange={e => setForm(f => ({ ...f, role: e.target.value }))}
                className="w-full bg-gray-100 border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-brand-500"
              >
                {ROLES.map(r => <option key={r} value={r}>{r.charAt(0).toUpperCase() + r.slice(1)}</option>)}
              </select>
            </div>
            {error && <div className="col-span-2 text-xs text-red-600">{error}</div>}
            <div className="col-span-2 flex gap-3 justify-end">
              <button type="button" onClick={() => setShowCreate(false)}
                className="px-4 py-2 text-sm text-gray-600 hover:text-gray-900 transition-colors">
                Cancel
              </button>
              <button type="submit" disabled={saving}
                className="px-4 py-2 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-semibold rounded-lg transition-colors">
                {saving ? 'Creating…' : 'Create User'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* User table */}
      <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase tracking-wide">
              <th className="text-left px-5 py-3">Name</th>
              <th className="text-left px-5 py-3">Email</th>
              <th className="text-left px-5 py-3">Role</th>
              <th className="text-left px-5 py-3">Status</th>
              <th className="text-left px-5 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} className="text-center py-12 text-gray-600">Loading users...</td></tr>
            ) : users.map(u => (
              <tr key={u.id} className="border-b border-gray-200/50 hover:bg-gray-100/30 transition-colors">
                <td className="px-5 py-3">
                  {editId === u.id ? (
                    <input
                      value={editData.full_name ?? u.full_name}
                      onChange={e => setEditData(d => ({ ...d, full_name: e.target.value }))}
                      className="bg-gray-200 border border-gray-300 rounded px-2 py-1 text-sm text-gray-900 w-full focus:outline-none focus:border-brand-500"
                    />
                  ) : (
                    <div className="flex items-center gap-2">
                      <div className="w-7 h-7 rounded-full bg-brand-700 flex items-center justify-center text-white text-xs font-bold shrink-0">
                        {u.full_name[0]}
                      </div>
                      <span className="font-medium text-gray-900">{u.full_name}</span>
                    </div>
                  )}
                </td>
                <td className="px-5 py-3 text-gray-600 text-xs font-mono">{u.email}</td>
                <td className="px-5 py-3">
                  {editId === u.id ? (
                    <select
                      value={editData.role ?? u.role}
                      onChange={e => setEditData(d => ({ ...d, role: e.target.value }))}
                      className="bg-gray-200 border border-gray-300 rounded px-2 py-1 text-sm text-gray-900 focus:outline-none focus:border-brand-500"
                    >
                      {ROLES.map(r => <option key={r} value={r}>{r}</option>)}
                    </select>
                  ) : (
                    <span className={`text-xs px-2 py-0.5 rounded-full border font-medium ${ROLE_COLORS[u.role] ?? 'bg-gray-200 text-gray-700 border-gray-300'}`}>
                      {u.role}
                    </span>
                  )}
                </td>
                <td className="px-5 py-3">
                  <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${u.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-200 text-gray-500'}`}>
                    {u.is_active ? 'Active' : 'Inactive'}
                  </span>
                </td>
                <td className="px-5 py-3">
                  <div className="flex items-center gap-2">
                    {editId === u.id ? (
                      <>
                        <button onClick={() => saveEdit(u.id)} disabled={saving}
                          className="text-xs px-2 py-1 bg-brand-600 hover:bg-brand-700 text-white rounded transition-colors disabled:opacity-50">
                          {saving ? '…' : 'Save'}
                        </button>
                        <button onClick={() => { setEditId(null); setEditData({}) }}
                          className="text-xs px-2 py-1 bg-gray-100 hover:bg-gray-200 text-gray-700 border border-gray-300 rounded transition-colors">
                          Cancel
                        </button>
                      </>
                    ) : (
                      <button
                        onClick={() => { setEditId(u.id); setEditData({ full_name: u.full_name, role: u.role }) }}
                        className="text-xs px-2 py-1 bg-gray-100 hover:bg-gray-200 text-gray-700 border border-gray-300 rounded transition-colors"
                      >
                        Edit
                      </button>
                    )}
                    <button
                      onClick={() => toggle(u.id)}
                      className={`text-xs px-2 py-1 rounded transition-colors ${
                        u.is_active
                          ? 'bg-red-50 hover:bg-red-100 text-red-700 border border-red-200'
                          : 'bg-green-50 hover:bg-green-100 text-green-700 border border-green-200'
                      }`}
                    >
                      {u.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="text-xs text-gray-600">{users.length} user{users.length !== 1 ? 's' : ''} total</div>
    </div>
  )
}
