// ndjsonStream.js 단위테스트 — 스트리밍 응답을 줄 단위 이벤트로 읽는 함수.
// 실제 서버 대신 가짜 fetch가 정해둔 조각을 흘려보낸다(조각이 줄 중간에서 끊겨도 되는지 등).
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('./supabaseClient', () => ({
  supabase: { auth: { getSession: async () => ({ data: { session: { access_token: 'token' } } }) } },
}))

const { postNdjson } = await import('./ndjsonStream')

function fakeFetch(chunks, { ok = true, status = 200, json } = {}) {
  const encoder = new TextEncoder()
  let i = 0
  return vi.fn(async () => ({
    ok,
    status,
    json: async () => json,
    body: {
      getReader: () => ({
        read: async () => (i < chunks.length ? { value: encoder.encode(chunks[i++]), done: false } : { done: true }),
      }),
    },
  }))
}

afterEach(() => vi.unstubAllGlobals())

describe('postNdjson', () => {
  it('줄 중간에서 끊긴 조각도 줄 단위 이벤트로 읽는다', async () => {
    vi.stubGlobal('fetch', fakeFetch(['{"type":"steps","n":1}\n{"type":"te', 'xt","delta":"안녕"}\n', '{"type":"done"}']))
    const events = []
    await postNdjson('/api/x', { a: 1 }, (e) => events.push(e))
    expect(events.map((e) => e.type)).toEqual(['steps', 'text', 'done'])
    expect(events[1].delta).toBe('안녕')
  })

  it('로그인 토큰과 요청 본문을 보낸다', async () => {
    const fetchMock = fakeFetch(['{"type":"done"}\n'])
    vi.stubGlobal('fetch', fetchMock)
    await postNdjson('/api/x', { job_id: 3 }, () => {})
    const [, options] = fetchMock.mock.calls[0]
    expect(options.headers.Authorization).toBe('Bearer token')
    expect(JSON.parse(options.body)).toEqual({ job_id: 3 })
  })

  it('error 이벤트를 받으면 그 메시지로 실패한다', async () => {
    vi.stubGlobal('fetch', fakeFetch(['{"type":"steps"}\n{"type":"error","detail":"로드맵 생성에 실패했어요."}\n']))
    await expect(postNdjson('/api/x', {}, () => {})).rejects.toThrow('로드맵 생성에 실패했어요.')
  })

  it('done 없이 끊기면 실패한다', async () => {
    vi.stubGlobal('fetch', fakeFetch(['{"type":"steps"}\n']))
    await expect(postNdjson('/api/x', {}, () => {})).rejects.toThrow('중간에 끊겼어요')
  })

  it('사용량 한도 error 이벤트면 팝업 이벤트를 보내고 실패한다', async () => {
    const target = new EventTarget()
    vi.stubGlobal('window', target)
    const received = []
    target.addEventListener('ai-quota-exceeded', (e) => received.push(e.detail))
    const quota = { kind: 'daily', retryAt: '2026-11-04T08:00:00+00:00' }
    vi.stubGlobal('fetch', fakeFetch([JSON.stringify({ type: 'error', detail: '오늘 AI 사용량을 다 썼어요.', quota }) + '\n']))
    await expect(postNdjson('/api/x', {}, () => {})).rejects.toThrow('오늘 AI 사용량을 다 썼어요.')
    expect(received).toEqual([quota])
  })

  it('스트림 시작 전 429도 팝업 이벤트를 보낸다', async () => {
    const target = new EventTarget()
    vi.stubGlobal('window', target)
    const received = []
    target.addEventListener('ai-quota-exceeded', (e) => received.push(e.detail))
    const quota = { kind: 'minute', retryAt: '2026-11-03T11:00:37+00:00' }
    vi.stubGlobal('fetch', fakeFetch([], { ok: false, status: 429, json: { detail: 'AI 요청이 몰려서 잠깐 쉬어야 해요.', quota } }))
    await expect(postNdjson('/api/x', {}, () => {})).rejects.toThrow('잠깐 쉬어야 해요')
    expect(received).toEqual([quota])
  })

  it('스트림 시작 전 HTTP 에러는 서버가 준 detail로 실패한다', async () => {
    vi.stubGlobal('fetch', fakeFetch([], { ok: false, status: 401, json: { detail: '로그인이 필요해요.' } }))
    await expect(postNdjson('/api/x', {}, () => {})).rejects.toThrow('로그인이 필요해요.')
  })
})
