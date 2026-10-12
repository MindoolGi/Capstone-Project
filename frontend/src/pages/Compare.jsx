import { useEffect, useState } from 'react'
import { supabase } from '../supabaseClient'
import './Roadmap.css'

// "취업 로드맵 → 비교분석" 화면.
// 2026-10에 한 번 "목표기업 설정"(검색/선택)과 "비교분석"(분석/체크리스트)을 별개 메뉴로
// 쪼갰다가, 실제로 써보니 "목표기업 설정"이 검색해서 고르면 바로 비교분석으로 넘기기만
// 할 뿐 그 자체로는 할 일이 없어서(사용자 피드백 "이러면 목표기업 설정이 있을 필요가
// 없어보여") 다시 이 화면 하나로 합쳤다 — 검색해서 새로 추가하는 것도, 기존 걸 보는 것도
// 전부 여기서 한다. Dashboard.jsx 사이드바 "🎯 목표 기업"은 이미 생성해둔 목표기업들
// 중에서 고르는 선택 바라 검색은 필요 없고, 새 공고 검색/추가는 이 화면의 역할로만 남았다
// (그래서 검색 로직은 여기에만 있음 — 처음엔 useJobSearch.js/roadmapApi.js로 분리해서
// 사이드바와도 공유했었는데, 사이드바가 검색 기능 자체를 안 쓰게 바뀌면서 다시 여기로 합침).
// 한 번 더, 별도 "목표기업관리" 화면(TargetManager.jsx)도 만들었었는데, 이 화면의
// "목표기업 목록"과 역할이 겹친다는 사용자 피드백으로 삭제하고 그 삭제(×) 기능만 여기
// 목록 각 행에 합침(2026-10).
export default function Compare({ profile, openJobId, onOpenJobIdConsumed, onBack }) {
  const [targets, setTargets] = useState(null) // null=로딩 중, [] = 아직 없음
  const [activeJobId, setActiveJobId] = useState(null)
  const [steps, setSteps] = useState(null)
  const [explanation, setExplanation] = useState('')
  // 공고에 요구 기술(jobtech) 데이터 자체가 없는 경우("다 갖췄다"가 아니라 "비교할 데이터가
  // 없다")와 진짜로 다 갖춘 경우를 구분하기 위한 값 — roadmap_summary에 같이 저장돼 있어서
  // 기존 로드맵을 다시 열 때도 정확히 복원된다.
  const [hasRequirements, setHasRequirements] = useState(true)
  const [actionError, setActionError] = useState('')

  const [keyword, setKeyword] = useState('')
  const [debouncedKeyword, setDebouncedKeyword] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [generating, setGenerating] = useState(false)
  const [generateError, setGenerateError] = useState('')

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

  const loadTargets = async () => {
    if (!profile?.id) return
    const { data, error } = await supabase
      .from('roadmap')
      .select('job_id, is_completed, job(title, company(name))')
      .eq('user_id', profile.id)

    if (error) {
      setActionError(error.message)
      return
    }
    const byJob = new Map()
    for (const row of data ?? []) {
      if (!byJob.has(row.job_id)) {
        byJob.set(row.job_id, {
          jobId: row.job_id,
          title: row.job?.title ?? '',
          companyName: row.job?.company?.name ?? '',
          total: 0,
          completed: 0,
        })
      }
      const entry = byJob.get(row.job_id)
      entry.total += 1
      if (row.is_completed) entry.completed += 1
    }
    const list = [...byJob.values()]
    setTargets(list)
    return list
  }

  useEffect(() => {
    if (openJobId) {
      // 사이드바 선택 바에서 이미 생성해둔 특정 목표기업을 골라서 들어온 경우 — 그 공고를
      // 바로 연다(새로 생성하는 게 아니라 기존 분석을 여는 거라 openTarget을 쓴다).
      loadTargets().then(() => openTarget(openJobId))
      onOpenJobIdConsumed?.()
      return
    }

    // 사이드바 선택 없이 그냥 들어온 경우엔 목록만 불러오고 자동으로 열지 않는다 — 사용자가
    // "목표기업 목록"에서 직접 블록을 눌러야 그 분석이 펼쳐진다.
    loadTargets()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?.id, openJobId])

  const openTarget = async (jobId) => {
    setActiveJobId(jobId)
    setExplanation('')
    setHasRequirements(true)
    setSteps(null)
    setActionError('')

    const [{ data, error }, summaryRes] = await Promise.all([
      supabase
        .from('roadmap')
        .select('id, step_order, is_completed, techstack(name)')
        .eq('user_id', profile.id)
        .eq('job_id', jobId)
        .order('step_order', { ascending: true }),
      supabase
        .from('roadmap_summary')
        .select('explanation, has_requirements')
        .eq('user_id', profile.id)
        .eq('job_id', jobId)
        .maybeSingle(),
    ])
    if (error) {
      setActionError(error.message)
      return
    }
    setSteps(data ?? [])

    // roadmap_summary 조회 실패/없음은 조용히 무시한다 — 설명 없이 체크리스트만 보이는
    // 정도라 치명적이지 않고(아주 옛날에 생성해서 요약이 없는 경우 등), "다시 분석하기"를
    // 누르면 바로 채워진다.
    if (!summaryRes.error && summaryRes.data) {
      setExplanation(summaryRes.data.explanation || '')
      setHasRequirements(summaryRes.data.has_requirements ?? true)
    }
  }

  const generate = async (jobId) => {
    setGenerating(true)
    setGenerateError('')
    try {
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

      setActiveJobId(jobId)
      setExplanation(body.explanation)
      setHasRequirements(body.hasRequirements)
      setSteps(
        (body.steps ?? []).map((s) => ({
          id: s.id,
          step_order: s.stepOrder,
          is_completed: s.isCompleted,
          techstack: { name: s.techName },
        }))
      )
      setKeyword('')
      await loadTargets()
    } catch (e) {
      setGenerateError(e.message)
    } finally {
      setGenerating(false)
    }
  }

  const toggleStep = async (step) => {
    const next = !step.is_completed
    setSteps((prev) => prev.map((s) => (s.id === step.id ? { ...s, is_completed: next } : s)))
    const { error } = await supabase.from('roadmap').update({ is_completed: next }).eq('id', step.id)
    if (error) {
      setSteps((prev) => prev.map((s) => (s.id === step.id ? { ...s, is_completed: !next } : s)))
      setActionError(error.message)
      return
    }
    loadTargets() // 완료 개수 갱신
  }

  const deleteTarget = async (jobId, label) => {
    if (!window.confirm(`"${label}" 목표기업을 삭제할까요? 로드맵/체크리스트도 같이 삭제돼요.`)) return
    const { error } = await supabase.from('roadmap').delete().eq('user_id', profile.id).eq('job_id', jobId)
    if (error) {
      setActionError(error.message)
      return
    }
    await loadTargets()
    // 보고 있던 분석을 지운 경우엔 목록으로 돌아간다 — 다른 목표기업을 자동으로 열지 않고,
    // 사용자가 "목표기업 목록"에서 직접 다시 골라야 열린다.
    if (activeJobId === jobId) closeDetail()
  }

  const closeDetail = () => {
    setActiveJobId(null)
    setSteps(null)
    setExplanation('')
  }

  const activeTarget = targets?.find((t) => t.jobId === activeJobId)
  const completionPct =
    activeTarget && activeTarget.total > 0 ? Math.round((activeTarget.completed / activeTarget.total) * 100) : null

  // 목표기업 목록에서 블록을 누르면(openTarget) ResumeList→Resume처럼 이 화면 자체가
  // "목록" 모드에서 "상세분석" 모드로 완전히 전환된다(모달 팝업이 아니라, MyPage.jsx의
  // 이력서 목록→편집 전환과 같은 느낌 — 사용자가 명시적으로 요청한 방식). 상세분석의
  // "뒤로"는 목록으로만 돌아가고(closeDetail), 목록의 "뒤로"가 Dashboard로 나간다(onBack).
  if (activeJobId) {
    return (
      <section className="panel cream roadmap">
        <div className="roadmap-topbar">
          <h2 className="roadmap-title">비교분석</h2>
          <div className="roadmap-topbar-controls">
            <button type="button" className="roadmap-back" onClick={closeDetail}>
              뒤로
            </button>
          </div>
        </div>

        {actionError && <p className="roadmap-error">{actionError}</p>}

        <div className="roadmap-banner">
          {activeTarget?.companyName} · {activeTarget?.title}
        </div>

        {completionPct !== null && (
          <div className="roadmap-progress">
            <div className="roadmap-progress-track">
              <div className="roadmap-progress-fill" style={{ width: `${completionPct}%` }} />
            </div>
            <span className="roadmap-progress-label">
              로드맵 완료율 <b>{completionPct}%</b>
            </span>
          </div>
        )}

        <div className="roadmap-card">
          <div className="roadmap-card-head">
            <span className="roadmap-card-icon">📋</span>
            <span>이러한 학습을 추천해요!</span>
          </div>

          <div className="roadmap-card-body">
            <div className="roadmap-checklist-col">
              {steps === null ? (
                <p className="roadmap-empty">불러오는 중...</p>
              ) : steps.length === 0 && !hasRequirements ? (
                <p className="roadmap-empty">
                  이 공고는 요구 기술 정보가 등록돼 있지 않아서 비교 분석을 할 수 없어요. 다른 공고를 선택해보세요.
                </p>
              ) : steps.length === 0 ? (
                <p className="roadmap-empty">이미 요구 기술을 모두 갖추고 계세요! 🎉</p>
              ) : (
                <ul className="roadmap-steps">
                  {steps.map((step) => (
                    <li key={step.id} className={step.is_completed ? 'roadmap-step done' : 'roadmap-step'}>
                      <label>
                        <input type="checkbox" checked={step.is_completed} onChange={() => toggleStep(step)} />
                        <span>{step.techstack?.name}</span>
                      </label>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="roadmap-comment-col">
              <div className="roadmap-comment-label">COMMENT</div>
              {explanation ? (
                <p className="roadmap-comment-text">{explanation}</p>
              ) : (
                <p className="roadmap-comment-placeholder">아직 분석 결과가 없어요. "다시 분석하기"를 눌러주세요.</p>
              )}
            </div>
          </div>
        </div>

        {generating && <p className="roadmap-empty">다시 분석 중이에요. 잠시만 기다려주세요...</p>}

        <div className="roadmap-detail-actions">
          <button type="button" onClick={() => generate(activeJobId)} disabled={generating}>
            다시 분석하기
          </button>
          <button
            type="button"
            className="roadmap-delete"
            onClick={() => deleteTarget(activeJobId, `${activeTarget?.companyName} · ${activeTarget?.title}`)}
          >
            삭제
          </button>
        </div>
      </section>
    )
  }

  return (
    <section className="panel cream roadmap">
      <div className="roadmap-topbar">
        <h2 className="roadmap-title">비교분석</h2>
        <div className="roadmap-topbar-controls">
          <button type="button" className="roadmap-back" onClick={onBack}>
            뒤로
          </button>
        </div>
      </div>

      {actionError && <p className="roadmap-error">{actionError}</p>}

      <div className="roadmap-search">
        <h3 className="roadmap-section-title">새 목표기업 추가</h3>
        <input
          type="text"
          placeholder="회사명 또는 직무명으로 검색"
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
        />
        {searchResults.length > 0 && (
          <ul className="roadmap-search-results">
            {searchResults.map((job) => (
              <li key={job.id}>
                <button type="button" onClick={() => generate(job.id)} disabled={generating}>
                  <span className="roadmap-search-title">{job.title}</span>
                  <span className="roadmap-search-company">{job.company?.name}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
        {generateError && <p className="roadmap-error">{generateError}</p>}
      </div>

      <div className="roadmap-target-list-section">
        <h3 className="roadmap-section-title">목표기업 목록</h3>
        {targets === null ? (
          <p className="roadmap-empty">불러오는 중...</p>
        ) : targets.length === 0 ? (
          <p className="roadmap-empty">아직 설정한 목표 기업이 없어요. 위에서 공고를 검색해 추가해보세요.</p>
        ) : (
          <ul className="roadmap-target-list">
            {targets.map((t) => {
              const pct = t.total > 0 ? Math.round((t.completed / t.total) * 100) : null
              const label = `${t.companyName} · ${t.title}`
              return (
                <li key={t.jobId} className="roadmap-target-row">
                  <button
                    type="button"
                    className="roadmap-target-body"
                    onClick={() => openTarget(t.jobId)}
                    disabled={generating}
                  >
                    <span className="roadmap-target-title">{label}</span>
                    <span className="roadmap-target-value">
                      {pct !== null ? `로드맵 완료율 ${pct}%` : '요구 기술 정보 없음'}
                    </span>
                  </button>
                  <button
                    type="button"
                    className="roadmap-target-delete"
                    onClick={() => deleteTarget(t.jobId, label)}
                    aria-label={`${label} 삭제`}
                    title="삭제"
                  >
                    ×
                  </button>
                </li>
              )
            })}
          </ul>
        )}
      </div>

      {generating && <p className="roadmap-empty">분석 중이에요. 잠시만 기다려주세요...</p>}
    </section>
  )
}
