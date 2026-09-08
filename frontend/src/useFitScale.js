import { useLayoutEffect } from 'react'

/**
 * 고정 px로 짜인 화면을 좁은 해상도에서도 레이아웃 변경 없이 통째로 축소한다.
 * 계산한 배율을 --ui-scale 로 내려주면 CSS 쪽에서 zoom 으로 받아 쓴다.
 *
 * @param designWidth 이 폭 이상에서는 원본 크기(배율 1)로 보여준다
 * @param minScale    이보다 더 줄이지 않는다 (글자가 못 읽을 정도로 작아지는 것을 막는다)
 */
export default function useFitScale(designWidth, minScale = 0.6) {
  useLayoutEffect(() => {
    const root = document.documentElement

    const apply = () => {
      // clientWidth 는 세로 스크롤바 폭을 뺀 실제 배치 가능 폭이다
      const raw = root.clientWidth / designWidth
      const scale = Math.round(Math.min(1, Math.max(minScale, raw)) * 1000) / 1000

      root.style.setProperty('--ui-scale', String(scale))
      // zoom 안에서는 px 값도 같이 축소되므로 뷰포트 높이를 미리 나눠 둔다
      root.style.setProperty('--ui-viewport-h', `${window.innerHeight / scale}px`)
    }

    apply()
    window.addEventListener('resize', apply)
    return () => {
      window.removeEventListener('resize', apply)
      root.style.removeProperty('--ui-scale')
      root.style.removeProperty('--ui-viewport-h')
    }
  }, [designWidth, minScale])
}
