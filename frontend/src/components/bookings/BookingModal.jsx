import { AlertCircle, Minus, Plus } from 'lucide-react'
import { useState } from 'react'
import { formatCurrency, formatDateTimeFull } from '../../utils/formatters'
import { Modal } from '../common/Modal'

function BookingForm({ event, isSubmitting, error, onClose, onConfirm }) {
  const [tickets, setTickets] = useState(1)
  const [validationError, setValidationError] = useState('')

  const maxSeats = Math.max(event.available_seats, 0)
  const unitPrice = Number(event.ticket_price || 0)
  const estimatedTotal = unitPrice * (Number.isInteger(tickets) && tickets > 0 ? tickets : 0)

  const updateTickets = (next) => {
    setValidationError('')
    setTickets(next)
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    if (isSubmitting) return

    const parsed = Number(tickets)
    if (!Number.isInteger(parsed) || parsed < 1) {
      setValidationError('Ticket quantity must be a whole number of at least 1.')
      return
    }
    if (parsed > maxSeats) {
      setValidationError(`Only ${maxSeats} seats are currently available.`)
      return
    }
    onConfirm(event.id, parsed)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5" noValidate>
      <div className="rounded-xl bg-slate-50 p-4 text-sm">
        <p className="font-bold text-slate-900">{event.name}</p>
        <p className="mt-1 text-slate-600">{event.venue}</p>
        <p className="mt-1 text-xs text-slate-500">{formatDateTimeFull(event.event_datetime)}</p>
        <div className="mt-3 flex items-center justify-between border-t border-slate-200 pt-3">
          <span className="text-slate-600">
            Unit price: <strong className="text-slate-900">{formatCurrency(unitPrice)}</strong>
          </span>
          <span className="text-slate-600">
            Available: <strong className="text-slate-900">{maxSeats}</strong>
          </span>
        </div>
      </div>

      <div>
        <label
          htmlFor="booking-tickets-input"
          className="block text-sm font-semibold text-slate-700"
        >
          Number of tickets
        </label>
        <div className="mt-2 flex items-center gap-3">
          <button
            type="button"
            onClick={() => updateTickets(Math.max(1, Number(tickets || 1) - 1))}
            disabled={isSubmitting || tickets <= 1}
            aria-label="Decrease ticket quantity"
            className="flex h-10 w-10 items-center justify-center rounded-xl border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            <Minus className="h-4 w-4" aria-hidden="true" />
          </button>
          <input
            id="booking-tickets-input"
            type="number"
            min={1}
            max={maxSeats || 1}
            step={1}
            value={tickets}
            onChange={(e) => {
              const val = e.target.value
              updateTickets(val === '' ? '' : Number(val))
            }}
            className="w-24 rounded-xl border border-slate-300 px-3 py-2 text-center text-base font-semibold text-slate-900 focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="button"
            onClick={() => updateTickets(Math.min(maxSeats, Number(tickets || 0) + 1))}
            disabled={isSubmitting || tickets >= maxSeats}
            aria-label="Increase ticket quantity"
            className="flex h-10 w-10 items-center justify-center rounded-xl border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </div>

      <div className="flex items-center justify-between rounded-xl border border-indigo-100 bg-indigo-50/60 px-4 py-3">
        <span className="text-sm font-medium text-indigo-950">Estimated Total</span>
        <span className="text-lg font-bold text-indigo-700" data-testid="booking-total-price">
          {formatCurrency(estimatedTotal)}
        </span>
      </div>

      {(validationError || error) && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{validationError || error}</span>
        </div>
      )}

      <div className="flex justify-end gap-3 pt-2">
        <button
          type="button"
          onClick={onClose}
          disabled={isSubmitting}
          className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
        >
          Cancel
        </button>
        <button type="submit" disabled={isSubmitting || maxSeats < 1} className="btn-primary">
          {isSubmitting ? 'Booking...' : 'Confirm Booking'}
        </button>
      </div>
    </form>
  )
}

export function BookingModal({ event, isOpen, isSubmitting, error, onClose, onConfirm }) {
  if (!event) return null

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Book Event Tickets">
      {isOpen && (
        <BookingForm
          key={event.id}
          event={event}
          isSubmitting={isSubmitting}
          error={error}
          onClose={onClose}
          onConfirm={onConfirm}
        />
      )}
    </Modal>
  )
}
