const THUMBNAIL_VARIANTS = {
  concert: {
    bg: 'from-violet-950 via-purple-800 to-fuchsia-600',
    renderScene: () => (
      <>
        <polygon points="18,0 44,0 58,72 2,72" fill="#E879F9" fillOpacity="0.22" />
        <polygon points="48,0 74,0 78,72 24,72" fill="#A78BFA" fillOpacity="0.24" />
        <circle cx="40" cy="24" r="14" fill="#F0ABFC" fillOpacity="0.35" />
        <rect x="26" y="20" width="28" height="4" rx="2" fill="#FFFFFF" fillOpacity="0.85" />
        <path
          d="M0 72V58C8 54 14 60 22 57C30 53 36 59 44 55C52 51 60 58 68 55C73 53 77 56 80 58V72H0Z"
          fill="#1E1B4B"
          fillOpacity="0.82"
        />
      </>
    ),
  },
  conference: {
    bg: 'from-sky-950 via-blue-800 to-indigo-600',
    renderScene: () => (
      <>
        <rect x="14" y="10" width="52" height="32" rx="4" fill="#38BDF8" fillOpacity="0.35" stroke="#BAE6FD" strokeOpacity="0.7" strokeWidth="1.5" />
        <circle cx="28" cy="26" r="6" fill="#E0F2FE" fillOpacity="0.75" />
        <rect x="38" y="21" width="20" height="3" rx="1.5" fill="#FFFFFF" fillOpacity="0.85" />
        <rect x="38" y="27" width="14" height="2.5" rx="1.2" fill="#BAE6FD" fillOpacity="0.75" />
        <rect x="36" y="45" width="8" height="14" rx="2" fill="#0F172A" fillOpacity="0.85" />
        <circle cx="40" cy="41" r="3.5" fill="#F8FAFC" />
        <path
          d="M0 72V61C12 58 24 62 40 59C56 56 68 61 80 59V72H0Z"
          fill="#0F172A"
          fillOpacity="0.82"
        />
      </>
    ),
  },
  sports: {
    bg: 'from-emerald-950 via-teal-800 to-emerald-600',
    renderScene: () => (
      <>
        <polygon points="10,12 24,12 42,68 0,68" fill="#FEF08A" fillOpacity="0.22" />
        <polygon points="56,12 70,12 80,68 38,68" fill="#FEF08A" fillOpacity="0.22" />
        <circle cx="16" cy="14" r="3" fill="#FEF9C3" />
        <circle cx="64" cy="14" r="3" fill="#FEF9C3" />
        <ellipse cx="40" cy="56" rx="34" ry="12" fill="#16A34A" stroke="#BBF7D0" strokeOpacity="0.75" strokeWidth="1.5" />
        <ellipse cx="40" cy="56" rx="12" ry="5" fill="none" stroke="#DCFCE7" strokeOpacity="0.7" strokeWidth="1.2" />
        <line x1="40" y1="44" x2="40" y2="68" stroke="#DCFCE7" strokeOpacity="0.65" strokeWidth="1.2" />
      </>
    ),
  },
  theatre: {
    bg: 'from-rose-950 via-fuchsia-900 to-purple-700',
    renderScene: () => (
      <>
        <ellipse cx="40" cy="48" rx="24" ry="20" fill="#FDE047" fillOpacity="0.22" />
        <path d="M0 0H24C20 24 14 48 0 64V0Z" fill="#9F1239" fillOpacity="0.9" />
        <path d="M80 0H56C60 24 66 48 80 64V0Z" fill="#9F1239" fillOpacity="0.9" />
        <circle cx="40" cy="36" r="10" fill="#FDE68A" fillOpacity="0.35" />
        <rect x="8" y="60" width="64" height="12" rx="2" fill="#3B0764" fillOpacity="0.85" />
      </>
    ),
  },
}

export function EventThumbnail({ category }) {
  const variant = THUMBNAIL_VARIANTS[category] || THUMBNAIL_VARIANTS.concert

  return (
    <div
      data-testid="event-thumbnail"
      aria-hidden="true"
      className={`relative h-20 w-20 shrink-0 overflow-hidden rounded-xl bg-gradient-to-br ${variant.bg} shadow-xs ring-1 ring-black/10`}
    >
      <svg viewBox="0 0 80 72" preserveAspectRatio="none" className="h-full w-full">
        {variant.renderScene()}
      </svg>
    </div>
  )
}
