import { Edit3, Plus, PlusCircle, Search, Trash2 } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { AddSeatsModal } from '../components/admin/AddSeatsModal'
import { DeleteEventDialog } from '../components/admin/DeleteEventDialog'
import { EventFormModal } from '../components/admin/EventFormModal'
import { useAuth } from '../hooks/useAuth'
import {
  addEventSeats,
  createEvent,
  deleteEvent,
  listUpcomingEvents,
  updateEvent,
} from '../services/eventsService'
import { CATEGORY_CONFIG, formatCurrency, formatDateTimeFull } from '../utils/formatters'

export function AdminDashboard() {
  const { token } = useAuth()
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const [searchQuery, setSearchQuery] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')

  const [formOpen, setFormOpen] = useState(false)
  const [editingEvent, setEditingEvent] = useState(null)
  const [formSubmitting, setFormSubmitting] = useState(false)
  const [formError, setFormError] = useState('')

  const [seatsEvent, setSeatsEvent] = useState(null)
  const [seatsSubmitting, setSeatsSubmitting] = useState(false)
  const [seatsError, setSeatsError] = useState('')

  const [deleteTarget, setDeleteTarget] = useState(null)
  const [deleteSubmitting, setDeleteSubmitting] = useState(false)
  const [deleteError, setDeleteError] = useState('')

  const loadEvents = useCallback(async () => {
    if (!token) return
    setLoading(true)
    setError('')
    try {
      const data = await listUpcomingEvents(token)
      setEvents(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.message || 'Unable to load events.')
    } finally {
      setLoading(false)
    }
  }, [token])

  useEffect(() => {
    if (!token) return undefined
    let active = true
    listUpcomingEvents(token)
      .then((data) => {
        if (active) {
          setEvents(Array.isArray(data) ? data : [])
          setError('')
        }
      })
      .catch((err) => {
        if (active) {
          setError(err.message || 'Unable to load events.')
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false)
        }
      })
    return () => {
      active = false
    }
  }, [token])

  const filteredEvents = useMemo(() => {
    return events.filter((event) => {
      const q = searchQuery.trim().toLowerCase()
      const matchesText =
        !q ||
        event.name.toLowerCase().includes(q) ||
        event.venue.toLowerCase().includes(q) ||
        event.event_code.toLowerCase().includes(q)
      const matchesCat = !categoryFilter || event.category === categoryFilter
      return matchesText && matchesCat
    })
  }, [events, searchQuery, categoryFilter])

  const summary = useMemo(() => {
    const soldOutCount = events.filter((e) => e.available_seats === 0).length
    const totalSeats = events.reduce((acc, e) => acc + Number(e.available_seats || 0), 0)
    return {
      upcomingCount: events.length,
      soldOutCount,
      totalSeats,
    }
  }, [events])

  const handleSaveEvent = async (payload) => {
    setFormSubmitting(true)
    setFormError('')
    try {
      if (editingEvent) {
        await updateEvent(token, editingEvent.id, payload)
        setNotice(`Updated "${payload.name}" (${payload.event_code}).`)
      } else {
        await createEvent(token, payload)
        setNotice(`Created "${payload.name}" (${payload.event_code}).`)
      }
      setFormOpen(false)
      setEditingEvent(null)
      await loadEvents()
    } catch (err) {
      setFormError(err.message || 'Failed to save event.')
    } finally {
      setFormSubmitting(false)
    }
  }

  const handleAddSeats = async (eventId, seats) => {
    setSeatsSubmitting(true)
    setSeatsError('')
    try {
      const updated = await addEventSeats(token, eventId, seats)
      setNotice(`Added ${seats} seats to "${updated.name}".`)
      setSeatsEvent(null)
      await loadEvents()
    } catch (err) {
      setSeatsError(err.message || 'Failed to add seats.')
    } finally {
      setSeatsSubmitting(false)
    }
  }

  const handleDeleteEvent = async (eventId) => {
    setDeleteSubmitting(true)
    setDeleteError('')
    try {
      await deleteEvent(token, eventId)
      setNotice('Event removed from upcoming listings.')
      setDeleteTarget(null)
      await loadEvents()
    } catch (err) {
      setDeleteError(err.message || 'Failed to delete event.')
    } finally {
      setDeleteSubmitting(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">Admin Event Management</h1>
          <p className="mt-1 text-sm text-slate-600">
            Create upcoming events, update details, manage seat inventory, or remove events.
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            setEditingEvent(null)
            setFormError('')
            setFormOpen(true)
          }}
          className="btn-primary gap-2"
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          Add Event
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="surface-card p-5">
          <p className="text-xs font-medium text-slate-500">Upcoming Events Loaded</p>
          <p className="mt-1 text-2xl font-bold text-slate-900">{summary.upcomingCount}</p>
        </div>
        <div className="surface-card p-5">
          <p className="text-xs font-medium text-slate-500">Available Seats (Upcoming)</p>
          <p className="mt-1 text-2xl font-bold text-indigo-600">{summary.totalSeats}</p>
        </div>
        <div className="surface-card p-5">
          <p className="text-xs font-medium text-slate-500">Sold-Out Upcoming Events</p>
          <p className="mt-1 text-2xl font-bold text-amber-600">{summary.soldOutCount}</p>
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

      <div className="surface-card p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1">
            <label htmlFor="admin-search" className="sr-only">
              Search events
            </label>
            <Search
              className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400"
              aria-hidden="true"
            />
            <input
              id="admin-search"
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter by code, name, or venue..."
              className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="admin-category-filter" className="sr-only">
              Category filter
            </label>
            <select
              id="admin-category-filter"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none sm:w-48"
            >
              <option value="">All Categories</option>
              <option value="concert">Concert</option>
              <option value="conference">Conference</option>
              <option value="sports">Sports</option>
              <option value="theatre">Theatre</option>
            </select>
          </div>
        </div>

        {loading ? (
          <div className="mt-6 h-40 animate-pulse rounded-xl bg-slate-100" />
        ) : error ? (
          <div role="alert" className="mt-6 rounded-xl bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        ) : filteredEvents.length === 0 ? (
          <p className="mt-6 py-8 text-center text-sm text-slate-500">
            No upcoming events match the current filter.
          </p>
        ) : (
          <div className="mt-5 overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead>
                <tr className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <th className="py-3 pr-4">Event</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Date &amp; Time</th>
                  <th className="px-4 py-3">Price</th>
                  <th className="px-4 py-3">Seats</th>
                  <th className="py-3 pl-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredEvents.map((event) => {
                  const cat = CATEGORY_CONFIG[event.category] || CATEGORY_CONFIG.concert
                  return (
                    <tr key={event.id} className="hover:bg-slate-50/70">
                      <td className="py-3.5 pr-4">
                        <p className="font-semibold text-slate-900">{event.name}</p>
                        <p className="text-xs text-slate-500">
                          <span className="font-mono">{event.event_code}</span> · {event.venue}
                        </p>
                      </td>
                      <td className="px-4 py-3.5">
                        <span
                          className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cat.badgeClass}`}
                        >
                          {cat.label}
                        </span>
                      </td>
                      <td className="px-4 py-3.5 text-slate-600">
                        {formatDateTimeFull(event.event_datetime)}
                      </td>
                      <td className="px-4 py-3.5 font-medium text-slate-900">
                        {formatCurrency(event.ticket_price)}
                      </td>
                      <td className="px-4 py-3.5">
                        <span
                          className={`font-semibold ${
                            event.available_seats === 0 ? 'text-red-600' : 'text-slate-900'
                          }`}
                        >
                          {event.available_seats}
                        </span>
                      </td>
                      <td className="py-3.5 pl-4 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => {
                              setSeatsError('')
                              setSeatsEvent(event)
                            }}
                            aria-label={`Add seats to ${event.name}`}
                            className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
                          >
                            <PlusCircle className="h-3.5 w-3.5" aria-hidden="true" />
                            Seats
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setFormError('')
                              setEditingEvent(event)
                              setFormOpen(true)
                            }}
                            aria-label={`Edit ${event.name}`}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                          >
                            <Edit3 className="h-3.5 w-3.5" aria-hidden="true" />
                            Edit
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setDeleteError('')
                              setDeleteTarget(event)
                            }}
                            aria-label={`Delete ${event.name}`}
                            className="inline-flex items-center gap-1 rounded-lg border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100"
                          >
                            <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <EventFormModal
        isOpen={formOpen}
        initialEvent={editingEvent}
        isSubmitting={formSubmitting}
        error={formError}
        onClose={() => {
          if (!formSubmitting) {
            setFormOpen(false)
            setEditingEvent(null)
          }
        }}
        onSubmit={handleSaveEvent}
      />

      <AddSeatsModal
        event={seatsEvent}
        isOpen={Boolean(seatsEvent)}
        isSubmitting={seatsSubmitting}
        error={seatsError}
        onClose={() => {
          if (!seatsSubmitting) setSeatsEvent(null)
        }}
        onConfirm={handleAddSeats}
      />

      <DeleteEventDialog
        event={deleteTarget}
        isOpen={Boolean(deleteTarget)}
        isSubmitting={deleteSubmitting}
        error={deleteError}
        onClose={() => {
          if (!deleteSubmitting) setDeleteTarget(null)
        }}
        onConfirm={handleDeleteEvent}
      />
    </div>
  )
}
