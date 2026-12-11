import { AlertTriangle } from 'lucide-react'
import { Modal } from '../common/Modal'

export function CancelBookingDialog({ booking, isOpen, isSubmitting, error, onClose, onConfirm }) {
  if (!booking) return null

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Cancel Booking">
      <div className="space-y-4">
        <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" aria-hidden="true" />
          <div>
            <p className="font-semibold">
              Cancel {booking.tickets} {booking.tickets === 1 ? 'ticket' : 'tickets'} for{' '}
              {booking.event_name || 'this event'}?
            </p>
            <p className="mt-1 text-xs text-amber-800">
              Cancelling this booking marks it as cancelled and immediately releases your reserved
              tickets back to the event&apos;s available seats. This action cannot be undone.
            </p>
          </div>
        </div>

        {error && (
          <p role="alert" className="rounded-xl bg-red-50 p-3 text-sm text-red-700">
            {error}
          </p>
        )}

        <div className="flex justify-end gap-3 pt-2">
          <button
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Keep Booking
          </button>
          <button
            type="button"
            onClick={() => onConfirm(booking.id)}
            disabled={isSubmitting}
            className="inline-flex items-center justify-center rounded-xl bg-red-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-red-700 disabled:opacity-50"
          >
            {isSubmitting ? 'Cancelling...' : 'Confirm Cancellation'}
          </button>
        </div>
      </div>
    </Modal>
  )
}
