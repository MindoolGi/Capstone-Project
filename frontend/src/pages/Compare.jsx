import { useEffect, useState } from 'react'
import { supabase } from '../supabaseClient'
import './Roadmap.css'

// "취업 로드맵 → 비교분석" 화면 (2026-10, Roadmap.jsx에서 분리).
// 예전엔 "목표기업 설정" 화면 하나가 공고 검색/선택부터 갭 분석·Gemini 설명·체크리스트까지
// 전부 떠맡고 있었다 — 사용자 피드백으로 "목표기업 설정은 고르는 것만, 자세한 비교는
// 비교분석에서"로 역할을 나누기로 함. 목표기업 고르는 건 Roadmap.jsx(이제 가벼운 검색
// 화면)가 맡고, 여기서는 이미 고른(또는 예전에 분석해본) 공고를 깊게 들여다본다.
// CSS는 Roadmap.css를 그대로 재사용(같은 카드/체크리스트 스타일이라 클래스명도 roadmap-*
// 그대로 씀 — FindPassword.jsx가 Signup.css를 재사용하는 것과 같은 패턴).
//
// initialJobId: Roadmap.jsx에서 방금 고른 새 목표기업의 job_id(아직 분석 전 — 바로 생성함).
// 한 번 쓰고 나면 onInitialJobIdConsumed로 부모(Dashboard)에게 알려서 비워야 한다 — 안 그러면
// 이 화면에 다른 경로로 다시 들어올 때마다 예전 job_id로 또 생성해버린다(resumeListRequest와
// 같은 "소비(consume)" 패턴, CLAUDE.md 10번 항목에 적힌 그 버그를 반복하지 않기 위함).
export default function Compare({ profile, initialJobId, onInitialJobIdConsumed, onBack }) {
  const [targets, setTargets] = useState(null) // null=로딩 중, [] = 아직 없음
  const [activeJobId, setActiveJobId] = useState(null)
  const [steps, setSteps] = useState(null)
  const [explanation, setExplanation] = useState('')
  // 공고에 요구 기술(jobtech) 데이터 자체가 없는 경우("다 갖췄다"가 아니라 "비교할 데이터가
  // 없다")와 진짜로 다 갖춘 경우를 구분하기 위한 값 — roadmap_summary에 같이 저장돼 있어서
  // 기존 로드맵을 다시 열 때도 정확히 복원된다.
  const [hasRequirements, setHasRequirements] = useState(true)
  const [actionError, setActionError] = useState('')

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
      await loadTargets()
    } catch (e) {
      setGenerateError(e.message)
    } finally {
      setGenerating(false)
    }
  }

  useEffect(() => {
    if (!profile?.id) return

    if (initialJobId) {
      // 방금 "목표기업 설정"에서 새로 고른 공고 — 아직 분석한 적 없으니 바로 생성한다.
      // loadTargets()를 generate()와 별개로 먼저 불러둬야 한다 — 안 그러면 generate()가
      // (Gemini 호출 실패 등으로) 중간에 에러로 끝났을 때 targets가 계속 null로 남아서
      // "불러오는 중..."에 영원히 멈춰있는 것처럼 보인다.
      loadTargets()
      generate(initialJobId)
      onInitialJobIdConsumed?.()
      return
    }

    loadTargets().then((list) => {
      // 들어왔을 때 이미 설정된 목표가 있으면 첫 번째를 자동으로 열어준다.
      if (list && list.length > 0) openTarget(list[0].jobId)
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?.id, initialJobId])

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
        <h2 className="roadmap-title">비교분석</h2>
        <div className="roadmap-topbar-controls">
          {targets && targets.length > 0 && (
            // 생성 중엔 잠근다 — 안 그러면 분석이 끝나는 순간 activeJobId/steps를 무조건 그
            // 공고 걸로 덮어써서, 그 사이 다른 목표기업으로 전환해놔도 화면이 도로 튕겨버린다.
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
          <button type="button" className="roadmap-back" onClick={onBack}>
            뒤로
          </button>
        </div>
      </div>

      {actionError && <p className="roadmap-error">{actionError}</p>}
      {generateError && <p className="roadmap-error">{generateError}</p>}

      {targets === null || generating ? (
        <p className="roadmap-empty">{generating ? '분석 중이에요. 잠시만 기다려주세요...' : '불러오는 중...'}</p>
      ) : !activeJobId ? (
        <p className="roadmap-empty">
          아직 설정한 목표 기업이 없어요. "취업 로드맵 &gt; 목표기업 설정"에서 먼저 관심 있는 공고를 골라주세요.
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
                  <p className="roadmap-comment-placeholder">아직 분석 결과가 없어요. "다시 분석하기"를 눌러주세요.</p>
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
