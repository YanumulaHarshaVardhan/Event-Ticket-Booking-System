import { CalendarSearch, RefreshCw, RotateCcw, Search, Sparkles } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { BookingConfirmationModal } from '../components/bookings/BookingConfirmationModal'
import { BookingModal } from '../components/bookings/BookingModal'
import { EventCard } from '../components/events/EventCard'
import { useAuth } from '../hooks/useAuth'
import { bookEventTickets } from '../services/bookingsService'
import { listUpcomingEvents, searchEvents } from '../services/eventsService'

const INITIAL_FILTERS = {
  name: '',
  venue: '',
  category: '',
  start_date: '',
  end_date: '',
  min_price: '',
  max_price: '',
}

const CATEGORIES = [
  { value: '', label: 'All Categories' },
  { value: 'concert', label: 'Concert' },
  { value: 'conference', label: 'Conference' },
  { value: 'sports', label: 'Sports' },
  { value: 'theatre', label: 'Theatre' },
]

export function EventsPage() {
  const { token } = useAuth()
  const navigate = useNavigate()

  const [filters, setFilters] = useState(INITIAL_FILTERS)
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [selectedEvent, setSelectedEvent] = useState(null)
  const [bookingSubmitting, setBookingSubmitting] = useState(false)
  const [bookingError, setBookingError] = useState('')
  const [confirmedBooking, setConfirmedBooking] = useState(null)

  const abortRef = useRef(null)

  const hasActiveFilters = useMemo(
    () => Object.values(filters).some((v) => String(v).trim() !== ''),
    [filters],
  )

  const loadEvents = useCallback(
    async (activeFilters) => {
      if (!token) return
      abortRef.current?.abort()
      const controller = new AbortController()
      abortRef.current = controller

      setLoading(true)
      setError('')

      const usingSearch = Object.values(activeFilters).some((v) => String(v).trim() !== '')
      try {
        const data = usingSearch
          ? await searchEvents(token, activeFilters, { signal: controller.signal })
          : await listUpcomingEvents(token, { signal: controller.signal })
        setEvents(Array.isArray(data) ? data : [])
      } catch (err) {
        if (err.name === 'AbortError') return
        setError(err.message || 'Unable to load events right now.')
      } finally {
        if (abortRef.current === controller) {
          setLoading(false)
        }
      }
    },
    [token],
  )

  useEffect(() => {
    const timer = setTimeout(() => {
      loadEvents(filters)
    }, 200)
    return () => {
      clearTimeout(timer)
      abortRef.current?.abort()
    }
  }, [filters, loadEvents])

  const handleBookClick = (event) => {
    setBookingError('')
    setSelectedEvent(event)
  }

  const handleConfirmBooking = async (eventId, tickets) => {
    setBookingSubmitting(true)
    setBookingError('')
    try {
      const booking = await bookEventTickets(token, eventId, tickets)
      setSelectedEvent(null)
      setConfirmedBooking(booking)
      await loadEvents(filters)
    } catch (err) {
      setBookingError(err.message || 'Unable to complete booking.')
      await loadEvents(filters)
    } finally {
      setBookingSubmitting(false)
    }
  }

  const updateFilter = (field, value) => {
    setFilters((prev) => ({ ...prev, [field]: value }))
  }

  return (
    <div className="space-y-8">
      <section className="overflow-hidden rounded-3xl bg-gradient-to-r from-indigo-600 via-indigo-700 to-violet-700 px-6 py-10 text-white shadow-lg sm:px-10">
        <div className="max-w-2xl">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold tracking-wide">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            Upcoming Live Experiences
          </span>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight sm:text-4xl">
            Discover &amp; Book Unforgettable Events
          </h1>
          <p className="mt-2 text-sm text-indigo-100 sm:text-base">
            Explore concerts, tech conferences, sports finals, and theatre shows with instant seat
            confirmation.
          </p>
        </div>
      </section>

      <section className="surface-card p-5 sm:p-6" aria-label="Search and filter events">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-bold text-slate-900">Find Events</h2>
          <div className="flex items-center gap-3">
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
              {events.length} {events.length === 1 ? 'event' : 'events'} found
            </span>
            {hasActiveFilters && (
              <button
                type="button"
                onClick={() => setFilters(INITIAL_FILTERS)}
                className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-semibold text-indigo-600 hover:bg-indigo-50"
              >
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                Clear filters
              </button>
            )}
          </div>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="relative">
            <label htmlFor="search-name" className="sr-only">
              Search by event name
            </label>
            <Search
              className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400"
              aria-hidden="true"
            />
            <input
              id="search-name"
              type="search"
              value={filters.name}
              onChange={(e) => updateFilter('name', e.target.value)}
              placeholder="Search event name..."
              className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="search-venue" className="sr-only">
              Filter by venue
            </label>
            <input
              id="search-venue"
              type="search"
              value={filters.venue}
              onChange={(e) => updateFilter('venue', e.target.value)}
              placeholder="Filter by venue..."
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label htmlFor="filter-start-date" className="sr-only">
                Start date
              </label>
              <input
                id="filter-start-date"
                type="date"
                aria-label="Start date"
                value={filters.start_date}
                onChange={(e) => updateFilter('start_date', e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-2.5 py-2 text-xs focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="filter-end-date" className="sr-only">
                End date
              </label>
              <input
                id="filter-end-date"
                type="date"
                aria-label="End date"
                value={filters.end_date}
                onChange={(e) => updateFilter('end_date', e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-2.5 py-2 text-xs focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label htmlFor="filter-min-price" className="sr-only">
                Minimum price
              </label>
              <input
                id="filter-min-price"
                type="number"
                min={0}
                placeholder="Min ₹"
                value={filters.min_price}
                onChange={(e) => updateFilter('min_price', e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-2.5 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="filter-max-price" className="sr-only">
                Maximum price
              </label>
              <input
                id="filter-max-price"
                type="number"
                min={0}
                placeholder="Max ₹"
                value={filters.max_price}
                onChange={(e) => updateFilter('max_price', e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-2.5 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-2" role="group" aria-label="Filter by category">
          {CATEGORIES.map((cat) => {
            const active = filters.category === cat.value
            return (
              <button
                key={cat.value || 'all'}
                type="button"
                onClick={() => updateFilter('category', cat.value)}
                className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                  active
                    ? 'bg-indigo-600 text-white shadow-xs'
                    : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                }`}
              >
                {cat.label}
              </button>
            )
          })}
        </div>
      </section>

      {loading ? (
        <div
          className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3"
          aria-label="Loading events"
        >
          {[1, 2, 3].map((n) => (
            <div key={n} className="surface-card h-72 animate-pulse bg-slate-100" />
          ))}
        </div>
      ) : error ? (
        <div role="alert" className="surface-card p-8 text-center">
          <p className="text-sm font-semibold text-red-700">{error}</p>
          <button
            type="button"
            onClick={() => loadEvents(filters)}
            className="btn-primary mt-4 gap-2"
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            Retry
          </button>
        </div>
      ) : events.length === 0 ? (
        <div className="surface-card p-12 text-center">
          <CalendarSearch className="mx-auto h-12 w-12 text-slate-400" aria-hidden="true" />
          <h3 className="mt-4 text-lg font-bold text-slate-900">No upcoming events match</h3>
          <p className="mt-1 text-sm text-slate-500">
            Try adjusting your search keywords, date window, or price range.
          </p>
          {hasActiveFilters && (
            <button
              type="button"
              onClick={() => setFilters(INITIAL_FILTERS)}
              className="btn-primary mt-5"
            >
              Reset Filters
            </button>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {events.map((event) => (
            <EventCard key={event.id} event={event} onBook={handleBookClick} />
          ))}
        </div>
      )}

      <BookingModal
        event={selectedEvent}
        isOpen={Boolean(selectedEvent)}
        isSubmitting={bookingSubmitting}
        error={bookingError}
        onClose={() => {
          if (!bookingSubmitting) setSelectedEvent(null)
        }}
        onConfirm={handleConfirmBooking}
      />

      <BookingConfirmationModal
        booking={confirmedBooking}
        isOpen={Boolean(confirmedBooking)}
        onClose={() => setConfirmedBooking(null)}
        onViewMyBookings={() => {
          setConfirmedBooking(null)
          navigate('/bookings')
        }}
      />
    </div>
  )
}
