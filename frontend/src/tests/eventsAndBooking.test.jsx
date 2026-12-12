import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { AppRoutes } from '../App'
import { EventCard } from '../components/events/EventCard'
import { AuthProvider } from '../context/AuthContext'

describe('EventCard, EventsPage search/filters, and BookingModal', () => {
  beforeEach(() => {
    sessionStorage.clear()
    vi.restoreAllMocks()
  })

  it('disables Book button for sold-out and already-started events', () => {
    const future = new Date(Date.now() + 86400_000).toISOString()
    const past = new Date(Date.now() - 86400_000).toISOString()

    render(
      <div>
        <EventCard
          event={{
            id: 'e1',
            event_code: 'SOLD-1',
            name: 'Sold Out Concert',
            venue: 'Arena',
            category: 'concert',
            event_datetime: future,
            ticket_price: '999.00',
            available_seats: 0,
          }}
          onBook={() => {}}
        />
        <EventCard
          event={{
            id: 'e2',
            event_code: 'PAST-1',
            name: 'Started Match',
            venue: 'Stadium',
            category: 'sports',
            event_datetime: past,
            ticket_price: '500.00',
            available_seats: 25,
          }}
          onBook={() => {}}
        />
        <EventCard
          event={{
            id: 'e3',
            event_code: 'OPEN-1',
            name: 'Open Theatre',
            venue: 'Stage',
            category: 'theatre',
            event_datetime: future,
            ticket_price: '450.00',
            available_seats: 5,
          }}
          onBook={() => {}}
        />
      </div>,
    )

    expect(screen.getByRole('button', { name: /sold out/i })).toBeDisabled()
    expect(screen.getByRole('button', { name: /ended/i })).toBeDisabled()
    expect(screen.getByRole('button', { name: /^book$/i })).toBeEnabled()
    expect(screen.getByText(/limited availability/i)).toBeInTheDocument()
  })

  it('loads events, supports search/category filtering, and handles booking + confirmation', async () => {
    const user = userEvent.setup()
    sessionStorage.setItem('eventora_access_token', 'valid-token')
    const future = new Date(Date.now() + 5 * 86400_000).toISOString()

    const upcomingEvents = [
      {
        id: 'evt-1',
        event_code: 'EVT-001',
        name: 'Indie Rock Festival',
        venue: 'Bengaluru Arena',
        category: 'concert',
        event_datetime: future,
        ticket_price: '1000.00',
        available_seats: 8,
      },
    ]

    const fetchMock = vi.fn().mockImplementation(async (url) => {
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
      if (url.includes('/api/events/evt-1/book')) {
        return {
          ok: true,
          status: 201,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => ({
            id: 'bkg-123',
            event_id: 'evt-1',
            event_name: 'Indie Rock Festival',
            event_datetime: future,
            tickets: 2,
            total_price: '2000.00',
            status: 'CONFIRMED',
            booked_at: new Date().toISOString(),
          }),
        }
      }
      return {
        ok: true,
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: async () => upcomingEvents,
      }
    })
    globalThis.fetch = fetchMock

    render(
      <MemoryRouter initialEntries={['/events']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText('Indie Rock Festival')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /browse events/i })).toBeInTheDocument()
    expect(screen.getAllByTestId('event-thumbnail').length).toBeGreaterThan(0)
    expect(screen.getByText('Event date range')).toBeInTheDocument()
    expect(screen.getByLabelText('From date')).toBeInTheDocument()
    expect(screen.getByLabelText('To date')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /clear filters/i })).toBeDisabled()

    // Search input calls /api/events/search
    await user.type(screen.getByPlaceholderText(/search event name/i), 'Indie')
    await waitFor(() =>
      expect(fetchMock.mock.calls.some(([url]) => url.includes('/api/events/search?name=Indie'))).toBe(
        true,
      ),
    )

    // Multi-select categories: toggle Concert + Sports, then reset everything with Clear Filters
    await user.click(screen.getByRole('button', { name: 'Concert' }))
    await user.click(screen.getByRole('button', { name: 'Sports' }))
    expect(screen.getByRole('button', { name: 'Concert' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByRole('button', { name: 'Sports' })).toHaveAttribute('aria-pressed', 'true')
    await waitFor(() =>
      expect(
        fetchMock.mock.calls.some(([url]) => url.includes('category=concert%2Csports')),
      ).toBe(true),
    )
    const clearBtn = screen.getByRole('button', { name: /clear filters/i })
    expect(clearBtn).toBeEnabled()
    await user.click(clearBtn)
    expect(screen.getByPlaceholderText(/search event name/i)).toHaveValue('')
    expect(screen.getByRole('button', { name: 'All Categories' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )

    // Open booking modal, increment to 2 tickets, verify live total updates, and confirm
    await user.click(screen.getByRole('button', { name: /^book$/i }))
    await user.click(screen.getByRole('button', { name: /increase ticket quantity/i }))
    expect(screen.getByTestId('booking-total-price')).toHaveTextContent('2,000.00')

    await user.click(screen.getByRole('button', { name: /confirm booking/i }))
    expect(await screen.findByText(/your tickets are confirmed/i)).toBeInTheDocument()
    expect(screen.getByText('bkg-123')).toBeInTheDocument()
  })

  it('shows API error state with retry action when loading events fails', async () => {
    const user = userEvent.setup()
    sessionStorage.setItem('eventora_access_token', 'valid-token')
    let shouldFail = true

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
      if (shouldFail) {
        return {
          ok: false,
          status: 500,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => ({ detail: 'Server temporarily unavailable' }),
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
      <MemoryRouter initialEntries={['/events']}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByRole('alert')).toHaveTextContent('Server temporarily unavailable')
    shouldFail = false
    await user.click(screen.getByRole('button', { name: /retry/i }))
    expect(await screen.findByText(/no upcoming events match/i)).toBeInTheDocument()
  })
})
