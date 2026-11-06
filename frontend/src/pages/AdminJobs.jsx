import { useEffect, useState } from 'react'
import { supabase } from '../supabaseClient'
import './AdminJobs.css'

const PAGE_SIZE = 50

export default function AdminJobs() {
  const [keyword, setKeyword] = useState('')
  const [debouncedKeyword, setDebouncedKeyword] = useState('')
  const [career, setCareer] = useState('') // '' | 'new' | 'experienced'
  const [status, setStatus] = useState('') // '' | 'open' | 'closed'
  const [page, setPage] = useState(0)

  const [rows, setRows] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // 검색어는 타이핑 끝나고 400ms 뒤에 반영 — 매 글자마다 쿼리 날리는 걸 방지
  useEffect(() => {
    const id = setTimeout(() => setDebouncedKeyword(keyword.trim()), 400)
    return () => clearTimeout(id)
  }, [keyword])

  // 필터가 바뀌면 1페이지로 되돌아간다
  useEffect(() => {
    setPage(0)
  }, [debouncedKeyword, career, status])

  useEffect(() => {
    let cancelled = false

    async function load() {
      setLoading(true)
      setError('')

      let query = supabase
        .from('job')
        .select(
          'id, title, career, address, is_closed, due_date, url, company(name, industry), jobtech(techstack(name))',
          { count: 'exact' }
        )
        .eq('source', 'wanted')
        .order('id', { ascending: false })
        .range(page * PAGE_SIZE, page * PAGE_SIZE + PAGE_SIZE - 1)

      if (debouncedKeyword) {
        // PostgREST의 or()는 join된 테이블(company.name)을 직접 필터링 못 해서,
        // 회사명은 따로 조회해 company_id 목록으로 바꿔서 넣는다.
        const kw = debouncedKeyword.replace(/[%,()]/g, '')
        const { data: matchedCompanies } = await supabase
          .from('company')
          .select('id')
          .ilike('name', `%${kw}%`)

        const orParts = [`title.ilike.%${kw}%`]
        const companyIds = (matchedCompanies ?? []).map((c) => c.id)
        if (companyIds.length > 0) {
          orParts.push(`company_id.in.(${companyIds.join(',')})`)
        }
        query = query.or(orParts.join(','))
      }
      // 원티드 career엔 "신입"이라는 값이 없고 "0~1년"/"0년 이상"처럼 연차만 있어서, 신입 = 연차가 0으로 시작(chat.py와 같은 규칙).
      // 예전엔 ilike('신입')이라 신입 필터가 항상 0건이었다(2026-11-02 시스템 테스트로 발견).
      if (career === 'new') query = query.ilike('career', '0%')
      if (career === 'experienced') query = query.not('career', 'ilike', '0%')
      if (status === 'open') query = query.eq('is_closed', false)
      if (status === 'closed') query = query.eq('is_closed', true)

      const { data, count, error: queryError } = await query
      if (cancelled) return

      if (queryError) {
        setError(queryError.message)
        setRows([])
        setTotal(0)
      } else {
        setRows(data ?? [])
        setTotal(count ?? 0)
      }
      setLoading(false)
    }

    load()
    return () => {
      cancelled = true
    }
  }, [debouncedKeyword, career, status, page])

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  return (
    <section className="panel cream admin-jobs">
      <h2 className="admin-jobs-title">채용공고 DB</h2>
      <p className="admin-jobs-subtitle">
        크롤링한 채용공고 {total.toLocaleString()}건 — 회사명/직무명 검색, 경력·마감여부 필터
      </p>

      <div className="admin-jobs-filters">
        <input
          type="text"
          className="admin-jobs-search"
          placeholder="회사명 또는 직무명 검색"
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
        />
        <select value={career} onChange={(e) => setCareer(e.target.value)}>
          <option value="">경력 전체</option>
          <option value="new">신입</option>
          <option value="experienced">경력</option>
        </select>
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">상태 전체</option>
          <option value="open">진행중</option>
          <option value="closed">마감</option>
        </select>
      </div>

      {error && <p className="admin-jobs-error">조회 실패: {error}</p>}

      <div className="admin-jobs-table-wrap">
        <table className="admin-jobs-table">
          <thead>
            <tr>
              <th>회사</th>
              <th>직무</th>
              <th>경력</th>
              <th>지역</th>
              <th>기술스택</th>
              <th>상태</th>
              <th>마감일</th>
              <th>링크</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={8} className="admin-jobs-empty">
                  불러오는 중...
                </td>
              </tr>
            ) : rows.length === 0 ? (
              <tr>
                <td colSpan={8} className="admin-jobs-empty">
                  조건에 맞는 공고가 없어요.
                </td>
              </tr>
            ) : (
              rows.map((row) => {
                const skills = (row.jobtech ?? [])
                  .map((jt) => jt.techstack?.name)
                  .filter(Boolean)
                return (
                  <tr key={row.id}>
                    <td>
                      <div className="admin-jobs-company">{row.company?.name}</div>
                      <div className="admin-jobs-industry">{row.company?.industry}</div>
                    </td>
                    <td>{row.title}</td>
                    <td>{row.career}</td>
                    <td>{row.address}</td>
                    <td className="admin-jobs-skills">
                      {skills.length === 0 ? (
                        <span className="admin-jobs-muted">-</span>
                      ) : (
                        skills.slice(0, 5).map((s) => (
                          <span className="admin-jobs-tag" key={s}>
                            {s}
                          </span>
                        ))
                      )}
                      {skills.length > 5 && (
                        <span className="admin-jobs-muted">+{skills.length - 5}</span>
                      )}
                    </td>
                    <td>
                      <span className={row.is_closed ? 'admin-jobs-badge closed' : 'admin-jobs-badge open'}>
                        {row.is_closed ? '마감' : '진행중'}
                      </span>
                    </td>
                    <td>{row.due_date ?? '상시채용'}</td>
                    <td>
                      <a href={row.url} target="_blank" rel="noreferrer">
                        보기
                      </a>
                    </td>
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
      </div>

      <div className="admin-jobs-pagination">
        <button type="button" onClick={() => setPage((p) => Math.max(0, p - 1))} disabled={page === 0}>
          이전
        </button>
        <span>
          {page + 1} / {totalPages} 페이지
        </span>
        <button
          type="button"
          onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
          disabled={page + 1 >= totalPages}
        >
          다음
        </button>
      </div>
    </section>
  )
}
