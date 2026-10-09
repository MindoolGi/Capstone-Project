import { createClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL
const publishableKey = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY

if (!url || !publishableKey) {
  throw new Error(
    'Supabase 환경변수가 없어. frontend/.env 에 VITE_SUPABASE_URL, ' +
    'VITE_SUPABASE_PUBLISHABLE_KEY 를 설정해줘 (frontend/.env.example 참고).'
  )
}

// publishableKey(구 anon key)는 브라우저에 노출돼도 되는 공개 키야.
// RLS 정책(docs/supabase_schema.sql)이 실제 접근 권한을 통제해.
export const supabase = createClient(url, publishableKey)

// 회원가입/비밀번호 찾기의 "인증번호 확인" 단계는 성공하자마자 진짜 로그인 세션을 만들어버린다.
// 그 세션을 위 supabase(메인 클라이언트, localStorage에 저장됨)로 처리하면, 사용자가 인증번호만
// 확인하고(비밀번호를 실제로 바꾸거나 가입을 끝내지 않고) 탭을 닫아버려도 세션이 브라우저에 남아서
// 다음 방문 때 "비밀번호를 안 바꿨는데/가입을 안 끝냈는데" 로그인된 상태로 들어가버리는 문제가 있었다.
// 이 클라이언트는 persistSession:false라 세션을 메모리에만 들고 있다가 탭을 닫거나 새로고침하면
// 그냥 사라진다 — Signup.jsx/FindPassword.jsx가 인증번호 확인~최종 제출 사이의 모든 Supabase
// Auth 호출에 이걸 쓴다.
export const ephemeralAuthClient = createClient(url, publishableKey, {
  auth: {
    persistSession: false,
    autoRefreshToken: true,
    detectSessionInUrl: false,
    storageKey: 'fd-ephemeral-auth',
  },
})
