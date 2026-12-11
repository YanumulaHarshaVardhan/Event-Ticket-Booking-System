import { Link } from 'react-router-dom'

export function NotFoundPage() {
  return (
    <div className="mx-auto max-w-md py-16 text-center">
      <div className="surface-card p-8">
        <p className="text-sm font-bold uppercase tracking-wider text-indigo-600">404</p>
        <h1 className="mt-2 text-2xl font-bold text-slate-900">Page not found</h1>
        <p className="mt-2 text-sm text-slate-600">
          The page you requested does not exist or has been moved.
        </p>
        <Link to="/events" className="btn-primary mt-6">
          Go to Events
        </Link>
      </div>
    </div>
  )
}
