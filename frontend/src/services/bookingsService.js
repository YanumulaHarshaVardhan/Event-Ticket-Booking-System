import { apiRequest } from './apiClient'

export function bookEventTickets(token, eventId, tickets) {
  return apiRequest(`/api/events/${eventId}/book`, {
    method: 'POST',
    token,
    body: { tickets },
  })
}

export function listMyBookings(token, { signal } = {}) {
  return apiRequest('/api/bookings/me', {
    method: 'GET',
    token,
    signal,
  })
}

export function cancelBooking(token, bookingId) {
  return apiRequest(`/api/bookings/${bookingId}/cancel`, {
    method: 'POST',
    token,
  })
}
