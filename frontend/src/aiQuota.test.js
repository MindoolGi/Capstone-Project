// aiQuota.js 단위테스트 — Gemini 사용량 한도 팝업에 쓰는 "다시 쓸 수 있는 시각" 문구와 알림 이벤트.
// 시각은 로컬 시간으로 만들어서 테스트를 돌리는 컴퓨터의 시간대와 상관없이 같은 결과가 나오게 한다.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AI_QUOTA_EXCEEDED, reportQuota, retryText } from './aiQuota'

const now = new Date(2026, 10, 3, 20, 0, 0) // 11/3 오후 8시
const at = (...args) => new Date(...args).toISOString()

afterEach(() => vi.unstubAllGlobals())

describe('retryText', () => {
  it('분당 한도는 남은 초를 보여준다', () => {
    expect(retryText({ kind: 'minute', retryAt: at(2026, 10, 3, 20, 0, 37) }, now)).toBe('약 37초 뒤')
  })

  it('1분이 넘으면 분으로 올려서 보여준다', () => {
    expect(retryText({ kind: 'minute', retryAt: at(2026, 10, 3, 20, 1, 30) }, now)).toBe('약 2분 뒤')
  })

  it('이미 지난 시각이어도 0초가 아니라 1초로', () => {
    expect(retryText({ kind: 'minute', retryAt: at(2026, 10, 3, 19, 59, 0) }, now)).toBe('약 1초 뒤')
  })

  it('하루 한도는 오늘/내일과 오전·오후 시각으로', () => {
    expect(retryText({ kind: 'daily', retryAt: at(2026, 10, 4, 17, 0) }, now)).toBe('내일 오후 5시')
    expect(retryText({ kind: 'daily', retryAt: at(2026, 10, 3, 23, 30) }, now)).toBe('오늘 오후 11시 30분')
    expect(retryText({ kind: 'daily', retryAt: at(2026, 10, 4, 0, 0) }, now)).toBe('내일 오전 12시')
  })

  it('이틀 이상 뒤면 날짜로', () => {
    expect(retryText({ kind: 'daily', retryAt: at(2026, 10, 6, 9, 0) }, now)).toBe('11월 6일 오전 9시')
  })
})

describe('reportQuota', () => {
  it('한도 정보가 있으면 팝업 이벤트를 보낸다', () => {
    const target = new EventTarget()
    vi.stubGlobal('window', target)
    const received = []
    target.addEventListener(AI_QUOTA_EXCEEDED, (e) => received.push(e.detail))
    reportQuota({ kind: 'daily', retryAt: at(2026, 10, 4, 17, 0) })
    expect(received).toHaveLength(1)
    expect(received[0].kind).toBe('daily')
  })

  it('한도 정보가 없으면(일반 오류) 아무것도 안 보낸다', () => {
    const target = new EventTarget()
    vi.stubGlobal('window', target)
    const received = []
    target.addEventListener(AI_QUOTA_EXCEEDED, (e) => received.push(e.detail))
    reportQuota(undefined)
    reportQuota({ kind: 'daily' })
    expect(received).toHaveLength(0)
  })
})
