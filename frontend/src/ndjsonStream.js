import { supabase } from './supabaseClient'
import { reportQuota } from './aiQuota.js'

// 스트리밍 API(frontend/api/roadmap.py의 /api/roadmap/stream, /api/roadmap/learning/stream) 호출용.
// 서버가 응답 본문을 "한 줄에 JSON 이벤트 하나"(NDJSON)로 흘려보내면, 줄이 완성될 때마다
// onEvent(event)를 부른다 — 답이 다 만들어질 때까지 기다리지 않고 생기는 대로 화면에 그리기 위해서
// (2026-10-24 속도 개선). 스트림이 시작된 뒤의 실패는 서버가 {"type": "error", "detail"} 줄로
// 알려주고, 여기서 Error로 바꿔 던진다. 마지막 {"type": "done"}을 못 받고 끊기면 그것도 에러.
export async function postNdjson(path, body, onEvent) {
  const { data: sessionData } = await supabase.auth.getSession()
  const res = await fetch(path, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${sessionData.session?.access_token ?? ''}`,
    },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    const errorBody = await res.json().catch(() => null)
    reportQuota(errorBody?.quota)
    throw new Error(
      typeof errorBody?.detail === 'string' ? errorBody.detail : `요청에 실패했어요. (HTTP ${res.status})`
    )
  }

  let finished = false
  const handleLine = (line) => {
    if (!line.trim()) return
    const event = JSON.parse(line)
    if (event.type === 'error') {
      reportQuota(event.quota) // Gemini 사용량 한도면 "언제 다시 쓸 수 있는지" 팝업
      throw new Error(event.detail || '요청에 실패했어요.')
    }
    if (event.type === 'done') finished = true
    onEvent(event)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    let newline
    while ((newline = buffer.indexOf('\n')) >= 0) {
      handleLine(buffer.slice(0, newline))
      buffer = buffer.slice(newline + 1)
    }
  }
  handleLine(buffer + decoder.decode())
  if (!finished) throw new Error('응답이 중간에 끊겼어요. 다시 시도해주세요.')
}
