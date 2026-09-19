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
