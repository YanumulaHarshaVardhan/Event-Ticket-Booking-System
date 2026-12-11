import { AlertTriangle } from 'lucide-react'
import { Modal } from '../common/Modal'

export function DeleteEventDialog({ event, isOpen, isSubmitting, error, onClose, onConfirm }) {
  if (!event) return null

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Delete Event">
      <div className="space-y-4">
        <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-900">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" aria-hidden="true" />
          <div>
            <p className="font-semibold">
              Delete &ldquo;{event.name}&rdquo; ({event.event_code})?
            </p>
            <p className="mt-1 text-xs text-red-800">
              The event will be removed from upcoming listings and search. If existing bookings
              reference this event, it is soft-deleted to preserve customer booking history.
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
            Keep Event
          </button>
          <button
            type="button"
            onClick={() => onConfirm(event.id)}
            disabled={isSubmitting}
            className="inline-flex items-center justify-center rounded-xl bg-red-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-red-700 disabled:opacity-50"
          >
            {isSubmitting ? 'Deleting...' : 'Delete Event'}
          </button>
        </div>
      </div>
    </Modal>
  )
}
