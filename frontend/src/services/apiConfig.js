/**
 * Centralized API base URL configured via Vite environment variables.
 * Uses relative same-origin paths in production builds when VITE_API_BASE_URL
 * is unset, allowing combined single-URL hosting from FastAPI.
 */
const rawEnvUrl = import.meta.env.VITE_API_BASE_URL

export const API_BASE_URL =
  rawEnvUrl !== undefined
    ? rawEnvUrl.replace(/\/+$/, '')
    : import.meta.env.DEV
      ? 'http://localhost:8000'
      : ''
