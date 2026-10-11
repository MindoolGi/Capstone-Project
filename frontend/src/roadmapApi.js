import { supabase } from './supabaseClient'

// frontend/api/roadmap.py의 POST /api/roadmap 호출 — Compare.jsx("+ 새 목표기업 추가")와
// Dashboard.jsx(사이드바에서 바로 목표기업 설정) 두 곳에서 똑같이 쓰여서 분리했다.
// 실패하면 사용자에게 보여줄 메시지를 담은 Error를 던진다.
export async function generateRoadmap(jobId) {
  const { data: sessionData } = await supabase.auth.getSession()
  const res = await fetch('/api/roadmap', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${sessionData.session?.access_token ?? ''}`,
    },
    body: JSON.stringify({ job_id: jobId }),
  })
  const body = await res.json().catch(() => null)
  if (!res.ok) {
    throw new Error(
      typeof body?.detail === 'string' ? body.detail : `로드맵 생성에 실패했어요. (HTTP ${res.status})`
    )
  }
  return body // { explanation, steps, hasRequirements }
}
