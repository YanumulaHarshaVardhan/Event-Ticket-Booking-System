import { apiRequest } from './apiClient'

export function listUpcomingEvents(token, { signal } = {}) {
  return apiRequest('/api/events', {
    method: 'GET',
    token,
    signal,
  })
}

export function searchEvents(token, filters = {}, { signal } = {}) {
  const params = new URLSearchParams()
  Object.entries(filters).forEach(([key, value]) => {
    if (Array.isArray(value)) {
      const cleaned = value.map((item) => String(item).trim()).filter(Boolean)
      if (cleaned.length > 0) {
        params.set(key === 'categories' ? 'category' : key, cleaned.join(','))
      }
      return
    }
    if (value !== undefined && value !== null && String(value).trim() !== '') {
      params.set(key, String(value).trim())
    }
  })
  const query = params.toString()
  const path = query ? `/api/events/search?${query}` : '/api/events/search'
  return apiRequest(path, {
    method: 'GET',
    token,
    signal,
  })
}

export function createEvent(token, payload) {
  return apiRequest('/api/events', {
    method: 'POST',
    token,
    body: payload,
  })
}

export function updateEvent(token, eventId, payload) {
  return apiRequest(`/api/events/${eventId}`, {
    method: 'PUT',
    token,
    body: payload,
  })
}

export function deleteEvent(token, eventId) {
  return apiRequest(`/api/events/${eventId}`, {
    method: 'DELETE',
    token,
  })
}

export function addEventSeats(token, eventId, seats) {
  return apiRequest(`/api/events/${eventId}/add-seats`, {
    method: 'POST',
    token,
    body: { seats },
  })
}
