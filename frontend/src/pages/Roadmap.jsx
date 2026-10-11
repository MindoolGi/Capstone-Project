import { useEffect, useState } from 'react'
import { supabase } from '../supabaseClient'
import './Roadmap.css'

// "취업 로드맵 → 목표기업 설정" 화면 (2026-10, Compare.jsx로 분리 이후 가벼워짐).
// 예전엔 이 화면 하나가 공고 검색부터 갭 분석·Gemini 설명·체크리스트까지 전부 떠맡고
// 있었다 — 사용자 피드백으로 역할을 나눠서, 여기서는 "어떤 공고를 목표로 잡을지 검색해서
// 고르는 것"만 하고, 고른 순간 바로 Compare.jsx(비교분석)로 넘어가서 거기서 실제 분석
// (Gemini 호출)이 시작된다. onPicked(jobId)는 Dashboard.jsx가 받아서 화면 전환 + Compare에
// initialJobId로 넘겨주는 역할을 한다.
export default function Roadmap({ onPicked, onBack }) {
  const [keyword, setKeyword] = useState('')
  const [debouncedKeyword, setDebouncedKeyword] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [picking, setPicking] = useState(null) // 클릭한 job.id — 중복 클릭 방지용

  // 검색어는 타이핑 끝나고 400ms 뒤에 반영 — AdminJobs.jsx와 동일한 디바운스 패턴
  useEffect(() => {
    const id = setTimeout(() => setDebouncedKeyword(keyword.trim()), 400)
    return () => clearTimeout(id)
  }, [keyword])

  useEffect(() => {
    if (!debouncedKeyword) {
      setSearchResults([])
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
      if (!error) setSearchResults(data ?? [])
    }

    search()
    return () => {
      cancelled = true
    }
  }, [debouncedKeyword])

  const handlePick = (jobId) => {
    if (picking) return // 응답 오기 전에 두 번 클릭해서 화면이 꼬이는 것 방지
    setPicking(jobId)
    onPicked(jobId)
  }

  return (
    <section className="panel cream roadmap">
      <div className="roadmap-topbar">
        <h2 className="roadmap-title">목표기업 설정</h2>
        <div className="roadmap-topbar-controls">
          <button type="button" className="roadmap-back" onClick={onBack}>
            뒤로
          </button>
        </div>
      </div>

      <p className="roadmap-empty" style={{ marginBottom: 16 }}>
        목표로 삼을 공고를 검색해서 골라주세요. 고르면 바로 "비교분석"으로 넘어가서 자세한 분석을 시작해요.
      </p>

      <div className="roadmap-search">
        <input
          type="text"
          autoFocus
          placeholder="회사명 또는 직무명으로 검색"
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
        />
        {searchResults.length > 0 && (
          <ul className="roadmap-search-results">
            {searchResults.map((job) => (
              <li key={job.id}>
                <button type="button" onClick={() => handlePick(job.id)} disabled={picking !== null}>
                  <span className="roadmap-search-title">{job.title}</span>
                  <span className="roadmap-search-company">{job.company?.name}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
