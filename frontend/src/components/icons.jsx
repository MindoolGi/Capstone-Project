// Login/Signup 등 인증 화면에서 공용으로 쓰는 아이콘 모음.

export function ArrowIcon() {
  return (
    <svg width="30" height="30" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M4 12h14M13 6l6 6-6 6"
        stroke="currentColor"
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export function EyeOffIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M3 10c2.5 3.2 5.6 4.8 9 4.8S18.5 13.2 21 10M6 13.6 4.4 16.2M18 13.6l1.6 2.6M10.2 15.3 9.6 18.3M13.8 15.3l.6 3"
        stroke="#8a8f98"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
    </svg>
  )
}

export function EyeIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"
        stroke="#8a8f98"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
      <circle cx="12" cy="12" r="3" stroke="#8a8f98" strokeWidth="1.6" />
    </svg>
  )
}

export function ResumeIcon(props) {
  return (
    <svg
      width={54}
      height={54}
      viewBox="0 0 48 48"
      fill="none"
      stroke="currentColor"
      strokeWidth={2.2}
      strokeLinecap="round"
      strokeLinejoin="round"
      className="mypage-icon"
      aria-hidden="true"
      {...props}
    >
      <path d="M9 6h20l10 10v18" />
      <path d="M39 40v2H9V6" />
      <path d="M28 6v11h11" />
      <circle cx="19" cy="21" r="4" />
      <path d="M13 31c1.4-2.8 3.5-4.2 6-4.2s4.6 1.4 6 4.2" />
      <path d="m32 28 8 8-2.5 6-6-2.5-8-8" />
    </svg>
  )
}

export function CalendarIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="3.5" y="5" width="17" height="15" rx="2.5" stroke="currentColor" strokeWidth="1.6" />
      <path d="M3.5 9.5h17" stroke="currentColor" strokeWidth="1.6" />
      <path d="M8 3v3.5M16 3v3.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  )
}
