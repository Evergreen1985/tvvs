import { useNotifications } from '../context/NotificationContext'

const STYLES = {
  success: 'border-green-700 bg-green-900/80 text-green-200',
  error:   'border-red-700   bg-red-900/80   text-red-200',
  warning: 'border-yellow-700 bg-yellow-900/80 text-yellow-200',
  info:    'border-blue-700  bg-blue-900/80   text-blue-200',
}

const ICONS = {
  success: '✓',
  error:   '✗',
  warning: '⚠',
  info:    'ℹ',
}

export default function ToastContainer() {
  const { toasts, dismissToast } = useNotifications()

  if (!toasts.length) return null

  return (
    <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-2 max-w-sm w-full pointer-events-none">
      {toasts.map(t => (
        <div
          key={t.toastId}
          className={`pointer-events-auto flex items-start gap-3 px-4 py-3 rounded-xl border shadow-2xl backdrop-blur-sm animate-slide-in ${STYLES[t.type] ?? STYLES.info}`}
        >
          <span className="text-base mt-0.5 shrink-0">{ICONS[t.type]}</span>
          <div className="flex-1 min-w-0">
            <div className="text-xs font-semibold leading-none mb-1">{t.title}</div>
            <div className="text-xs opacity-80 leading-relaxed">{t.message}</div>
          </div>
          <button onClick={() => dismissToast(t.toastId)}
            className="text-xs opacity-50 hover:opacity-100 transition-opacity shrink-0 mt-0.5">×</button>
        </div>
      ))}
    </div>
  )
}
