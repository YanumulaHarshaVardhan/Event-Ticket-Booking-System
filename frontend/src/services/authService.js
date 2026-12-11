import { apiRequest } from './apiClient'

export function registerCustomer({ name, email, password }) {
  return apiRequest('/api/auth/register', {
    method: 'POST',
    body: { name, email, password },
    skipUnauthorizedRedirect: true,
  })
}

export function loginUser({ email, password }) {
  return apiRequest('/api/auth/login', {
    method: 'POST',
    body: { email, password },
    skipUnauthorizedRedirect: true,
  })
}

export function fetchCurrentUser(token) {
  return apiRequest('/api/auth/me', {
    method: 'GET',
    token,
  })
}
