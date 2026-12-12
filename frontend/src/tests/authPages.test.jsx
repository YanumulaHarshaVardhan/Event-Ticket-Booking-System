import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { AppRoutes } from '../App'
import { AuthProvider } from '../context/AuthContext'

function renderWithRouter(initialEntries = ['/login']) {
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('Authentication pages and route protection', () => {
  beforeEach(() => {
    sessionStorage.clear()
    vi.restoreAllMocks()
  })

  it('validates registration fields and omits confirmPassword when calling /api/auth/register', async () => {
    const user = userEvent.setup()
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 201,
      headers: new Headers({ 'content-type': 'application/json' }),
      json: async () => ({
        id: 'u1',
        name: 'Aarav Sharma',
        email: 'aarav@example.com',
        role: 'CUSTOMER',
      }),
    })
    globalThis.fetch = fetchMock

    renderWithRouter(['/register'])

    await user.click(screen.getByRole('button', { name: /create account/i }))
    expect(screen.getByRole('alert')).toHaveTextContent(/full name is required/i)

    await user.type(screen.getByLabelText(/full name/i), 'Aarav Sharma')
    await user.type(screen.getByLabelText(/email address/i), 'aarav@example.com')
    await user.type(screen.getByLabelText(/^password$/i), 'StrongPass123!')
    await user.type(screen.getByLabelText(/confirm password/i), 'Mismatch123!')
    await user.click(screen.getByRole('button', { name: /create account/i }))
    expect(screen.getByRole('alert')).toHaveTextContent(/passwords do not match/i)

    await user.clear(screen.getByLabelText(/confirm password/i))
    await user.type(screen.getByLabelText(/confirm password/i), 'StrongPass123!')
    await user.click(screen.getByRole('button', { name: /create account/i }))

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1))
    const [, init] = fetchMock.mock.calls[0]
    const sentBody = JSON.parse(init.body)
    expect(sentBody).toEqual({
      name: 'Aarav Sharma',
      email: 'aarav@example.com',
      password: 'StrongPass123!',
    })
    expect(sentBody.confirmPassword).toBeUndefined()
    expect(await screen.findByText(/account created successfully/i)).toBeInTheDocument()
  })

  it('shows invalid credentials feedback on login failure and signs in valid customer', async () => {
    const user = userEvent.setup()
    globalThis.fetch = vi.fn().mockImplementation(async (url) => {
      if (url.endsWith('/api/auth/login')) {
        return {
          ok: false,
          status: 401,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => ({ detail: 'Invalid email or password' }),
        }
      }
      return {
        ok: true,
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: async () => [],
      }
    })

    renderWithRouter(['/login'])
    expect(screen.getByText(/book & manage events easily/i)).toBeInTheDocument()
    await user.type(screen.getByLabelText(/email address/i), 'cust@example.com')
    await user.type(screen.getByLabelText(/^password$/i), 'WrongPass123!')
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password')

    globalThis.fetch = vi.fn().mockImplementation(async (url) => {
      if (url.endsWith('/api/auth/login')) {
        return {
          ok: true,
          status: 200,
          headers: new Headers({ 'content-type': 'application/json' }),
          json: async () => ({ access_token: 'jwt-abc', token_type: 'bearer' }),
        }
      }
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
      return {
        ok: true,
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: async () => [],
      }
    })

    await user.click(screen.getByRole('button', { name: /sign in/i }))
    expect(
      await screen.findByRole('heading', { name: /discover & book unforgettable events/i }),
    ).toBeInTheDocument()
  })

  it('redirects unauthenticated users to login and blocks customers from /admin', async () => {
    renderWithRouter(['/events'])
    expect(await screen.findByText(/sign in to eventora/i)).toBeInTheDocument()

    sessionStorage.setItem('eventora_access_token', 'cust-token')
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: new Headers({ 'content-type': 'application/json' }),
      json: async () => ({
        id: 'u1',
        name: 'Normal Customer',
        email: 'cust@example.com',
        role: 'CUSTOMER',
      }),
    })

    renderWithRouter(['/admin'])
    expect(await screen.findByText(/access restricted/i)).toBeInTheDocument()
  })

  it('clears expired token on 401 response and displays session-expired notice', async () => {
    sessionStorage.setItem('eventora_access_token', 'expired-token')
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 401,
      headers: new Headers({ 'content-type': 'application/json' }),
      json: async () => ({ detail: 'Could not validate credentials' }),
    })

    renderWithRouter(['/events'])
    expect(await screen.findByText(/your session has expired/i)).toBeInTheDocument()
    expect(sessionStorage.getItem('eventora_access_token')).toBeNull()
  })
})
