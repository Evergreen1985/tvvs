import { createContext, useContext, useState, useEffect, useRef, useCallback } from 'react'

const NotificationContext = createContext(null)

const MAX_NOTIFICATIONS = 50
const TOAST_DURATION = 5000
const RECONNECT_DELAY = 3000

function makeId() {
  return Math.random().toString(36).slice(2)
}

function eventToNotification(event) {
  const id = makeId()
  const ts = new Date()

  switch (event.type) {
    case 'new_case':
      return { id, ts, type: 'info', title: 'New Case Submitted',
        message: `${event.filename ?? 'File'} → ${event.case_number}`, caseId: event.case_id }
    case 'case_processed':
      return { id, ts, type: statusToType(event.status), title: 'Case Processed',
        message: `${event.case_number} — ${event.status.replace(/_/g,' ')} (${event.confidence}%)`,
        caseId: event.case_id }
    case 'review_decision':
      return { id, ts, type: event.decision === 'approved' ? 'success' : 'warning',
        title: 'Review Decision', message: `${event.case_number} ${event.decision} by ${event.reviewer}`,
        caseId: event.case_id }
    case 'sla_breach':
      return { id, ts, type: 'error', title: 'SLA Breached',
        message: `${event.case_number} is ${event.overdue_minutes}m overdue (P${event.priority})`,
        caseId: event.case_id }
    case 'sla_warning':
      return { id, ts, type: 'warning', title: 'SLA Warning',
        message: `${event.case_number} due in ${event.minutes_left}m (P${event.priority})`,
        caseId: event.case_id }
    default:
      return null
  }
}

function statusToType(status) {
  if (status === 'auto_approved' || status === 'reviewed_approved') return 'success'
  if (status === 'hard_blocked' || status === 'reviewed_rejected') return 'error'
  if (status === 'soft_flagged') return 'warning'
  return 'info'
}

export function NotificationProvider({ children }) {
  const [notifications, setNotifications] = useState([])
  const [toasts, setToasts] = useState([])
  const [unread, setUnread] = useState(0)
  const wsRef = useRef(null)
  const reconnectRef = useRef(null)

  const addNotification = useCallback((notif) => {
    setNotifications(prev => [notif, ...prev].slice(0, MAX_NOTIFICATIONS))
    setUnread(n => n + 1)
    setToasts(prev => [...prev, { ...notif, toastId: makeId() }])
    setTimeout(() => {
      setToasts(prev => prev.filter(t => t.id !== notif.id))
    }, TOAST_DURATION)
  }, [])

  const dismissToast = useCallback((toastId) => {
    setToasts(prev => prev.filter(t => t.toastId !== toastId))
  }, [])

  const markAllRead = useCallback(() => setUnread(0), [])
  const clearAll = useCallback(() => { setNotifications([]); setUnread(0) }, [])

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return

    // In dev Vite proxies /api but not WS — connect directly to backend
    const wsHost = import.meta.env.DEV ? 'localhost:8000' : window.location.host
    const wsProto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const ws = new WebSocket(`${wsProto}://${wsHost}/ws`)
    wsRef.current = ws

    ws.onmessage = (e) => {
      try {
        const event = JSON.parse(e.data)
        if (event.type === 'pong') return
        const notif = eventToNotification(event)
        if (notif) addNotification(notif)
      } catch {}
    }

    ws.onclose = () => {
      reconnectRef.current = setTimeout(connect, RECONNECT_DELAY)
    }

    ws.onerror = () => {
      ws.close()
    }

    // Ping every 30s to keep alive
    const pingInterval = setInterval(() => {
      if (ws.readyState === WebSocket.OPEN) ws.send('ping')
    }, 30000)

    ws.onclose = () => {
      clearInterval(pingInterval)
      reconnectRef.current = setTimeout(connect, RECONNECT_DELAY)
    }
  }, [addNotification])

  useEffect(() => {
    connect()
    return () => {
      clearTimeout(reconnectRef.current)
      wsRef.current?.close()
    }
  }, [connect])

  return (
    <NotificationContext.Provider value={{ notifications, toasts, unread, dismissToast, markAllRead, clearAll }}>
      {children}
    </NotificationContext.Provider>
  )
}

export const useNotifications = () => useContext(NotificationContext)
