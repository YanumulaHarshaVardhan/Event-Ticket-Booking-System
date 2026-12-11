import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { AppRoutes } from '../App'
import { AuthProvider } from '../context/AuthContext'

describe('MyBookingsPage and AdminDashboard', () => {
  beforeEach(() => {
    sessionStorage.clear()
    vi.restoreAllMocks()
  })

  it('renders booking history and cancels a confirmed booking via confirmation dialog', async () => {
    const user = userEvent.setup()
    sessionStorage.setItem('eventora_access_token', 'cust-token')
    const future = new Date(Date.now() + 3 * 86400_000).toISOString()

    const initialBooking = {
      id: 'bkg-1',
      event_id: 'evt-1',
      event_name: 'Tech Summit',
      event_venue: 'Convention Center',
      event_datetime: future,
      tickets: 2,
      total_price: '1500.00',
      status: 'CONFIRMED',
      booked_at: new Date().toISOString(),
    }

    globalThis.fetch = vi.fn().mockImplementation(async (url) => {
      if (url.endsWith('/api/auth/me')) {
        return {
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => ({
            id: 'u1',
            name: 'Customer',
            email: 'cust@example.com',
            role: 'CUSTOMER',
          }),
        }
      }
      if (url.endsWith('/api/bookings/me')) {
        return {
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => [initialBooking],
        }
      }
      if (url.endsWith('/api/bookings/bkg-1/cancel')) {
        return {
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => ({ ...initialBooking, status: 'CANCELLED' }),
        }
      }
      return {
        ok: true,
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: async () => [],
      }
    })

    render(
      <MemoryRouter initialEntries={['/bookings']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText('Tech Summit')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /cancel booking/i }))
    expect(screen.getByText(/releases your reserved tickets/i)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: /confirm cancellation/i }))
    expect(await screen.findByText(/booking cancelled and tickets released/i)).toBeInTheDocument()
    const cancelledButtons = screen.getAllByRole('button', { name: /^cancelled$/i })
    expect(cancelledButtons.some((btn) => btn.disabled)).toBe(true)
  })

  it('allows admin to create an event, add seats, and delete with confirmation', async () => {
    const user = userEvent.setup()
    sessionStorage.setItem('eventora_access_token', 'admin-token')
    const future = new Date(Date.now() + 7 * 86400_000).toISOString()

    let eventsList = [
      {
        id: 'evt-admin-1',
        event_code: 'ADM-01',
        name: 'Symphony Gala',
        venue: 'Music Academy',
        category: 'concert',
        event_datetime: future,
        ticket_price: '1200.00',
        available_seats: 50,
      },
    ]

    const fetchMock = vi.fn().mockImplementation(async (url, init) => {
      if (url.endsWith('/api/auth/me')) {
        return {
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => ({
            id: 'a1',
            name: 'Admin User',
            email: 'admin@example.com',
            role: 'ADMIN',
          }),
        }
      }
      if (url.endsWith('/api/events') && (!init || init.method === 'GET')) {
        return {
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => eventsList,
        }
      }
      if (url.endsWith('/api/events') && init?.method === 'POST') {
        const created = { id: 'evt-new', ...JSON.parse(init.body) }
        eventsList = [...eventsList, created]
        return {
          ok: true,
          status: 201,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => created,
        }
      }
      if (url.endsWith('/add-seats')) {
        const added = JSON.parse(init.body).seats
        eventsList = eventsList.map((e) =>
          e.id === 'evt-admin-1' ? { ...e, available_seats: e.available_seats + added } : e,
        )
        return {
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => eventsList[0],
        }
      }
      if (url.includes('/api/events/evt-admin-1') && init?.method === 'DELETE') {
        eventsList = eventsList.filter((e) => e.id !== 'evt-admin-1')
        return {
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => ({ detail: 'Event deleted successfully' }),
        }
      }
      return {
        ok: true,
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: async () => ({}),
      }
    })
    globalThis.fetch = fetchMock

    render(
      <MemoryRouter initialEntries={['/admin']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText('Symphony Gala')).toBeInTheDocument()

    // Add Seats
    await user.click(screen.getByRole('button', { name: /add seats to symphony gala/i }))
    expect(screen.getByText('75')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /^add seats$/i }))
    expect(await screen.findByText(/added 25 seats/i)).toBeInTheDocument()

    // Create Event
    await user.click(screen.getByRole('button', { name: /add event/i }))
    await user.type(screen.getByLabelText(/event code/i), 'ADM-02')
    await user.type(screen.getByLabelText(/event name/i), 'Design Conf')
    await user.type(screen.getByLabelText(/venue/i), 'Tech Park')
    await user.type(screen.getByLabelText(/^date$/i), '2027-08-15')
    await user.type(screen.getByLabelText(/ticket price/i), '800')
    await user.type(screen.getByLabelText(/available seats/i), '120')
    await user.click(screen.getByRole('button', { name: /create event/i }))
    expect(await screen.findByText('Design Conf')).toBeInTheDocument()

    // Delete with confirmation
    await user.click(screen.getByRole('button', { name: /delete symphony gala/i }))
    await user.click(screen.getByRole('button', { name: /^delete event$/i }))
    await waitFor(() => expect(screen.queryByText('Symphony Gala')).not.toBeInTheDocument())
  })
})
