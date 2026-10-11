import { useEffect, useState } from 'react'
import { supabase } from './supabaseClient'

// 회사명/직무명으로 공고를 검색하는 디바운스 훅 — "목표 기업 추가" 용도로 Compare.jsx와
// Dashboard.jsx(사이드바 빠른 설정) 두 곳에서 똑같이 쓰여서 분리했다(AdminJobs.jsx와도
// 같은 2단계 쿼리 패턴).
export default function useJobSearch(keyword) {
  const [debouncedKeyword, setDebouncedKeyword] = useState('')
  const [results, setResults] = useState([])

  useEffect(() => {
    const id = setTimeout(() => setDebouncedKeyword(keyword.trim()), 400)
    return () => clearTimeout(id)
  }, [keyword])

  useEffect(() => {
    if (!debouncedKeyword) {
      setResults([])
      return
    }
    let cancelled = false

    async function search() {
      // PostgREST or()는 join된 컬럼(company.name)을 직접 못 걸러서, 회사명은 먼저 id로 조회
      // (AdminJobs.jsx와 동일한 2단계 쿼리 우회).
      const kw = debouncedKeyword.replace(/[%,()]/g, '')
      const { data: matchedCompanies } = await supabase.from('company').select('id').ilike('name', `%${kw}%`)
      const companyIds = (matchedCompanies ?? []).map((c) => c.id)
      const orParts = [`title.ilike.%${kw}%`]
      if (companyIds.length > 0) orParts.push(`company_id.in.(${companyIds.join(',')})`)

      const { data, error } = await supabase
        .from('job')
        .select('id, title, company(name)')
        .eq('is_closed', false)
        .or(orParts.join(','))
        .limit(8)

      if (cancelled) return
      if (!error) setResults(data ?? [])
    }

    search()
    return () => {
      cancelled = true
    }
  }, [debouncedKeyword])

  return results
}
