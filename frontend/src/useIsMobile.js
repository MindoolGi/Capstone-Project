import { useEffect, useState } from 'react'

// 이 폭 이하면 모바일 레이아웃(하단 탭바)으로 바꾼다. PC에서도 창을 이만큼 줄이면 똑같이 전환된다.
// CSS 쪽 @media (max-width: 768px)와 숫자를 맞춰둘 것.
export const MOBILE_QUERY = '(max-width: 768px)'

export default function useIsMobile() {
  const [isMobile, setIsMobile] = useState(() => window.matchMedia(MOBILE_QUERY).matches)

  useEffect(() => {
    const mql = window.matchMedia(MOBILE_QUERY)
    const onChange = () => setIsMobile(mql.matches)
    onChange()
    mql.addEventListener('change', onChange)
    return () => mql.removeEventListener('change', onChange)
  }, [])

  return isMobile
}
