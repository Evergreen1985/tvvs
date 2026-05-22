import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import NotificationBell from './NotificationBell'
import ChangePasswordModal from './ChangePasswordModal'

const NAV = [
  { id: 'client',      label: 'My Cases',           icon: '◉', roles: ['client'] },
  { id: 'dashboard',   label: 'Dashboard',           icon: '▦', roles: ['founder','admin','reviewer','analyst'] },
  { id: 'leads',       label: 'Leads CRM',           icon: '◈', roles: ['founder','admin','analyst'] },
  { id: 'cases',       label: 'Validation Cases',    icon: '◉', roles: ['founder','admin','reviewer','analyst'] },
  { id: 'review',      label: 'Review Queue',        icon: '◎', roles: ['founder','admin','reviewer'] },
  { id: 'studies',     label: 'Traffic Studies',     icon: '⟳', roles: ['founder','admin','analyst'] },
  { id: 'analytics',   label: 'Analytics',           icon: '◈', roles: ['founder','admin','analyst'] },
  { id: 'metrics',     label: 'ML Performance',      icon: '◎', roles: ['founder','admin','analyst'] },
  { id: 'journey',     label: 'Journey Analysis',    icon: '↔', roles: ['founder','admin','reviewer','analyst'] },
  { id: 'demos',       label: 'Demo Requests',       icon: '◈', roles: ['founder','admin'] },
  { id: 'users',       label: 'User Management',     icon: '◎', roles: ['founder','admin'] },
  { id: 'modelconfig', label: 'AI Model Config',     icon: '⚙', roles: ['founder','admin'] },
  { id: 'feedback',    label: 'Feedback & Retrain',  icon: '⟳', roles: ['founder','admin','reviewer'] },
]

const ROLE_COLOR = { founder: 'bg-purple-500', admin: 'bg-red-500', reviewer: 'bg-yellow-500', analyst: 'bg-blue-500', client: 'bg-teal-500' }

export default function Sidebar({ active, onNav }) {
  const { user, logout } = useAuth()
  const [showChangePwd, setShowChangePwd] = useState(false)
  const visibleNav = NAV.filter(n => !user || n.roles.includes(user.role))

  return (
    <aside className="w-56 shrink-0 bg-white border-r border-gray-200 flex flex-col">
      <div className="px-5 py-5 border-b border-gray-200">
        <div className="text-xs font-semibold text-brand-500 tracking-widest uppercase mb-1">TVVS</div>
        <div className="text-sm font-bold text-gray-900 leading-tight">Traffic Vehicle<br />Validation System</div>
      </div>

      <nav className="flex-1 py-4 space-y-1 px-2">
        {visibleNav.map(item => (
          <button
            key={item.id}
            onClick={() => onNav(item.id)}
            className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
              active === item.id
                ? 'bg-brand-600 text-white'
                : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
            }`}
          >
            <span className="text-base">{item.icon}</span>
            {item.label}
          </button>
        ))}
      </nav>

      <div className="px-4 py-4 border-t border-gray-200 space-y-3">
        {user && (
          <>
            <div className="flex items-center gap-2">
              <div className={`w-6 h-6 rounded-full ${ROLE_COLOR[user.role] ?? 'bg-gray-600'} flex items-center justify-center text-gray-900 text-xs font-bold shrink-0`}>
                {user.full_name[0]}
              </div>
              <div className="flex-1 min-w-0">
                <div className="text-xs font-semibold text-gray-900 truncate">{user.full_name}</div>
                <div className="text-xs text-gray-500 capitalize">{user.role}</div>
              </div>
              <NotificationBell />
              <button onClick={() => setShowChangePwd(true)} title="Change password"
                className="text-gray-600 hover:text-yellow-400 text-sm transition-colors">🔑</button>
            </div>
            <button onClick={logout}
              className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-semibold text-gray-600 hover:text-red-600 hover:bg-red-50 border border-gray-200 hover:border-red-200 transition-colors">
              <span>⏻</span> Sign Out
            </button>
          </>
        )}
        {showChangePwd && <ChangePasswordModal onClose={() => setShowChangePwd(false)} />}
        <div className="flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
          <span className="text-xs text-green-400">API Operational</span>
        </div>
      </div>
    </aside>
  )
}
