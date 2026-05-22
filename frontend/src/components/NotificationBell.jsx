import { useState } from 'react'
import { useNotifications } from '../context/NotificationContext'

const TYPE_DOT = {
  success: 'bg-green-500',
  error:   'bg-red-500',
  warning: 'bg-yellow-500',
  info:    'bg-blue-500',
}

const TYPE_LABEL = {
  success: 'text-green-300',
  error:   'text-red-300',
  warning: 'text-yellow-300',
  info:    'text-blue-300',
}

function fmt(ts) {
  const d = new Date(ts)
  const now = new Date()
  const diff = Math.floor((now - d) / 1000)
  if (diff < 60) return 'just now'
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  return d.toLocaleDateString()
}

export default function NotificationBell() {
  const { notifications, unread, markAllRead, clearAll } = useNotifications()
  const [open, setOpen] = useState(false)

  const toggle = () => {
    setOpen(v => !v)
    if (!open) markAllRead()
  }

  return (
    <div className="relative">
      <button
        onClick={toggle}
        title="Notifications"
        className="relative w-8 h-8 flex items-center justify-center rounded-lg text-gray-600 hover:text-gray-900 hover:bg-gray-100 transition-colors"
      >
        <span className="text-base">🔔</span>
        {unread > 0 && (
          <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-red-500 text-gray-900 text-[9px] font-bold flex items-center justify-center">
            {unread > 9 ? '9+' : unread}
          </span>
        )}
      </button>

      {open && (
        <>
          {/* backdrop */}
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />

          <div className="absolute left-10 bottom-0 z-50 w-80 bg-white border border-gray-300 rounded-xl shadow-2xl overflow-hidden">
            <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200">
              <div className="text-sm font-semibold text-gray-900">Notifications</div>
              {notifications.length > 0 && (
                <button onClick={clearAll}
                  className="text-xs text-gray-500 hover:text-red-400 transition-colors">
                  Clear all
                </button>
              )}
            </div>

            <div className="overflow-y-auto max-h-80">
              {notifications.length === 0 ? (
                <div className="text-center py-8 text-xs text-gray-600">No notifications yet</div>
              ) : (
                notifications.map(n => (
                  <div key={n.id} className="flex items-start gap-3 px-4 py-3 border-b border-gray-200/50 hover:bg-gray-100/40 transition-colors">
                    <div className={`w-2 h-2 rounded-full mt-1.5 shrink-0 ${TYPE_DOT[n.type] ?? 'bg-gray-500'}`} />
                    <div className="flex-1 min-w-0">
                      <div className={`text-xs font-semibold ${TYPE_LABEL[n.type] ?? 'text-gray-700'}`}>{n.title}</div>
                      <div className="text-xs text-gray-600 mt-0.5 leading-relaxed">{n.message}</div>
                      <div className="text-xs text-gray-600 mt-1">{fmt(n.ts)}</div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
