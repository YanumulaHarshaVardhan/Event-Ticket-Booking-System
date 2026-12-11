/**
 * Shared formatting and category presentation helpers.
 */

export const CATEGORY_CONFIG = {
  concert: {
    label: 'Concert',
    badgeClass: 'bg-indigo-100 text-indigo-800 border-indigo-200',
    bannerClass: 'from-indigo-600 to-violet-600',
  },
  conference: {
    label: 'Conference',
    badgeClass: 'bg-sky-100 text-sky-800 border-sky-200',
    bannerClass: 'from-sky-600 to-indigo-600',
  },
  sports: {
    label: 'Sports',
    badgeClass: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    bannerClass: 'from-emerald-600 to-teal-600',
  },
  theatre: {
    label: 'Theatre',
    badgeClass: 'bg-amber-100 text-amber-800 border-amber-200',
    bannerClass: 'from-violet-600 to-fuchsia-600',
  },
}

export function formatCurrency(value) {
  const numeric = Number(value ?? 0)
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number.isFinite(numeric) ? numeric : 0)
}

export function formatEventDate(isoString) {
  if (!isoString) return 'Date unavailable'
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return 'Date unavailable'
  return new Intl.DateTimeFormat('en-IN', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(date)
}

export function formatEventTime(isoString) {
  if (!isoString) return ''
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('en-IN', {
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}

export function formatDateTimeFull(isoString) {
  if (!isoString) return 'N/A'
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return 'N/A'
  return new Intl.DateTimeFormat('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export function isEventStarted(isoString) {
  if (!isoString) return true
  const eventTime = new Date(isoString).getTime()
  return Number.isNaN(eventTime) || eventTime <= Date.now()
}

export function toLocalDateAndTimeInputs(isoString) {
  if (!isoString) return { date: '', time: '' }
  const d = new Date(isoString)
  if (Number.isNaN(d.getTime())) return { date: '', time: '' }
  const pad = (n) => String(n).padStart(2, '0')
  return {
    date: `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`,
    time: `${pad(d.getHours())}:${pad(d.getMinutes())}`,
  }
}

export function localDateTimeToUtcIso(dateStr, timeStr) {
  const local = new Date(`${dateStr}T${timeStr}`)
  if (Number.isNaN(local.getTime())) {
    return null
  }
  return local.toISOString()
}
