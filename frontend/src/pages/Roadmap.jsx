import { useEffect, useState } from 'react'
import { supabase } from '../supabaseClient'
import './Roadmap.css'

// "취업 로드맵 → 목표기업 설정" 화면 (docs/ui-mockups/14_job-roadmap.png 레이아웃 기준).
// 목표 기업(공고)을 고르면 frontend/api/roadmap.py(FastAPI + Gemini)가 jobtech(요구 기술)
// vs usertech(내 마스터 풀)를 비교해서 부족한 기술을 뽑고 자연어로 설명해준다. 결과(스텝 목록)는
// roadmap 테이블에 저장되는데, 이 화면은 Spring Boot를 거치지 않고 Supabase를 직접 호출한다 —
// 다른 화면들(Resume.jsx, SpecPool.jsx 등)과 같은 패턴이고, roadmap 테이블 RLS가 이미 본인
// 것만 되게 막아줘서 그대로 재사용 가능하다.
//
// 목업에는 "적합도 41%" 같은 점수 막대가 있지만 뺐다 — CLAUDE.md 6번 항목에서 "적합도 점수는
// 화면에 노출하지 않는다"로 최종 결정됐기 때문(근거 없는 숫자를 보여주는 꼴이라). 대신 그 자리엔
// 실제 집계값인 "로드맵 완료율"을 넣었다 — 이건 예측이 아니라 사실이라 보여줘도 되는 값.
//
// Gemini가 만든 자연어 설명(explanation)은 roadmap(체크리스트, 기술 1건당 1행) 테이블엔
// 저장할 자리가 마땅찮아서(공고당 한 번뿐인 텍스트) 별도 roadmap_summary 테이블((user_id,
// job_id) 기준 1행)에 저장된다 — frontend/api/roadmap.py가 생성할 때마다 upsert하고,
// 여기서는 목표기업을 열 때마다 그대로 복원한다(2026-10, 예전엔 응답에만 담겨서 로드맵을
// 다시 열 때마다 사라져 매번 재생성해야 했음 — 사용자 피드백으로 발견해 고침).

export default function Roadmap({ profile, onBack }) {
  const [targets, setTargets] = useState(null) // null=로딩 중, [] = 아직 없음
  const [activeJobId, setActiveJobId] = useState(null)
  const [steps, setSteps] = useState(null)
  const [explanation, setExplanation] = useState('')
  // 공고에 요구 기술(jobtech) 데이터 자체가 없는 경우("다 갖췄다"가 아니라 "비교할 데이터가
  // 없다")와 진짜로 다 갖춘 경우를 구분하기 위한 값 — roadmap_summary에 같이 저장돼 있어서
  // 기존 로드맵을 다시 열 때도 정확히 복원된다.
  const [hasRequirements, setHasRequirements] = useState(true)
  const [actionError, setActionError] = useState('')

  const [addOpen, setAddOpen] = useState(false)
  const [keyword, setKeyword] = useState('')
  const [debouncedKeyword, setDebouncedKeyword] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [generating, setGenerating] = useState(false)
  const [generateError, setGenerateError] = useState('')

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
    loadTargets().then((list) => {
      // 처음 들어왔을 때 설정된 목표가 있으면 첫 번째를 자동으로 열어준다(목업처럼 바로 내용이 보이게).
      if (list && list.length > 0) openTarget(list[0].jobId)
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?.id])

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

  const openTarget = async (jobId) => {
    setActiveJobId(jobId)
    setExplanation('')
    setHasRequirements(true)
    setSteps(null)
    setActionError('')
    setAddOpen(false)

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
    // 정도라 치명적이지 않고(아주 옛날에 생성해서 요약이 없는 경우 등), 새로 "재생성"하면
    // 바로 채워진다.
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
      setSearchResults([])
      setAddOpen(false)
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

  const deleteTarget = async (jobId) => {
    if (!window.confirm('이 목표 기업의 로드맵을 삭제할까요?')) return
    const { error } = await supabase.from('roadmap').delete().eq('user_id', profile.id).eq('job_id', jobId)
    if (error) {
      setActionError(error.message)
      return
    }
    const list = await loadTargets()
    if (activeJobId === jobId) {
      if (list && list.length > 0) openTarget(list[0].jobId)
      else {
        setActiveJobId(null)
        setSteps(null)
        setExplanation('')
      }
    }
  }

  const activeTarget = targets?.find((t) => t.jobId === activeJobId)
  const completionPct =
    activeTarget && activeTarget.total > 0 ? Math.round((activeTarget.completed / activeTarget.total) * 100) : null

  return (
    <section className="panel cream roadmap">
      <div className="roadmap-topbar">
        <h2 className="roadmap-title">취업 로드맵</h2>
        <div className="roadmap-topbar-controls">
          {targets && targets.length > 0 && (
            // 생성 중엔 잠근다 — 안 그러면 로드맵 생성이 끝나는 순간 activeJobId/steps를
            // 무조건 그 공고 걸로 덮어써서, 그 사이 다른 목표기업으로 전환해놔도 화면이
            // 도로 튕겨버리는 문제가 있었다.
            <select
              className="roadmap-select"
              value={activeJobId ?? ''}
              onChange={(e) => openTarget(Number(e.target.value))}
              disabled={generating}
            >
              {targets.map((t) => (
                <option key={t.jobId} value={t.jobId}>
                  {t.companyName} · {t.title}
                </option>
              ))}
            </select>
          )}
          <button
            type="button"
            className="roadmap-add-toggle"
            onClick={() => setAddOpen((v) => !v)}
            disabled={generating}
          >
            + 목표 기업 추가
          </button>
          <button type="button" className="roadmap-back" onClick={onBack}>
            뒤로
          </button>
        </div>
      </div>

      {actionError && <p className="roadmap-error">{actionError}</p>}

      {addOpen && (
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
      )}

      {targets === null ? (
        <p className="roadmap-empty">불러오는 중...</p>
      ) : generating ? (
        <p className="roadmap-empty">분석 중이에요. 잠시만 기다려주세요...</p>
      ) : !activeJobId ? (
        <p className="roadmap-empty">
          아직 설정한 목표 기업이 없어요. "+ 목표 기업 추가"로 관심 있는 공고를 검색해서 추가해보세요.
        </p>
      ) : (
        <>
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
                  <p className="roadmap-comment-placeholder">
                    설명은 생성할 때만 보여줘요. 다시 보려면 아래 "다시 분석하기"를 눌러주세요.
                  </p>
                )}
              </div>
            </div>
          </div>

          <div className="roadmap-detail-actions">
            <button type="button" onClick={() => generate(activeJobId)} disabled={generating}>
              다시 분석하기
            </button>
            <button type="button" className="roadmap-delete" onClick={() => deleteTarget(activeJobId)}>
              삭제
            </button>
          </div>
        </>
      )}
    </section>
  )
}
