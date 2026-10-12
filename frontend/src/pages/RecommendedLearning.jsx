import { useEffect, useMemo, useState } from 'react'
import { supabase } from '../supabaseClient'
import './Roadmap.css'
import './RecommendedLearning.css'

// "취업 로드맵 → 추천학습" 화면.
// 비교분석(roadmap 테이블)이 "어떤 기술이 부족한지"를 보여준다면, 여기는 그 각 기술을
// "어떻게" 공부하면 좋을지 frontend/api/roadmap.py(POST /api/roadmap/learning)가 Gemini로
// 만들어주는 구체적인 실행 항목(기술당 4~6개로 세분화)을 체크리스트로 보여준다. 비교분석을 먼저
// 한 번 돌려서 부족한 기술이 roadmap에 있어야 생성할 수 있다 — 여기서 갭 분석을 다시
// 하지 않는다. 캘린더(조원이 추가한 Calendar.jsx) 연동은 이번 버전 범위 밖(일정 저장용
// 테이블 자체가 아직 없음) — 나중 단계로 미룸.
// 자격증/프로젝트 추천(2026-10 추가): "결국 이력서를 회사가 합격할만하게 만들어줘야"
// 한다는 사용자 요청으로, 기술 할 일 밑에 learning_todo.category(='tech'/'certificate'/
// 'project')로 구분해 자격증·프로젝트 아이디어도 같이 보여준다. jobtech 같은 구조화된
// 비교 데이터가 없어서 "개수"는 말하지 않고 질적 제안만(CLAUDE.md 6번 항목 원칙).
// 과목별 블록 화면(2026-10 추가): 처음엔 기술/자격증/프로젝트 그룹을 전부 펼쳐서 한
// 화면에 쭉 보여줬는데, 세분화된 할 일이 늘면서(기술당 4~6개) 너무 길어져서 사용자가
// "한번에 다 표시하지말고 각 과목별로 블록을 만들어서 해당 블록 누르면 나오도록" 요청 —
// Compare.jsx(비교분석)의 "목표기업 목록 → 클릭 → 상세" 패턴과 같은 방식으로, 과목
// (기술명 또는 "추천 자격증"/"추천 프로젝트 경험")별 블록 목록을 먼저 보여주고
// activeGroupKey로 그중 하나를 선택해야 그 체크리스트가 열린다.
export default function RecommendedLearning({ profile, onBack }) {
  const [targets, setTargets] = useState(null) // null=로딩 중, [] = 아직 없음
  const [activeJobId, setActiveJobId] = useState(null)
  const [todos, setTodos] = useState(null) // null=로딩 중
  const [activeGroupKey, setActiveGroupKey] = useState(null) // null=블록 목록, 아니면 그 블록 상세
  const [hasGap, setHasGap] = useState(false) // 이 공고에 비교분석이 뽑아둔 부족한 기술이 있는지
  const [actionError, setActionError] = useState('')
  const [generating, setGenerating] = useState(false)
  const [generateError, setGenerateError] = useState('')

  const loadTargets = async () => {
    if (!profile?.id) return
    const { data, error } = await supabase
      .from('roadmap')
      .select('job_id, job(title, company(name))')
      .eq('user_id', profile.id)
      .order('id', { ascending: false })
    if (error) {
      setActionError(error.message)
      return
    }
    const seen = new Set()
    const list = []
    for (const row of data ?? []) {
      if (seen.has(row.job_id)) continue
      seen.add(row.job_id)
      list.push({ jobId: row.job_id, title: row.job?.title ?? '', companyName: row.job?.company?.name ?? '' })
    }
    setTargets(list)
    return list
  }

  const openTarget = async (jobId) => {
    setActiveJobId(jobId)
    setTodos(null)
    setActiveGroupKey(null)
    setActionError('')
    setGenerateError('')

    const [todoRes, gapRes] = await Promise.all([
      supabase
        .from('learning_todo')
        .select('id, tech_id, category, content, step_order, is_completed, techstack(name)')
        .eq('user_id', profile.id)
        .eq('job_id', jobId)
        .order('step_order', { ascending: true }),
      supabase.from('roadmap').select('id').eq('user_id', profile.id).eq('job_id', jobId).limit(1),
    ])
    if (todoRes.error) {
      setActionError(todoRes.error.message)
      return
    }
    setTodos(todoRes.data ?? [])
    setHasGap((gapRes.data ?? []).length > 0)
  }

  useEffect(() => {
    loadTargets().then((list) => {
      if (list && list.length > 0) openTarget(list[0].jobId)
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?.id])

  const generate = async (jobId) => {
    setGenerating(true)
    setGenerateError('')
    try {
      const { data: sessionData } = await supabase.auth.getSession()
      const res = await fetch('/api/roadmap/learning', {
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
          typeof body?.detail === 'string' ? body.detail : `학습 계획 생성에 실패했어요. (HTTP ${res.status})`
        )
      }
      setTodos(
        (body.todos ?? []).map((t) => ({
          id: t.id,
          tech_id: t.techId,
          category: t.category,
          content: t.content,
          step_order: t.stepOrder,
          is_completed: t.isCompleted,
          techstack: { name: t.techName },
        }))
      )
      setActiveGroupKey(null) // 재생성하면 내용이 바뀌니 블록 목록으로 돌아간다
    } catch (e) {
      setGenerateError(e.message)
    } finally {
      setGenerating(false)
    }
  }

  const toggleTodo = async (todo) => {
    const next = !todo.is_completed
    setTodos((prev) => prev.map((t) => (t.id === todo.id ? { ...t, is_completed: next } : t)))
    const { error } = await supabase.from('learning_todo').update({ is_completed: next }).eq('id', todo.id)
    if (error) {
      setTodos((prev) => prev.map((t) => (t.id === todo.id ? { ...t, is_completed: !next } : t)))
      setActionError(error.message)
    }
  }

  // 기술명 기준으로 묶어서 "기술 소제목 + 그 밑에 할 일 체크리스트" 형태로 보여준다.
  // 자격증/프로젝트(category='certificate'/'project')는 기술에 안 묶이는 별도 제안이라
  // 여기 그룹핑에서 빼고 각자 따로 뽑는다.
  const grouped = useMemo(() => {
    const map = new Map()
    for (const t of todos ?? []) {
      if ((t.category ?? 'tech') !== 'tech') continue
      const name = t.techstack?.name ?? ''
      if (!map.has(name)) map.set(name, [])
      map.get(name).push(t)
    }
    return [...map.entries()]
  }, [todos])

  const certItems = useMemo(() => (todos ?? []).filter((t) => t.category === 'certificate'), [todos])
  const projectItems = useMemo(() => (todos ?? []).filter((t) => t.category === 'project'), [todos])

  // 과목별 블록 목록 — 기술명 하나당 블록 하나, 자격증/프로젝트는 있을 때만 블록 하나씩 더.
  const blocks = useMemo(() => {
    const list = grouped.map(([techName, items]) => ({ key: `tech:${techName}`, label: techName, items }))
    if (certItems.length > 0) list.push({ key: 'certificate', label: '🎓 추천 자격증', items: certItems })
    if (projectItems.length > 0) list.push({ key: 'project', label: '🚀 추천 프로젝트 경험', items: projectItems })
    return list
  }, [grouped, certItems, projectItems])

  const activeBlock = blocks.find((b) => b.key === activeGroupKey)
  const activeTarget = targets?.find((t) => t.jobId === activeJobId)

  return (
    <section className="panel cream roadmap">
      <div className="roadmap-topbar">
        <h2 className="roadmap-title">추천학습</h2>
        <div className="roadmap-topbar-controls">
          {targets && targets.length > 0 && (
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

      {targets === null ? (
        <p className="roadmap-empty">불러오는 중...</p>
      ) : targets.length === 0 ? (
        <p className="roadmap-empty">
          아직 설정한 목표 기업이 없어요. "비교분석"에서 먼저 공고를 분석해보세요.
        </p>
      ) : (
        <>
          <div className="roadmap-banner">
            {activeTarget?.companyName} · {activeTarget?.title}
          </div>

          {todos === null ? (
            <p className="roadmap-empty">불러오는 중...</p>
          ) : !hasGap ? (
            <p className="roadmap-empty">
              이 공고는 비교분석에서 뽑아둔 부족한 기술이 없어요. 먼저 "비교분석"에서 분석을 진행해보세요.
            </p>
          ) : generating ? (
            <p className="roadmap-empty">학습 계획을 만들고 있어요. 잠시만 기다려주세요...</p>
          ) : todos.length === 0 ? (
            <div className="learning-start">
              <p className="roadmap-empty">아직 학습 계획을 안 만들었어요.</p>
              <button type="button" onClick={() => generate(activeJobId)}>
                학습 계획 생성하기
              </button>
            </div>
          ) : activeBlock ? (
            <>
              <div className="roadmap-topbar">
                <h3 className="roadmap-section-title">{activeBlock.label}</h3>
                <button type="button" className="roadmap-back" onClick={() => setActiveGroupKey(null)}>
                  뒤로
                </button>
              </div>
              <ul className="roadmap-steps">
                {activeBlock.items.map((todo) => (
                  <li key={todo.id} className={todo.is_completed ? 'roadmap-step done' : 'roadmap-step'}>
                    <label>
                      <input type="checkbox" checked={todo.is_completed} onChange={() => toggleTodo(todo)} />
                      <span>{todo.content}</span>
                    </label>
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <>
              <ul className="roadmap-target-list">
                {blocks.map((b) => {
                  const completed = b.items.filter((i) => i.is_completed).length
                  return (
                    <li key={b.key} className="roadmap-target-row">
                      <button type="button" className="roadmap-target-body" onClick={() => setActiveGroupKey(b.key)}>
                        <span className="roadmap-target-title">{b.label}</span>
                        <span className="roadmap-target-value">
                          {completed}/{b.items.length} 완료
                        </span>
                      </button>
                    </li>
                  )
                })}
              </ul>

              <div className="roadmap-detail-actions">
                <button type="button" onClick={() => generate(activeJobId)} disabled={generating}>
                  다시 생성하기
                </button>
              </div>
            </>
          )}
        </>
      )}
    </section>
  )
}
