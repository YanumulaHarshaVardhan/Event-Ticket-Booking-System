import { CheckCircle2 } from 'lucide-react'
import { formatCurrency, formatDateTimeFull } from '../../utils/formatters'
import { Modal } from '../common/Modal'

export function BookingConfirmationModal({ booking, isOpen, onClose, onViewMyBookings }) {
  if (!booking) return null

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Booking Confirmed">
      <div className="space-y-4">
        <div className="flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-emerald-900">
          <CheckCircle2 className="h-6 w-6 shrink-0 text-emerald-600" aria-hidden="true" />
          <div>
            <p className="font-semibold">Your tickets are confirmed!</p>
            <p className="text-xs text-emerald-700">
              Your seats have been reserved under your account.
            </p>
          </div>
        </div>

        <dl className="divide-y divide-slate-100 rounded-xl border border-slate-200 text-sm">
          <div className="flex justify-between gap-4 px-4 py-2.5">
            <dt className="text-slate-500">Booking ID</dt>
            <dd className="font-mono text-xs font-semibold text-slate-900">{booking.id}</dd>
          </div>
          <div className="flex justify-between gap-4 px-4 py-2.5">
            <dt className="text-slate-500">Event</dt>
            <dd className="font-semibold text-slate-900">{booking.event_name || booking.event_id}</dd>
          </div>
          <div className="flex justify-between gap-4 px-4 py-2.5">
            <dt className="text-slate-500">Event Date & Time</dt>
            <dd className="text-slate-800">{formatDateTimeFull(booking.event_datetime)}</dd>
          </div>
          <div className="flex justify-between gap-4 px-4 py-2.5">
            <dt className="text-slate-500">Tickets</dt>
            <dd className="font-semibold text-slate-900">{booking.tickets}</dd>
          </div>
          <div className="flex justify-between gap-4 px-4 py-2.5">
            <dt className="text-slate-500">Total Price</dt>
            <dd className="font-bold text-indigo-700">{formatCurrency(booking.total_price)}</dd>
          </div>
          <div className="flex justify-between gap-4 px-4 py-2.5">
            <dt className="text-slate-500">Status</dt>
            <dd className="font-semibold text-emerald-700">{booking.status}</dd>
          </div>
        </dl>

        <div className="flex justify-end gap-3 pt-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Continue Browsing
          </button>
          <button type="button" onClick={onViewMyBookings} className="btn-primary">
            View My Bookings
          </button>
        </div>
      </div>
    </Modal>
  )
}
