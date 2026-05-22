import { useState, useEffect, useRef } from 'react'
import { useAuth } from '../context/AuthContext'

const GOOGLE_CLIENT_ID = '476964076039-qp8j3vhqfb70fb33jr5ueqac71cmkcr6.apps.googleusercontent.com'

const DEMO_USERS = [
  { email: 'admin@tvvs.io',    password: 'admin123',   role: 'Admin',    color: 'red' },
  { email: 'reviewer@tvvs.io', password: 'review123',  role: 'Reviewer', color: 'yellow' },
  { email: 'analyst@tvvs.io',  password: 'analyst123', role: 'Analyst',  color: 'blue' },
  { email: 'client@acme.io',   password: 'client123',  role: 'Client',   color: 'teal' },
]

export default function Login({ onLogin }) {
  const { login, googleLogin } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const googleBtnRef = useRef(null)
  const onLoginRef = useRef(onLogin)
  onLoginRef.current = onLogin

  useEffect(() => {
    const initGoogle = () => {
      if (!window.google || !googleBtnRef.current) return
      window.google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: async (response) => {
          setError('')
          setLoading(true)
          try {
            const user = await googleLogin(response.credential)
            onLoginRef.current(user)
          } catch (err) {
            setError(err.message)
          } finally {
            setLoading(false)
          }
        },
      })
      window.google.accounts.id.renderButton(googleBtnRef.current, {
        theme: 'outline',
        size: 'large',
        width: googleBtnRef.current.offsetWidth || 380,
        text: 'signin_with',
        shape: 'rectangular',
      })
    }

    if (window.google) {
      initGoogle()
    } else {
      window.onGoogleLibraryLoad = initGoogle
    }
    return () => { window.onGoogleLibraryLoad = null }
  }, [googleLogin])

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const user = await login(email, password)
      onLogin(user)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const quickLogin = async (demo) => {
    setEmail(demo.email)
    setPassword(demo.password)
    setError('')
    setLoading(true)
    try {
      const user = await login(demo.email, demo.password)
      onLogin(user)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center p-6">
      <div className="w-full max-w-md space-y-6">

        {/* Header */}
        <div className="text-center">
          <div className="text-brand-500 text-xs font-bold uppercase tracking-widest mb-2">TVVS</div>
          <h1 className="text-3xl font-bold text-gray-900">Traffic Vehicle</h1>
          <h1 className="text-3xl font-bold text-gray-900">Validation System</h1>
          <p className="text-gray-500 text-sm mt-2">Sign in to your account</p>
        </div>

        {/* Google Sign-In */}
        <div className="bg-white border border-gray-200 rounded-2xl p-6">
          <div className="text-xs text-gray-500 uppercase tracking-wide font-medium mb-3">Founder / Workspace</div>
          <div ref={googleBtnRef} className="w-full flex justify-center" />
        </div>

        {/* Divider */}
        <div className="flex items-center gap-3">
          <div className="flex-1 h-px bg-gray-200" />
          <span className="text-xs text-gray-400 shrink-0">or sign in with email</span>
          <div className="flex-1 h-px bg-gray-200" />
        </div>

        {/* Login form */}
        <div className="bg-white border border-gray-200 rounded-2xl p-6 space-y-4">
          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="text-xs text-gray-600 font-medium block mb-1.5">Email</label>
              <input
                type="email" value={email} onChange={e => setEmail(e.target.value)}
                placeholder="you@tvvs.io" required
                className="w-full rounded-lg px-3 py-2.5 text-sm border border-gray-300 focus:outline-none focus:border-brand-500"
              />
            </div>
            <div>
              <label className="text-xs text-gray-600 font-medium block mb-1.5">Password</label>
              <input
                type="password" value={password} onChange={e => setPassword(e.target.value)}
                placeholder="••••••••" required
                className="w-full rounded-lg px-3 py-2.5 text-sm border border-gray-300 focus:outline-none focus:border-brand-500"
              />
            </div>

            {error && (
              <div className="bg-red-900/30 border border-red-800 rounded-lg px-3 py-2 text-xs text-red-400">
                {error}
              </div>
            )}

            <button type="submit" disabled={loading}
              className="w-full py-2.5 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold rounded-lg transition-colors">
              {loading ? 'Signing in...' : 'Sign In'}
            </button>
          </form>
        </div>

        {/* Quick login demo accounts */}
        <div className="bg-white border border-gray-200 rounded-2xl p-5">
          <div className="text-xs text-gray-500 uppercase tracking-wide font-medium mb-3">Demo Accounts</div>
          <div className="space-y-2">
            {DEMO_USERS.map(u => (
              <button key={u.email} onClick={() => quickLogin(u)} disabled={loading}
                className="w-full flex items-center gap-3 px-3 py-2.5 bg-gray-100 hover:bg-gray-200 border border-gray-300 hover:border-gray-300 rounded-lg transition-colors text-left">
                <div className={`w-2 h-2 rounded-full shrink-0 ${
                  u.color === 'red' ? 'bg-red-500' : u.color === 'yellow' ? 'bg-yellow-500' : u.color === 'teal' ? 'bg-teal-500' : 'bg-blue-500'
                }`} />
                <div className="flex-1 min-w-0">
                  <div className="text-xs font-semibold text-gray-900">{u.role}</div>
                  <div className="text-xs text-gray-500">{u.email}</div>
                </div>
                <div className="text-xs text-gray-600 font-mono">{u.password}</div>
              </button>
            ))}
          </div>
        </div>

      </div>
    </div>
  )
}
