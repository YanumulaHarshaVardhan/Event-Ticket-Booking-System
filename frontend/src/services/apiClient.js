import { API_BASE_URL } from './apiConfig'

export class ApiError extends Error {
  constructor(message, status, detail = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

let unauthorizedHandler = null

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler
}

function extractErrorMessage(payload, fallbackStatus) {
  if (!payload) {
    return `Request failed with status ${fallbackStatus}`
  }
  if (typeof payload.detail === 'string') {
    return payload.detail
  }
  if (Array.isArray(payload.detail) && payload.detail.length > 0) {
    return payload.detail
      .map((err) => {
        const loc = Array.isArray(err.loc) ? err.loc[err.loc.length - 1] : null
        return loc ? `${loc}: ${err.msg}` : err.msg
      })
      .join('; ')
  }
  return `Request failed with status ${fallbackStatus}`
}

export async function apiRequest(
  path,
  { method = 'GET', body, token, signal, skipUnauthorizedRedirect = false } = {},
) {
  const headers = {}
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal,
    })
  } catch (err) {
    if (err.name === 'AbortError') {
      throw err
    }
    throw new ApiError('Network error. Please verify the backend server is reachable.', 0)
  }

  let payload = null
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    payload = await response.json().catch(() => null)
  }

  if (!response.ok) {
    const message = extractErrorMessage(payload, response.status)
    if (response.status === 401 && !skipUnauthorizedRedirect && unauthorizedHandler) {
      unauthorizedHandler('Your session has expired. Please sign in again.')
    }
    throw new ApiError(message, response.status, payload?.detail ?? null)
  }

  return payload
}
