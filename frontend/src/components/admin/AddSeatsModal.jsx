import { AlertCircle } from 'lucide-react'
import { useState } from 'react'
import { Modal } from '../common/Modal'

function AddSeatsForm({ event, isSubmitting, error, onClose, onConfirm }) {
  const [seats, setSeats] = useState('25')
  const [validationError, setValidationError] = useState('')

  const parsedSeats = Number(seats)
  const validAddition = Number.isInteger(parsedSeats) && parsedSeats >= 1
  const projectedTotal = event.available_seats + (validAddition ? parsedSeats : 0)

  const handleSubmit = (e) => {
    e.preventDefault()
    if (isSubmitting) return

    if (!validAddition) {
      setValidationError('Seats to add must be a positive whole number.')
      return
    }
    onConfirm(event.id, parsedSeats)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      <div className="rounded-xl bg-slate-50 p-4 text-sm">
        <p className="font-semibold text-slate-900">{event.name}</p>
        <p className="mt-1 text-slate-600">
          Current available seats: <strong>{event.available_seats}</strong>
        </p>
      </div>

      <div>
        <label htmlFor="add-seats-input" className="block text-sm font-medium text-slate-700">
          Seats to add
        </label>
        <input
          id="add-seats-input"
          type="number"
          min={1}
          step={1}
          value={seats}
          onChange={(e) => {
            setValidationError('')
            setSeats(e.target.value)
          }}
          className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        />
      </div>

      <div className="flex items-center justify-between rounded-xl bg-indigo-50 px-4 py-3 text-sm">
        <span className="text-indigo-900">Updated seat count</span>
        <strong className="text-indigo-700">{projectedTotal}</strong>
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
          {isSubmitting ? 'Adding...' : 'Add Seats'}
        </button>
      </div>
    </form>
  )
}

export function AddSeatsModal({ event, isOpen, isSubmitting, error, onClose, onConfirm }) {
  if (!event) return null

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Add Available Seats">
      {isOpen && (
        <AddSeatsForm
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
