import {
  Calendar,
  CalendarRange,
  CalendarSearch,
  Check,
  Drama,
  MapPin,
  Music,
  RefreshCw,
  RotateCcw,
  Search,
  SlidersHorizontal,
  Sparkles,
  Ticket,
  Trophy,
  Users,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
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
  { value: 'concert', label: 'Concert', icon: Music },
  { value: 'conference', label: 'Conference', icon: Users },
  { value: 'sports', label: 'Sports', icon: Trophy },
  { value: 'theatre', label: 'Theatre', icon: Drama },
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
    <div className="space-y-5">
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-[#5B35F5] via-[#6D28D9] to-[#4C1D95] px-6 py-6 text-white shadow-xl shadow-indigo-900/20 sm:px-9 sm:py-6 lg:flex lg:h-[240px] lg:items-center">
        <div
          className="pointer-events-none absolute -left-12 -top-12 h-56 w-56 rounded-full bg-white/10 blur-2xl"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute -bottom-16 right-16 h-64 w-64 rounded-full bg-fuchsia-400/20 blur-2xl"
          aria-hidden="true"
        />

        <div className="relative grid w-full items-center gap-6 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold tracking-wide backdrop-blur-xs">
              <Sparkles className="h-3.5 w-3.5 text-amber-300" aria-hidden="true" />
              Upcoming Live Experiences
            </span>
            <h1 className="mt-2.5 text-2xl font-extrabold leading-tight tracking-tight sm:text-3xl">
              Discover &amp; Book Unforgettable{' '}
              <span className="text-amber-300">Events</span>
            </h1>
            <p className="mt-2 max-w-xl text-sm leading-relaxed text-indigo-100">
              Explore concerts, tech conferences, sports finals, and theatre shows with instant
              seat confirmation and transparent availability.
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() =>
                  document.getElementById('events-catalog')?.scrollIntoView({ behavior: 'smooth' })
                }
                className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2 text-sm font-bold text-indigo-700 shadow-md shadow-indigo-950/15 transition hover:bg-indigo-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white active:scale-[0.98]"
              >
                <Calendar className="h-4 w-4" aria-hidden="true" />
                Browse Events
              </button>
              <Link
                to="/bookings"
                className="inline-flex items-center gap-2 rounded-xl border border-white/35 bg-white/10 px-4 py-2 text-sm font-semibold text-white backdrop-blur-xs transition hover:bg-white/20 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white active:scale-[0.98]"
              >
                <Ticket className="h-4 w-4" aria-hidden="true" />
                My Bookings
              </Link>
            </div>
          </div>

          <div className="relative hidden justify-end lg:col-span-5 lg:flex" aria-hidden="true">
            <svg viewBox="0 0 380 210" fill="none" className="h-44 w-full max-w-[330px]">
              <defs>
                <linearGradient id="spot1" x1="120" y1="0" x2="180" y2="210" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#F5D0FE" stopOpacity="0.42" />
                  <stop offset="1" stopColor="#7C3AED" stopOpacity="0" />
                </linearGradient>
                <linearGradient id="spot2" x1="300" y1="0" x2="230" y2="210" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#DDD6FE" stopOpacity="0.45" />
                  <stop offset="1" stopColor="#6D28D9" stopOpacity="0" />
                </linearGradient>
                <linearGradient id="goldTicket" x1="80" y1="68" x2="215" y2="148" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#FDE047" />
                  <stop offset="1" stopColor="#F59E0B" />
                </linearGradient>
                <linearGradient id="heroCalTop" x1="230" y1="36" x2="342" y2="74" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#7C3AED" />
                  <stop offset="1" stopColor="#A855F7" />
                </linearGradient>
                <filter id="heroDrop" x="-15%" y="-15%" width="135%" height="140%">
                  <feDropShadow dx="0" dy="10" stdDeviation="8" floodColor="#1E1B4B" floodOpacity="0.32" />
                </filter>
              </defs>

              {/* Spotlight beams */}
              <polygon points="105,0 142,0 218,210 64,210" fill="url(#spot1)" />
              <polygon points="295,0 330,0 356,210 185,210" fill="url(#spot2)" />
              <circle cx="124" cy="10" r="6" fill="#FAF5FF" fillOpacity="0.9" />
              <circle cx="312" cy="10" r="6" fill="#FAF5FF" fillOpacity="0.9" />

              {/* Subtle crowd silhouette */}
              <path
                d="M25 210V182C36 176 48 184 58 179C68 173 79 180 90 174C102 167 112 178 124 174C135 170 145 162 155 172C167 183 180 171 192 178C204 185 215 170 227 177C238 184 252 173 264 179C276 185 289 170 301 177C314 184 328 168 342 175C356 182 368 172 378 178V210H25Z"
                fill="#2E1065"
                fillOpacity="0.52"
              />

              {/* Back purple ticket stub */}
              <g transform="rotate(-8 158 112)" filter="url(#heroDrop)">
                <rect x="92" y="76" width="132" height="72" rx="14" fill="#6366F1" />
              </g>

              {/* Gold EVENT Ticket */}
              <g transform="rotate(-17 152 104)" filter="url(#heroDrop)">
                <rect x="78" y="68" width="144" height="74" rx="14" fill="url(#goldTicket)" />
                <circle cx="78" cy="105" r="8" fill="#5B35F5" />
                <circle cx="222" cy="105" r="8" fill="#5B35F5" />
                <line
                  x1="100"
                  y1="76"
                  x2="100"
                  y2="134"
                  stroke="#B45309"
                  strokeOpacity="0.35"
                  strokeWidth="2"
                  strokeDasharray="4 4"
                />
                <text
                  x="114"
                  y="112"
                  fill="#451A03"
                  fontSize="20"
                  fontWeight="800"
                  letterSpacing="1"
                  fontFamily="Plus Jakarta Sans, Inter, sans-serif"
                >
                  EVENT
                </text>
                <path
                  d="M196 97L199 103L205 104L200 108L201 114L196 111L191 114L192 108L187 104L193 103Z"
                  fill="#78350F"
                />
              </g>

              {/* Tilted Calendar card */}
              <g transform="rotate(8 286 110)" filter="url(#heroDrop)">
                <rect x="230" y="46" width="114" height="114" rx="20" fill="#FFFFFF" />
                <path
                  d="M230 66C230 54.9543 238.954 46 250 46H324C335.046 46 344 54.9543 344 66V78H230V66Z"
                  fill="url(#heroCalTop)"
                />
                <rect x="258" y="34" width="10" height="20" rx="5" fill="#EDE9FE" stroke="#FFFFFF" strokeWidth="2" />
                <rect x="306" y="34" width="10" height="20" rx="5" fill="#EDE9FE" stroke="#FFFFFF" strokeWidth="2" />

                {[0, 1].map((row) =>
                  [0, 1, 2].map((col) => (
                    <rect
                      key={`${row}-${col}`}
                      x={245 + col * 30}
                      y={90 + row * 26}
                      width="22"
                      height="18"
                      rx="5"
                      fill="#EDE9FE"
                    />
                  )),
                )}
                <circle cx="301" cy="126" r="14" fill="#6D28D9" stroke="#FFFFFF" strokeWidth="2.5" />
                <path
                  d="M295 126L299 130L307 121"
                  stroke="#FFFFFF"
                  strokeWidth="2.4"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </g>
            </svg>
          </div>
        </div>
      </section>

      <section
        id="events-catalog"
        className="surface-card p-4 sm:p-5"
        aria-label="Search and filter events"
      >
        <div className="flex flex-wrap items-center justify-between gap-2.5">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-4 w-4 text-indigo-600" aria-hidden="true" />
            <h2 className="text-base font-bold text-slate-900 sm:text-lg">Find Events</h2>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700 ring-1 ring-indigo-100">
              {events.length} {events.length === 1 ? 'event' : 'events'} found
            </span>
            <button
              type="button"
              disabled={!hasActiveFilters}
              onClick={() => setFilters(INITIAL_FILTERS)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:border-slate-300 hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 disabled:cursor-not-allowed disabled:opacity-45"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              Clear Filters
            </button>
          </div>
        </div>

        <div className="mt-3.5 grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-12">
          <div className="lg:col-span-3">
            <label
              htmlFor="search-name"
              className="mb-1 flex h-4 items-center text-xs font-semibold text-slate-700"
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
                className="input-field h-9 py-1.5 pl-9"
              />
            </div>
          </div>

          <div className="lg:col-span-2">
            <label
              htmlFor="search-venue"
              className="mb-1 flex h-4 items-center text-xs font-semibold text-slate-700"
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
                className="input-field h-9 py-1.5 pl-9"
              />
            </div>
          </div>

          <div className="sm:col-span-2 lg:col-span-4">
            <span className="mb-1 flex h-4 items-center gap-1.5 text-xs font-semibold text-slate-700">
              <CalendarRange className="h-3.5 w-3.5 text-indigo-500" aria-hidden="true" />
              Event date range
            </span>
            <div className="grid grid-cols-1 gap-2 min-[420px]:grid-cols-2">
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
                  className="input-field h-9 px-2.5 py-1.5 text-xs"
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
                  className="input-field h-9 px-2.5 py-1.5 text-xs"
                />
              </div>
            </div>
          </div>

          <div className="sm:col-span-2 lg:col-span-3">
            <span className="mb-1 flex h-4 items-center text-xs font-semibold text-slate-700">
              Ticket price range (₹)
            </span>
            <div className="grid grid-cols-2 gap-2">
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
                  className="input-field h-9 px-2.5 py-1.5 text-sm"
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
                  className="input-field h-9 px-2.5 py-1.5 text-sm"
                />
              </div>
            </div>
          </div>
        </div>

        <div className="mt-3.5 border-t border-slate-100 pt-3.5">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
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
              className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 ${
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
              const CatIcon = cat.icon
              return (
                <button
                  key={cat.value}
                  type="button"
                  aria-pressed={active}
                  onClick={() => toggleCategory(cat.value)}
                  className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 ${
                    active
                      ? 'bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-sm shadow-indigo-600/20'
                      : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                  }`}
                >
                  {active ? (
                    <Check className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : (
                    <CatIcon className="h-3.5 w-3.5 text-indigo-600" aria-hidden="true" />
                  )}
                  {cat.label}
                </button>
              )
            })}
          </div>
        </div>
      </section>

      {loading ? (
        <div
          role="status"
          aria-busy="true"
          className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3"
          aria-label="Loading events"
        >
          {[1, 2, 3].map((n) => (
            <div key={n} className="surface-card h-64 animate-pulse bg-slate-100" />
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
