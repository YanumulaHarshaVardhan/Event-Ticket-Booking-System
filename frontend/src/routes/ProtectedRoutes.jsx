import { ShieldAlert } from 'lucide-react'
import { Link, Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'

function LoadingScreen() {
  return (
    <div className="flex min-h-[60vh] items-center justify-center" role="status">
      <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
      <span className="sr-only">Loading session...</span>
    </div>
  )
}

export function ProtectedRoute() {
  const { isAuthenticated, isInitializing } = useAuth()
  const location = useLocation()

  if (isInitializing) return <LoadingScreen />
  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  return <Outlet />
}

export function AdminRoute() {
  const { isAuthenticated, isAdmin, isInitializing } = useAuth()
  const location = useLocation()

  if (isInitializing) return <LoadingScreen />
  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  if (!isAdmin) {
    return (
      <div className="mx-auto max-w-lg py-16 text-center">
        <div className="surface-card p-8">
          <ShieldAlert className="mx-auto h-12 w-12 text-red-600" aria-hidden="true" />
          <h1 className="mt-4 text-xl font-bold text-slate-900">Access Restricted</h1>
          <p className="mt-2 text-sm text-slate-600">
            Administrator privileges are required to access the Admin Dashboard.
          </p>
          <Link to="/events" className="btn-primary mt-6">
            Back to Events
          </Link>
        </div>
      </div>
    )
  }
  return <Outlet />
}

export function PublicOnlyRoute() {
  const { isAuthenticated, isInitializing } = useAuth()
  if (isInitializing) return <LoadingScreen />
  if (isAuthenticated) {
    return <Navigate to="/events" replace />
  }
  return <Outlet />
}
