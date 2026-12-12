import { Outlet } from 'react-router-dom'
import { Navbar } from '../components/common/Navbar'

export function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-transparent text-[#0F172A]">
      <Navbar />
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 bg-white py-5 text-center text-xs text-slate-500">
        Eventora — Event Ticket Booking System
      </footer>
    </div>
  )
}
