export function AuthSplitShell({ icon, title, subtitle, children }) {
  return (
    <div className="relative flex min-h-[calc(100vh-11rem)] items-center justify-center py-4 sm:py-8">
      {/* Subtle floating ambient lavender curves behind the card */}
      <div
        className="pointer-events-none fixed inset-0 -z-10 overflow-hidden bg-gradient-to-br from-[#F7F5FF] via-[#F4F1FF] to-[#EBE5FF]"
        aria-hidden="true"
      >
        <svg
          viewBox="0 0 1440 900"
          fill="none"
          preserveAspectRatio="none"
          className="h-full w-full opacity-70"
        >
          <path
            d="M-80 650C180 540 360 760 660 660C960 560 1160 400 1520 490V940H-80V650Z"
            fill="url(#bgWave1)"
          />
          <path
            d="M-60 220C210 110 470 280 770 190C1060 100 1240 20 1520 90V0H-60V220Z"
            fill="url(#bgWave2)"
          />
          <defs>
            <linearGradient id="bgWave1" x1="0" y1="450" x2="1440" y2="900" gradientUnits="userSpaceOnUse">
              <stop stopColor="#E4DBFF" stopOpacity="0.45" />
              <stop offset="1" stopColor="#D8CCFF" stopOpacity="0.25" />
            </linearGradient>
            <linearGradient id="bgWave2" x1="0" y1="0" x2="1440" y2="260" gradientUnits="userSpaceOnUse">
              <stop stopColor="#FFFFFF" stopOpacity="0.65" />
              <stop offset="1" stopColor="#E9E2FF" stopOpacity="0.35" />
            </linearGradient>
          </defs>
        </svg>
      </div>

      <div className="mx-auto grid w-full max-w-4xl overflow-hidden rounded-3xl border border-indigo-100/90 bg-white shadow-[0_24px_64px_-16px_rgba(79,70,229,0.18)] md:grid-cols-12">
        {/* Left illustration showcase */}
        <div className="relative flex flex-col justify-between overflow-hidden bg-gradient-to-br from-[#F4F0FF] via-[#EBE5FF] to-[#DFD5FF] p-8 sm:p-10 md:col-span-5">
          <div className="relative z-10">
            <h2 className="text-2xl font-extrabold leading-tight tracking-tight text-[#1E1B4B] sm:text-[26px]">
              Book &amp; Manage Events Easily
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-600">
              Discover upcoming events, book tickets and manage your reservations — all in one
              place.
            </p>
          </div>

          {/* Vector 3D-style Calendar, Attendees, and Ticket illustration */}
          <div className="relative z-10 mt-8 flex justify-center" aria-hidden="true">
            <svg viewBox="0 0 320 230" fill="none" className="w-full max-w-[260px] drop-shadow-sm">
              <defs>
                <linearGradient id="calHeader" x1="62" y1="26" x2="236" y2="74" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#6D28D9" />
                  <stop offset="1" stopColor="#8B5CF6" />
                </linearGradient>
                <linearGradient id="ticketGrad" x1="214" y1="78" x2="294" y2="178" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#7C3AED" />
                  <stop offset="1" stopColor="#6366F1" />
                </linearGradient>
                <linearGradient id="peopleGrad" x1="36" y1="154" x2="108" y2="202" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#8B5CF6" />
                  <stop offset="1" stopColor="#6D28D9" />
                </linearGradient>
                <filter id="cardShadow" x="-15%" y="-15%" width="130%" height="135%">
                  <feDropShadow dx="0" dy="10" stdDeviation="8" floodColor="#4F46E5" floodOpacity="0.16" />
                </filter>
              </defs>

              {/* Soft glow orb */}
              <circle cx="158" cy="116" r="88" fill="#FFFFFF" fillOpacity="0.48" />

              {/* Main tilted calendar card */}
              <g transform="rotate(-5 148 110)" filter="url(#cardShadow)">
                <rect x="64" y="34" width="166" height="148" rx="20" fill="#FFFFFF" />
                <path
                  d="M64 54C64 42.9543 72.9543 34 84 34H210C221.046 34 230 42.9543 230 54V72H64V54Z"
                  fill="url(#calHeader)"
                />
                {/* Calendar rings */}
                <rect x="102" y="21" width="12" height="24" rx="6" fill="#E0E7FF" stroke="#FFFFFF" strokeWidth="2.5" />
                <rect x="180" y="21" width="12" height="24" rx="6" fill="#E0E7FF" stroke="#FFFFFF" strokeWidth="2.5" />

                {/* Calendar date tiles (4x3 grid) */}
                {[0, 1, 2].map((row) =>
                  [0, 1, 2, 3].map((col) => {
                    const x = 82 + col * 34
                    const y = 86 + row * 28
                    const isChecked = (row === 0 && col === 3) || (row === 1 && col === 3)
                    return (
                      <g key={`${row}-${col}`}>
                        <rect
                          x={x}
                          y={y}
                          width="26"
                          height="20"
                          rx="6"
                          fill={isChecked ? '#C4B5FD' : '#EEF2FF'}
                        />
                        {isChecked && (
                          <path
                            d={`M${x + 8} ${y + 10}L${x + 12} ${y + 14}L${x + 19} ${y + 6}`}
                            stroke="#5B21B6"
                            strokeWidth="2.4"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          />
                        )}
                      </g>
                    )
                  }),
                )}
              </g>

              {/* Floating left Attendees card */}
              <g transform="rotate(-6 74 176)" filter="url(#cardShadow)">
                <rect x="28" y="142" width="92" height="66" rx="16" fill="#FFFFFF" />
                <rect x="34" y="148" width="80" height="54" rx="12" fill="#F5F3FF" />
                <circle cx="74" cy="168" r="8" fill="url(#peopleGrad)" />
                <path
                  d="M60 192C60 184.268 66.268 178 74 178C81.732 178 88 184.268 88 192"
                  fill="url(#peopleGrad)"
                />
                <circle cx="52" cy="173" r="6" fill="#A78BFA" />
                <path d="M41 192C41 186.477 45.4772 182 51 182H56" stroke="#A78BFA" strokeWidth="6" strokeLinecap="round" />
                <circle cx="96" cy="173" r="6" fill="#A78BFA" />
                <path d="M92 182H97C102.523 182 107 186.477 107 192" stroke="#A78BFA" strokeWidth="6" strokeLinecap="round" />
              </g>

              {/* Floating right Event Ticket pass card */}
              <g transform="rotate(9 252 128)" filter="url(#cardShadow)">
                <rect x="210" y="76" width="82" height="106" rx="16" fill="#FFFFFF" />
                <rect x="217" y="96" width="68" height="78" rx="12" fill="url(#ticketGrad)" />
                {/* Ticket slot cutout */}
                <rect x="242" y="83" width="18" height="5" rx="2.5" fill="#DDD6FE" />
                {/* Inner ticket outline badge */}
                <rect
                  x="229"
                  y="113"
                  width="44"
                  height="30"
                  rx="7"
                  transform="rotate(-14 251 128)"
                  stroke="#FFFFFF"
                  strokeOpacity="0.92"
                  strokeWidth="2.4"
                  fill="#FFFFFF"
                  fillOpacity="0.16"
                />
                <path
                  d="M242 128L259 124M244 134L255 131"
                  stroke="#FFFFFF"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                />
                <rect x="233" y="158" width="36" height="5" rx="2.5" fill="#EDE9FE" fillOpacity="0.85" />
              </g>
            </svg>
          </div>

          {/* Decorative bottom purple waves */}
          <svg
            viewBox="0 0 400 120"
            fill="none"
            preserveAspectRatio="none"
            className="pointer-events-none absolute inset-x-0 bottom-0 h-28 w-full"
            aria-hidden="true"
          >
            <path
              d="M0 70C80 36 165 92 250 58C310 34 360 44 400 62V120H0V70Z"
              fill="#C4B5FD"
              fillOpacity="0.42"
            />
            <path
              d="M0 92C95 62 195 104 295 72C340 58 375 68 400 82V120H0V92Z"
              fill="#A78BFA"
              fillOpacity="0.34"
            />
          </svg>
        </div>

        {/* Right authentication form panel */}
        <div className="flex flex-col justify-center bg-white p-8 sm:p-11 md:col-span-7">
          <div className="mx-auto w-full max-w-sm">
            <div className="text-center">
              <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#F3F0FF] text-indigo-600 shadow-xs ring-1 ring-indigo-100">
                {icon}
              </span>
              <h1 className="mt-4 text-2xl font-extrabold tracking-tight text-slate-900">
                {title}
              </h1>
              <p className="mt-1.5 text-sm text-slate-500">{subtitle}</p>
            </div>
            {children}
          </div>
        </div>
      </div>
    </div>
  )
}
