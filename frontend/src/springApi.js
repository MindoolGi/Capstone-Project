import { supabase } from './supabaseClient'

// 일반 API(User/Job/Resume/Roadmap 13개) 호출용. path는 docs/api-spec.md에 적힌 경로 그대로
// (/user/me 등)이고, 앞에 API_BASE를 붙여서 보낸다.
//
// 원래는 Spring Boot(backend/, 로컬 :8080)를 불렀는데, Vercel이 Java를 못 돌려서 배포가 두
// 곳으로 갈라지는 문제 때문에 같은 13개를 FastAPI(frontend/api/core.py)로 옮겼다(2026-10).
// Spring Boot 코드는 그대로 남아 있어서, 아래 한 줄을 '/spring'으로 바꾸고 dev-start.ps1에서
// Spring Boot 창을 켜면 다시 Spring Boot로 돌아간다(응답 형식이 같아서 화면 코드는 그대로).
const API_BASE = '/api/core' // Spring Boot로 되돌리려면 '/spring'

export async function springFetch(path, { method = 'GET', body, rawBody, contentType } = {}) {
  const { data: sessionData } = await supabase.auth.getSession()
  const headers = { Authorization: `Bearer ${sessionData.session?.access_token ?? ''}` }

  let payload
  if (rawBody !== undefined) {
    payload = rawBody
    headers['Content-Type'] = contentType
  } else if (body !== undefined) {
    payload = JSON.stringify(body)
    headers['Content-Type'] = 'application/json'
  }

  const res = await fetch(`${API_BASE}${path}`, { method, headers, body: payload })
  const text = await res.text()
  let data = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    // 서버가 안 떠 있으면 vite 프록시가 JSON이 아닌 에러 본문을 돌려준다.
  }
  if (!res.ok) {
    throw new Error(data?.detail || data?.message || data?.error || `서버 요청에 실패했어요. (HTTP ${res.status})`)
  }
  return data
}
