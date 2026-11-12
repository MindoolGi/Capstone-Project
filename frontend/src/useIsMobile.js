import { useEffect, useState } from 'react'

// 화면 폭 기준(2026-11-12 — 창을 줄이면 화면 전체를 zoom으로 축소하던 useFitScale을 없애고 폭에 따라 배치를 바꾸는 방식으로).
//   MOBILE_QUERY  — 휴대폰 폭. 각 페이지 CSS의 @media (max-width: 768px)와 숫자를 맞춰둘 것(여백·글자 크기 조정).
//   COMPACT_QUERY — 이 폭 이하면 메인 화면이 3단 대신 하단 탭바 화면(.m-shell)으로 바뀐다. PC에서 창을 줄여도 같다.
//                   1024~1279px은 3단 중 오른쪽 요약만 서랍으로 빠진다(Dashboard.css의 같은 숫자).
export const MOBILE_QUERY = '(max-width: 768px)'
export const COMPACT_QUERY = '(max-width: 1023px)'

export function useMediaQuery(query) {
  const [matches, setMatches] = useState(() => window.matchMedia(query).matches)

  useEffect(() => {
    const mql = window.matchMedia(query)
    const onChange = () => setMatches(mql.matches)
    onChange()
    mql.addEventListener('change', onChange)
    return () => mql.removeEventListener('change', onChange)
  }, [query])

  return matches
}

export default function useIsMobile() {
  return useMediaQuery(MOBILE_QUERY)
}
