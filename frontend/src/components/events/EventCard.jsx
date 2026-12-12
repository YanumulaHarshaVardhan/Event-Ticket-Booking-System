import {
  ArrowRight,
  Calendar,
  Clock,
  Drama,
  MapPin,
  Mic,
  Music,
  Ticket,
  Trophy,
} from 'lucide-react'
import {
  CATEGORY_CONFIG,
  formatCurrency,
  formatEventDate,
  formatEventTime,
  isEventStarted,
} from '../../utils/formatters'
import { EventThumbnail } from './EventThumbnail'

const CATEGORY_ICONS = {
  concert: Music,
  conference: Mic,
  sports: Trophy,
  theatre: Drama,
}

export function EventCard({ event, onBook }) {
  const categoryMeta = CATEGORY_CONFIG[event.category] || CATEGORY_CONFIG.concert
  const CategoryIcon = CATEGORY_ICONS[event.category] || Ticket
  const started = isEventStarted(event.event_datetime)
  const soldOut = event.available_seats <= 0
  const limited = !soldOut && event.available_seats <= 10
  const bookDisabled = soldOut || started

  let statusBadge = (
    <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700 ring-1 ring-emerald-200">
      <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" aria-hidden="true" />
      Available
    </span>
  )
  if (soldOut) {
    statusBadge = (
      <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-red-50 px-2.5 py-0.5 text-[11px] font-semibold text-red-700 ring-1 ring-red-200">
        <span className="h-1.5 w-1.5 rounded-full bg-red-500" aria-hidden="true" />
        Sold out
      </span>
    )
  } else if (started) {
    statusBadge = (
      <span className="inline-flex shrink-0 items-center whitespace-nowrap rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600 ring-1 ring-slate-200">
        Started
      </span>
    )
  } else if (limited) {
    statusBadge = (
      <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800 ring-1 ring-amber-200">
        <span className="h-1.5 w-1.5 rounded-full bg-amber-500" aria-hidden="true" />
        Limited availability
      </span>
    )
  }

  return (
    <article className="surface-card group flex h-full flex-col overflow-hidden transition-shadow duration-150 hover:shadow-lg hover:shadow-indigo-950/8">
      <div
        className={`relative flex items-center justify-between overflow-hidden bg-gradient-to-r ${categoryMeta.bannerClass} px-4 py-3 text-white`}
      >
        <div
          className="pointer-events-none absolute -right-4 -top-6 h-20 w-20 rounded-full bg-white/10 blur-xs"
          aria-hidden="true"
        />
        <span className="relative inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider">
          <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-white/20 backdrop-blur-xs">
            <CategoryIcon className="h-3.5 w-3.5" aria-hidden="true" />
          </span>
          {categoryMeta.label}
        </span>
        <span className="relative rounded-lg bg-black/20 px-2.5 py-0.5 font-mono text-[11px] font-semibold tracking-wide backdrop-blur-xs">
          {event.event_code}
        </span>
      </div>

      <div className="flex flex-1 flex-col p-4 sm:p-5">
        <div className="flex items-start gap-3">
          <EventThumbnail category={event.category} />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-start justify-between gap-1.5">
              <h3 className="line-clamp-2 min-h-[2.75rem] text-base font-bold leading-snug text-slate-900 transition-colors group-hover:text-indigo-700">
                {event.name}
              </h3>
              {statusBadge}
            </div>
            <div className="mt-1.5 flex items-center gap-1.5 text-xs text-slate-600">
              <MapPin className="h-3.5 w-3.5 shrink-0 text-indigo-400" aria-hidden="true" />
              <span className="truncate font-medium text-slate-700">{event.venue}</span>
            </div>
          </div>
        </div>

        <dl className="mt-3.5 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-sm text-slate-600">
          <div className="flex items-center gap-2">
            <Calendar className="h-4 w-4 shrink-0 text-indigo-400" aria-hidden="true" />
            <dd>{formatEventDate(event.event_datetime)}</dd>
          </div>
          <div className="flex items-center gap-1.5">
            <Clock className="h-4 w-4 shrink-0 text-indigo-400" aria-hidden="true" />
            <dd>{formatEventTime(event.event_datetime)}</dd>
          </div>
        </dl>

        <div className="mt-auto pt-4">
          <div className="flex items-end justify-between border-t border-slate-100 pt-3.5">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Ticket price
            </p>
            <p className="text-2xl font-extrabold tracking-tight text-slate-900">
              {formatCurrency(event.ticket_price)}
            </p>
            <p
              className={`mt-0.5 text-xs font-medium ${
                soldOut ? 'text-red-600' : limited ? 'text-amber-700' : 'text-slate-500'
              }`}
            >
              {event.available_seats} {event.available_seats === 1 ? 'seat' : 'seats'} left
            </p>
          </div>

          <button
            type="button"
            disabled={bookDisabled}
            onClick={() => onBook(event)}
            className="btn-primary gap-1.5 px-5"
          >
            {soldOut ? 'Sold Out' : started ? 'Ended' : 'Book'}
            {!bookDisabled && <ArrowRight className="h-4 w-4" aria-hidden="true" />}
          </button>
        </div>
        </div>
      </div>
    </article>
  )
}
