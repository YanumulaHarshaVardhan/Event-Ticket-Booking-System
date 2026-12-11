import { Calendar, ShieldCheck } from 'lucide-react'
import { API_BASE_URL } from './services/apiConfig'

function App() {
  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white">
              <Calendar className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <p className="text-lg font-bold tracking-tight text-slate-900">Eventora</p>
              <p className="text-xs text-slate-500">Discover. Book. Experience.</p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            Foundation Ready
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <section className="surface-card p-8">
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Event Ticket Booking System
          </h1>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-600">
            Day 1 frontend shell initialized with React, Vite, and Tailwind CSS.
            Authentication, event discovery, booking, and admin interfaces will be wired to the
            FastAPI backend in upcoming phases.
          </p>
          <div className="mt-6 rounded-xl bg-slate-50 px-4 py-3 text-xs text-slate-600">
            Configured API Base URL:{' '}
            <code className="font-mono font-semibold text-indigo-700">{API_BASE_URL}</code>
          </div>
        </section>
      </main>
    </div>
  )
}

export default App
