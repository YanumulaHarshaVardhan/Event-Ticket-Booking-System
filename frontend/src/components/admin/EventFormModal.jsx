import { AlertCircle } from 'lucide-react'
import { useState } from 'react'
import { localDateTimeToUtcIso, toLocalDateAndTimeInputs } from '../../utils/formatters'
import { Modal } from '../common/Modal'

function buildInitialForm(initialEvent) {
  if (!initialEvent) {
    return {
      event_code: '',
      name: '',
      venue: '',
      category: 'concert',
      date: '',
      time: '18:00',
      ticket_price: '',
      available_seats: '',
    }
  }
  const { date, time } = toLocalDateAndTimeInputs(initialEvent.event_datetime)
  return {
    event_code: initialEvent.event_code || '',
    name: initialEvent.name || '',
    venue: initialEvent.venue || '',
    category: initialEvent.category || 'concert',
    date,
    time: time || '18:00',
    ticket_price: String(initialEvent.ticket_price ?? ''),
    available_seats: String(initialEvent.available_seats ?? ''),
  }
}

function EventForm({ initialEvent, isSubmitting, error, onClose, onSubmit }) {
  const isEditing = Boolean(initialEvent)
  const [form, setForm] = useState(() => buildInitialForm(initialEvent))
  const [validationError, setValidationError] = useState('')

  const updateField = (field, value) => {
    setValidationError('')
    setForm((prev) => ({ ...prev, [field]: value }))
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    if (isSubmitting) return

    if (!form.event_code.trim() || !form.name.trim() || !form.venue.trim()) {
      setValidationError('Event code, name, and venue are required.')
      return
    }
    if (!form.date || !form.time) {
      setValidationError('Event date and time are required.')
      return
    }
    const utcIso = localDateTimeToUtcIso(form.date, form.time)
    if (!utcIso) {
      setValidationError('Please enter a valid event date and time.')
      return
    }
    const price = Number(form.ticket_price)
    if (!Number.isFinite(price) || price < 0) {
      setValidationError('Ticket price must be a non-negative number.')
      return
    }
    const seats = Number(form.available_seats)
    if (!Number.isInteger(seats) || seats < 0) {
      setValidationError('Available seats must be a non-negative whole number.')
      return
    }

    onSubmit({
      event_code: form.event_code.trim(),
      name: form.name.trim(),
      venue: form.venue.trim(),
      category: form.category,
      event_datetime: utcIso,
      ticket_price: price.toFixed(2),
      available_seats: seats,
    })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="event-code" className="block text-sm font-medium text-slate-700">
            Event Code
          </label>
          <input
            id="event-code"
            type="text"
            value={form.event_code}
            onChange={(e) => updateField('event_code', e.target.value)}
            placeholder="EVT-101"
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <div>
          <label htmlFor="event-category" className="block text-sm font-medium text-slate-700">
            Category
          </label>
          <select
            id="event-category"
            value={form.category}
            onChange={(e) => updateField('category', e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
          >
            <option value="concert">Concert</option>
            <option value="conference">Conference</option>
            <option value="sports">Sports</option>
            <option value="theatre">Theatre</option>
          </select>
        </div>
      </div>

      <div>
        <label htmlFor="event-name" className="block text-sm font-medium text-slate-700">
          Event Name
        </label>
        <input
          id="event-name"
          type="text"
          value={form.name}
          onChange={(e) => updateField('name', e.target.value)}
          placeholder="Indie Music Festival"
          className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        />
      </div>

      <div>
        <label htmlFor="event-venue" className="block text-sm font-medium text-slate-700">
          Venue
        </label>
        <input
          id="event-venue"
          type="text"
          value={form.venue}
          onChange={(e) => updateField('venue', e.target.value)}
          placeholder="Bengaluru Convention Centre"
          className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="event-date" className="block text-sm font-medium text-slate-700">
            Date
          </label>
          <input
            id="event-date"
            type="date"
            value={form.date}
            onChange={(e) => updateField('date', e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <div>
          <label htmlFor="event-time" className="block text-sm font-medium text-slate-700">
            Time
          </label>
          <input
            id="event-time"
            type="time"
            value={form.time}
            onChange={(e) => updateField('time', e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="event-price" className="block text-sm font-medium text-slate-700">
            Ticket Price (INR)
          </label>
          <input
            id="event-price"
            type="number"
            min={0}
            step="0.01"
            value={form.ticket_price}
            onChange={(e) => updateField('ticket_price', e.target.value)}
            placeholder="999.00"
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <div>
          <label htmlFor="event-seats" className="block text-sm font-medium text-slate-700">
            Available Seats
          </label>
          <input
            id="event-seats"
            type="number"
            min={0}
            step={1}
            value={form.available_seats}
            onChange={(e) => updateField('available_seats', e.target.value)}
            placeholder="100"
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>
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
        <button type="submit" disabled={isSubmitting} className="btn-primary">
          {isSubmitting ? 'Saving...' : isEditing ? 'Save Changes' : 'Create Event'}
        </button>
      </div>
    </form>
  )
}

export function EventFormModal({
  isOpen,
  initialEvent,
  isSubmitting,
  error,
  onClose,
  onSubmit,
}) {
  const isEditing = Boolean(initialEvent)

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isEditing ? 'Update Event' : 'Create New Event'}
      maxWidthClass="max-w-xl"
    >
      {isOpen && (
        <EventForm
          key={initialEvent?.id || 'create'}
          initialEvent={initialEvent}
          isSubmitting={isSubmitting}
          error={error}
          onClose={onClose}
          onSubmit={onSubmit}
        />
      )}
    </Modal>
  )
}
