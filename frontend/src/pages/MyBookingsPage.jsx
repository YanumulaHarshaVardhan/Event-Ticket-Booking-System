import { Calendar, CheckCircle2, MapPin, RefreshCw, Ticket, XCircle } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { CancelBookingDialog } from '../components/bookings/CancelBookingDialog'
import { useAuth } from '../hooks/useAuth'
import { cancelBooking, listMyBookings } from '../services/bookingsService'
import { formatCurrency, formatDateTimeFull, isEventStarted } from '../utils/formatters'

const STATUS_TABS = [
  { key: 'ALL', label: 'All Bookings' },
  { key: 'CONFIRMED', label: 'Confirmed' },
  { key: 'CANCELLED', label: 'Cancelled' },
]

export function MyBookingsPage() {
  const { token } = useAuth()
  const [bookings, setBookings] = useState([])
  const [filterStatus, setFilterStatus] = useState('ALL')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const [targetBooking, setTargetBooking] = useState(null)
  const [cancelling, setCancelling] = useState(false)
  const [cancelError, setCancelError] = useState('')

  const loadBookings = useCallback(
    async (signal) => {
      if (!token) return
      setLoading(true)
      setError('')
      try {
        const data = await listMyBookings(token, { signal })
        setBookings(Array.isArray(data) ? data : [])
      } catch (err) {
        if (err.name === 'AbortError') return
        setError(err.message || 'Could not load your bookings.')
      } finally {
        setLoading(false)
      }
    },
    [token],
  )

  useEffect(() => {
    if (!token) return undefined
    const controller = new AbortController()
    listMyBookings(token, { signal: controller.signal })
      .then((data) => {
        setBookings(Array.isArray(data) ? data : [])
        setError('')
        setLoading(false)
      })
      .catch((err) => {
        if (err.name === 'AbortError') return
        setError(err.message || 'Could not load your bookings.')
        setLoading(false)
      })
    return () => controller.abort()
  }, [token])

  const filteredBookings = useMemo(() => {
    if (filterStatus === 'ALL') return bookings
    return bookings.filter((b) => b.status === filterStatus)
  }, [bookings, filterStatus])

  const handleConfirmCancel = async (bookingId) => {
    setCancelling(true)
    setCancelError('')
    try {
      const updated = await cancelBooking(token, bookingId)
      setBookings((prev) => prev.map((b) => (b.id === bookingId ? updated : b)))
      setTargetBooking(null)
      setNotice('Booking cancelled and tickets released back to event availability.')
    } catch (err) {
      setCancelError(err.message || 'Unable to cancel booking.')
    } finally {
      setCancelling(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">My Bookings</h1>
          <p className="mt-1 text-sm text-slate-600">
            Review your confirmed reservations, historical totals, and cancellations.
          </p>
        </div>

        <div className="flex flex-wrap gap-2" role="group" aria-label="Filter bookings by status">
          {STATUS_TABS.map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setFilterStatus(tab.key)}
              className={`rounded-full px-4 py-1.5 text-xs font-semibold transition ${
                filterStatus === tab.key
                  ? 'bg-indigo-600 text-white'
                  : 'bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {notice && (
        <div
          role="status"
          className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800"
        >
          {notice}
        </div>
      )}

      {loading ? (
        <div className="space-y-4">
          {[1, 2].map((n) => (
            <div key={n} className="surface-card h-36 animate-pulse bg-slate-100" />
          ))}
        </div>
      ) : error ? (
        <div role="alert" className="surface-card p-8 text-center">
          <p className="text-sm font-semibold text-red-700">{error}</p>
          <button
            type="button"
            onClick={() => loadBookings()}
            className="btn-primary mt-4 gap-2"
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            Retry
          </button>
        </div>
      ) : filteredBookings.length === 0 ? (
        <div className="surface-card p-12 text-center">
          <Ticket className="mx-auto h-12 w-12 text-slate-400" aria-hidden="true" />
          <h2 className="mt-4 text-lg font-bold text-slate-900">No bookings to show</h2>
          <p className="mt-1 text-sm text-slate-500">
            {filterStatus === 'ALL'
              ? 'You have not booked any tickets yet.'
              : `No ${filterStatus.toLowerCase()} bookings found.`}
          </p>
          <Link to="/events" className="btn-primary mt-5">
            Browse Upcoming Events
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredBookings.map((booking) => {
            const isConfirmed = booking.status === 'CONFIRMED'
            const started = isEventStarted(booking.event_datetime)
            const canCancel = isConfirmed && !started

            return (
              <article
                key={booking.id}
                className={`surface-card flex flex-col justify-between gap-5 border-l-4 p-6 transition hover:shadow-md sm:flex-row sm:items-center ${
                  isConfirmed ? 'border-l-emerald-500' : 'border-l-slate-300'
                }`}
              >
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <h2 className="text-lg font-bold text-slate-900">
                      {booking.event_name || 'Event Reservation'}
                    </h2>
                    {isConfirmed ? (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-200">
                        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                        CONFIRMED
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-full bg-red-50 px-2.5 py-0.5 text-xs font-semibold text-red-700 ring-1 ring-red-200">
                        <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                        CANCELLED
                      </span>
                    )}
                  </div>

                  <div className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-slate-600">
                    {booking.event_venue && (
                      <span className="inline-flex items-center gap-1.5">
                        <MapPin className="h-4 w-4 text-slate-400" aria-hidden="true" />
                        {booking.event_venue}
                      </span>
                    )}
                    <span className="inline-flex items-center gap-1.5">
                      <Calendar className="h-4 w-4 text-slate-400" aria-hidden="true" />
                      Event: {formatDateTimeFull(booking.event_datetime)}
                    </span>
                  </div>

                  <p className="text-xs text-slate-500">
                    Booking ID: <span className="font-mono">{booking.id}</span> · Booked on{' '}
                    {formatDateTimeFull(booking.booked_at)}
                  </p>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-6 border-t border-slate-100 pt-4 sm:border-t-0 sm:pt-0">
                  <div className="text-left sm:text-right">
                    <p className="text-xs text-slate-500">
                      {booking.tickets} {booking.tickets === 1 ? 'ticket' : 'tickets'}
                    </p>
                    <p className="text-lg font-bold text-slate-900">
                      {formatCurrency(booking.total_price)}
                    </p>
                  </div>

                  <button
                    type="button"
                    disabled={!canCancel}
                    onClick={() => {
                      setCancelError('')
                      setTargetBooking(booking)
                    }}
                    className="rounded-xl border border-red-200 bg-red-50 px-4 py-2 text-sm font-semibold text-red-700 transition hover:bg-red-100 disabled:cursor-not-allowed disabled:border-slate-200 disabled:bg-slate-100 disabled:text-slate-400"
                  >
                    {isConfirmed ? (started ? 'Event Started' : 'Cancel Booking') : 'Cancelled'}
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      )}

      <CancelBookingDialog
        booking={targetBooking}
        isOpen={Boolean(targetBooking)}
        isSubmitting={cancelling}
        error={cancelError}
        onClose={() => {
          if (!cancelling) setTargetBooking(null)
        }}
        onConfirm={handleConfirmCancel}
      />
    </div>
  )
}
