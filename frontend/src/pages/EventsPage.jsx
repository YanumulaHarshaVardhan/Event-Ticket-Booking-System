import {
  CalendarRange,
  CalendarSearch,
  Check,
  MapPin,
  RefreshCw,
  RotateCcw,
  Search,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react'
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
  categories: [],
  start_date: '',
  end_date: '',
  min_price: '',
  max_price: '',
}

const CATEGORY_OPTIONS = [
  { value: 'concert', label: 'Concert' },
  { value: 'conference', label: 'Conference' },
  { value: 'sports', label: 'Sports' },
  { value: 'theatre', label: 'Theatre' },
]

function isFilterValueActive(value) {
  return Array.isArray(value) ? value.length > 0 : String(value).trim() !== ''
}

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
    () => Object.values(filters).some(isFilterValueActive),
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

      const usingSearch = Object.values(activeFilters).some(isFilterValueActive)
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

  const toggleCategory = (categoryValue) => {
    setFilters((prev) => {
      const exists = prev.categories.includes(categoryValue)
      const next = exists
        ? prev.categories.filter((item) => item !== categoryValue)
        : [...prev.categories, categoryValue]
      return { ...prev, categories: next }
    })
  }

  return (
    <div className="space-y-8">
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-indigo-600 via-violet-600 to-purple-700 px-6 py-10 text-white shadow-xl shadow-indigo-900/15 sm:px-10 sm:py-12">
        <div
          className="pointer-events-none absolute -right-12 -top-12 h-64 w-64 rounded-full bg-white/10 blur-2xl"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute -bottom-16 right-24 h-48 w-48 rounded-full bg-fuchsia-400/20 blur-2xl"
          aria-hidden="true"
        />
        <div className="relative max-w-2xl">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3.5 py-1 text-xs font-semibold tracking-wide backdrop-blur-xs">
            <Sparkles className="h-3.5 w-3.5 text-amber-200" aria-hidden="true" />
            Upcoming Live Experiences
          </span>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight sm:text-4xl">
            Discover &amp; Book Unforgettable Events
          </h1>
          <p className="mt-2.5 text-sm leading-relaxed text-indigo-100 sm:text-base">
            Explore concerts, tech conferences, sports finals, and theatre shows with instant seat
            confirmation and transparent availability.
          </p>
        </div>
      </section>

      <section className="surface-card p-5 sm:p-6" aria-label="Search and filter events">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-4 w-4 text-indigo-600" aria-hidden="true" />
            <h2 className="text-lg font-bold text-slate-900">Find Events</h2>
          </div>
          <div className="flex items-center gap-3">
            <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700 ring-1 ring-indigo-100">
              {events.length} {events.length === 1 ? 'event' : 'events'} found
            </span>
            {hasActiveFilters && (
              <button
                type="button"
                onClick={() => setFilters(INITIAL_FILTERS)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-200"
              >
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                Clear filters
              </button>
            )}
          </div>
        </div>

        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-12">
          <div className="lg:col-span-3">
            <label
              htmlFor="search-name"
              className="mb-1.5 flex h-4 items-center text-xs font-semibold text-slate-700"
            >
              Event name
            </label>
            <span className="mb-1 block text-[11px] font-medium text-slate-400">
              Title or keyword
            </span>
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                aria-hidden="true"
              />
              <input
                id="search-name"
                type="search"
                value={filters.name}
                onChange={(e) => updateFilter('name', e.target.value)}
                placeholder="Search event name..."
                className="input-field h-10 py-2 pl-9"
              />
            </div>
          </div>

          <div className="lg:col-span-2">
            <label
              htmlFor="search-venue"
              className="mb-1.5 flex h-4 items-center text-xs font-semibold text-slate-700"
            >
              Venue or city
            </label>
            <span className="mb-1 block text-[11px] font-medium text-slate-400">
              Hall or city
            </span>
            <div className="relative">
              <MapPin
                className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                aria-hidden="true"
              />
              <input
                id="search-venue"
                type="search"
                value={filters.venue}
                onChange={(e) => updateFilter('venue', e.target.value)}
                placeholder="Filter by venue..."
                className="input-field h-10 py-2 pl-9"
              />
            </div>
          </div>

          <div className="sm:col-span-2 lg:col-span-4">
            <span className="mb-1.5 flex h-4 items-center gap-1.5 text-xs font-semibold text-slate-700">
              <CalendarRange className="h-3.5 w-3.5 text-indigo-500" aria-hidden="true" />
              Event date range
            </span>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label
                  htmlFor="filter-start-date"
                  className="mb-1 block text-[11px] font-medium text-slate-500"
                >
                  From date
                </label>
                <input
                  id="filter-start-date"
                  type="date"
                  aria-label="From date"
                  value={filters.start_date}
                  onChange={(e) => updateFilter('start_date', e.target.value)}
                  className="input-field h-10 px-2.5 py-2 text-xs"
                />
              </div>
              <div>
                <label
                  htmlFor="filter-end-date"
                  className="mb-1 block text-[11px] font-medium text-slate-500"
                >
                  To date
                </label>
                <input
                  id="filter-end-date"
                  type="date"
                  aria-label="To date"
                  value={filters.end_date}
                  onChange={(e) => updateFilter('end_date', e.target.value)}
                  className="input-field h-10 px-2.5 py-2 text-xs"
                />
              </div>
            </div>
          </div>

          <div className="sm:col-span-2 lg:col-span-3">
            <span className="mb-1.5 flex h-4 items-center text-xs font-semibold text-slate-700">
              Ticket price range (₹)
            </span>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label
                  htmlFor="filter-min-price"
                  className="mb-1 block text-[11px] font-medium text-slate-500"
                >
                  Min price
                </label>
                <input
                  id="filter-min-price"
                  type="number"
                  min={0}
                  placeholder="Min ₹"
                  value={filters.min_price}
                  onChange={(e) => updateFilter('min_price', e.target.value)}
                  className="input-field h-10 px-2.5 py-2 text-sm"
                />
              </div>
              <div>
                <label
                  htmlFor="filter-max-price"
                  className="mb-1 block text-[11px] font-medium text-slate-500"
                >
                  Max price
                </label>
                <input
                  id="filter-max-price"
                  type="number"
                  min={0}
                  placeholder="Max ₹"
                  value={filters.max_price}
                  onChange={(e) => updateFilter('max_price', e.target.value)}
                  className="input-field h-10 px-2.5 py-2 text-sm"
                />
              </div>
            </div>
          </div>
        </div>

        <div className="mt-5 border-t border-slate-100 pt-4">
          <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-semibold text-slate-700">
              Categories{' '}
              <span className="font-normal text-slate-400">(select one or more)</span>
            </span>
            {filters.categories.length > 0 && (
              <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700">
                {filters.categories.length} selected
              </span>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Filter by category">
            <button
              type="button"
              aria-pressed={filters.categories.length === 0}
              onClick={() => updateFilter('categories', [])}
              className={`inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-semibold transition-all duration-150 ${
                filters.categories.length === 0
                  ? 'bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-sm shadow-indigo-600/20'
                  : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              {filters.categories.length === 0 && (
                <Check className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              All Categories
            </button>
            {CATEGORY_OPTIONS.map((cat) => {
              const active = filters.categories.includes(cat.value)
              return (
                <button
                  key={cat.value}
                  type="button"
                  aria-pressed={active}
                  onClick={() => toggleCategory(cat.value)}
                  className={`inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-semibold transition-all duration-150 ${
                    active
                      ? 'bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-sm shadow-indigo-600/20'
                      : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                  }`}
                >
                  {active && <Check className="h-3.5 w-3.5" aria-hidden="true" />}
                  {cat.label}
                </button>
              )
            })}
          </div>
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
