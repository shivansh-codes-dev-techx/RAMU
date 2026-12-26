export function RamuEmblemIcon({ className = 'w-9 h-9' }) {
  return (
    <svg viewBox="0 0 40 40" fill="none" className={className} aria-hidden="true">
      <rect width="40" height="40" rx="12" fill="currentColor" fillOpacity="0.16" />
      <circle cx="20" cy="14" r="5.5" fill="#FBBF24" />
      <path
        d="M20 31V18M20 25C20 21 16 19 12.5 19.5C12.5 23.5 15.5 26 20 25ZM20 22C20 18.5 24 16.5 27.5 17C27.5 21 24.5 23.5 20 22Z"
        stroke="#FFFFFF"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export function MicIcon({ className = 'w-6 h-6' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <rect x="9" y="2" width="6" height="11" rx="3" />
      <path d="M5 10v1a7 7 0 0 0 14 0v-1" />
      <line x1="12" y1="18" x2="12" y2="22" />
      <line x1="8" y1="22" x2="16" y2="22" />
    </svg>
  )
}

export function StopIcon({ className = 'w-6 h-6' }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className} aria-hidden="true">
      <rect x="6" y="6" width="12" height="12" rx="2.5" />
    </svg>
  )
}

export function CameraIcon({ className = 'w-6 h-6' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
      <circle cx="12" cy="13" r="4" />
    </svg>
  )
}

export function SendIcon({ className = 'w-6 h-6' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <line x1="22" y1="2" x2="11" y2="13" />
      <polygon points="22 2 15 22 11 13 2 9 22 2" />
    </svg>
  )
}

export function SpeakerIcon({ className = 'w-5 h-5' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
      <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
      <path d="M19.07 4.93a10 10 0 0 1 0 14.14" />
    </svg>
  )
}

export function PauseIcon({ className = 'w-4 h-4' }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className} aria-hidden="true">
      <rect x="6" y="4" width="4" height="16" rx="1" />
      <rect x="14" y="4" width="4" height="16" rx="1" />
    </svg>
  )
}

export function PlayIcon({ className = 'w-4 h-4' }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className} aria-hidden="true">
      <polygon points="6 4 20 12 6 20 6 4" />
    </svg>
  )
}

export function WeatherIcon({ className = 'w-8 h-8' }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" className={className} aria-hidden="true">
      <circle cx="12" cy="11" r="5" fill="#F59E0B" />
      <path
        d="M11 22h11.5a4.5 4.5 0 0 0 .6-8.96A6 6 0 0 0 11.4 14a4 4 0 0 0-.4 8Z"
        fill="#E0F2FE"
        stroke="#0284C7"
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
      <path d="M12 26l-1 2.5M17 26l-1 2.5M22 26l-1 2.5" stroke="#0284C7" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  )
}

export function WheatIcon({ className = 'w-8 h-8' }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d="M16 28V7" />
      <path d="M16 11c-3-1.5-4.5-4-4.5-6.5C14 5 16 7 16 11Z" fill="currentColor" fillOpacity="0.2" />
      <path d="M16 11c3-1.5 4.5-4 4.5-6.5C18 5 16 7 16 11Z" fill="currentColor" fillOpacity="0.2" />
      <path d="M16 17c-3.5-1.5-5.5-4-5.5-6.5 3 .5 5.5 2.5 5.5 6.5Z" fill="currentColor" fillOpacity="0.2" />
      <path d="M16 17c3.5-1.5 5.5-4 5.5-6.5-3 .5-5.5 2.5-5.5 6.5Z" fill="currentColor" fillOpacity="0.2" />
      <path d="M16 23c-3.5-1.5-5.5-4-5.5-6.5 3 .5 5.5 2.5 5.5 6.5Z" fill="currentColor" fillOpacity="0.2" />
      <path d="M16 23c3.5-1.5 5.5-4 5.5-6.5-3 .5-5.5 2.5-5.5 6.5Z" fill="currentColor" fillOpacity="0.2" />
    </svg>
  )
}

export function LeafAlertIcon({ className = 'w-8 h-8' }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d="M6 26C6 14 14 6 26 6c0 12-8 20-20 20Z" fill="currentColor" fillOpacity="0.14" />
      <path d="M6 26c4-4 9-8 14-12" />
      <circle cx="22" cy="22" r="5" fill="#FEF3C7" stroke="#D97706" strokeWidth="2" />
      <path d="M22 19.8v2.4M22 24.5h.01" stroke="#D97706" strokeWidth="2" />
    </svg>
  )
}

export function MandiIcon({ className = 'w-8 h-8' }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d="M16 5v22M10 27h12" />
      <path d="M6 10h20" />
      <path d="M8 10l-3 7a4 4 0 0 0 6 0l-3-7Z" fill="currentColor" fillOpacity="0.16" />
      <path d="M24 10l-3 7a4 4 0 0 0 6 0l-3-7Z" fill="currentColor" fillOpacity="0.16" />
    </svg>
  )
}

export function SoilSproutIcon({ className = 'w-8 h-8' }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d="M5 25c3-2 7-3 11-3s8 1 11 3" />
      <path d="M16 22v-9" />
      <path d="M16 15c0-4-3.5-6.5-7-6.5 0 4 3 6.5 7 6.5Z" fill="currentColor" fillOpacity="0.18" />
      <path d="M16 13c0-4 3.5-6.5 7-6.5 0 4-3 6.5-7 6.5Z" fill="currentColor" fillOpacity="0.18" />
    </svg>
  )
}

export function FarmerIcon({ className = 'w-6 h-6' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21v-1a7 7 0 0 1 16 0v1" />
    </svg>
  )
}

export function HomeIcon({ className = 'w-6 h-6' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d="M3 10.5L12 3l9 7.5" />
      <path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5" />
    </svg>
  )
}

export function ChatIcon({ className = 'w-6 h-6' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
    </svg>
  )
}

export function CloseIcon({ className = 'w-6 h-6' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <line x1="18" y1="6" x2="6" y2="18" />
      <line x1="6" y1="6" x2="18" y2="18" />
    </svg>
  )
}

export function CheckIcon({ className = 'w-5 h-5' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  )
}

export function LocationIcon({ className = 'w-5 h-5' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
      <circle cx="12" cy="10" r="3" />
    </svg>
  )
}

export function BookIcon({ className = 'w-4 h-4' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
      <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
    </svg>
  )
}
