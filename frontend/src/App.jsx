import { useState, useEffect } from 'react'
import { AuthProvider, useAuth } from './context/AuthContext'
import { NotificationProvider } from './context/NotificationContext'
import Login from './pages/Login'
import Sidebar from './components/Sidebar'
import ToastContainer from './components/ToastContainer'
import Dashboard from './pages/Dashboard'
import Leads from './pages/Leads'
import Cases from './pages/Cases'
import ReviewQueue from './pages/ReviewQueue'
import Analytics from './pages/Analytics'
import TrafficStudies from './pages/TrafficStudies'
import UserManagement from './pages/UserManagement'
import Feedback from './pages/Feedback'
import JourneyAnalysis from './pages/JourneyAnalysis'
import ModelConfig from './pages/ModelConfig'
import PerformanceMetrics from './pages/PerformanceMetrics'
import ClientPortal from './pages/ClientPortal'
import LandingPage from './pages/LandingPage'
import DemoRequests from './pages/DemoRequests'

const PAGES = {
  dashboard:   Dashboard,
  leads:       Leads,
  cases:       Cases,
  review:      ReviewQueue,
  studies:     TrafficStudies,
  analytics:   Analytics,
  users:       UserManagement,
  feedback:    Feedback,
  journey:     JourneyAnalysis,
  modelconfig: ModelConfig,
  metrics:     PerformanceMetrics,
  client:      ClientPortal,
  demos:       DemoRequests,
}

function AppInner() {
  const { user, loading } = useAuth()
  const [page, setPage] = useState('dashboard')
  const Page = PAGES[page] ?? Dashboard

  // Route client users to their portal once auth resolves
  useEffect(() => {
    if (user?.role === 'client' && page === 'dashboard') setPage('client')
  }, [user])

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center space-y-3">
          <div className="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin mx-auto" />
          <div className="text-sm text-gray-500">Loading…</div>
        </div>
      </div>
    )
  }

  if (!user) {
    return <Login onLogin={(u) => setPage(u?.role === 'client' ? 'client' : 'dashboard')} />
  }

  return (
    <NotificationProvider>
      <div className="flex h-screen overflow-hidden">
        <Sidebar active={page} onNav={setPage} />
        <main className="flex-1 overflow-y-auto">
          <Page onNav={setPage} />
        </main>
      </div>
      <ToastContainer />
    </NotificationProvider>
  )
}

export default function App() {
  const path = window.location.pathname
  if (path === '/demo' || path === '/demo/') {
    return <LandingPage />
  }
  return (
    <AuthProvider>
      <AppInner />
    </AuthProvider>
  )
}
