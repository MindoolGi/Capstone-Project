import { useEffect, useMemo, useRef, useState } from 'react'
import { supabase } from '../supabaseClient'
import { springFetch } from '../springApi.js'
import { postNdjson } from '../ndjsonStream.js'
import { fromDateKey } from '../learningSchedule.js'
import LearningScheduleModal from './LearningScheduleModal.jsx'
import DepthPicker, { DEFAULT_DEPTH } from './DepthPicker.jsx'
import { useNavLayer } from '../navHistory.js'
import './Roadmap.css'
import './RecommendedLearning.css'

// Gemini 응답을 기다리는 동안 보여줄 점 3개짜리 타이핑 인디케이터 — Roadmap.css의
// .roadmap-loading-dots 애니메이션을 그려주는 마크업만 담당한다(Compare.jsx와 동일).
function LoadingDots() {
  return (
    <span className="roadmap-loading-dots">
      <span />
      <span />
      <span />
    </span>
  )
}

// "취업 로드맵 → 추천학습" 화면.
// 비교분석(roadmap 테이블)이 "어떤 기술이 부족한지"를 보여준다면, 여기는 그 각 기술을
// "어떻게" 공부하면 좋을지 frontend/api/roadmap.py(POST /api/roadmap/learning)가 Gemini로
// 만들어주는 구체적인 실행 항목을 체크리스트로 보여준다. 비교분석을 먼저
// 한 번 돌려서 부족한 기술이 roadmap에 있어야 생성할 수 있다 — 여기서 갭 분석을 다시
// 하지 않는다. 캘린더(조원이 추가한 Calendar.jsx) 연동은 이번 버전 범위 밖(일정 저장용
// 테이블 자체가 아직 없음) — 나중 단계로 미룸.
// 강의 계획서 형태(2026-10 추가): 기술당 할 일이 전부 평평하게 나열돼서 "강의 계획서처럼
// 학습, 실습 이런식으로 나오는걸 생각했는데"라는 사용자 요청으로, 기술마다
// "학습"/"실습"/"미니 프로젝트" 2~3단계(learning_todo.stage)로 나뉜 형태로 바뀜 — 과목
// 블록 상세를 열면 그 기술 안에서 단계별 소제목으로 또 한 번 묶여서 보인다.
// 자격증/프로젝트 추천(2026-10 추가): "결국 이력서를 회사가 합격할만하게 만들어줘야"
// 한다는 사용자 요청으로, 기술 할 일 밑에 learning_todo.category(='tech'/'certificate'/
// 'project')로 구분해 자격증·프로젝트 아이디어도 같이 보여준다. jobtech 같은 구조화된
// 비교 데이터가 없어서 "개수"는 말하지 않고 질적 제안만(CLAUDE.md 6번 항목 원칙).
// 목표기업/과목 블록 화면(2026-10 추가): 처음엔 상단 드롭다운으로 목표기업을 고르고 그
// 안의 기술/자격증/프로젝트 그룹을 전부 펼쳐서 한 화면에 쭉 보여줬는데, 사용자가
// "추천학습도 비교분석처럼 공고별로 블록 만들어서 들어가도록" + "각 과목별로 블록을
// 만들어서 해당 블록 누르면 나오도록" 요청 — Compare.jsx(비교분석)와 똑같은 "목록 →
// 클릭 → 상세" 패턴을 두 단계로 적용: activeJobId 없으면 목표기업 블록 목록, 있으면 그
// 안에서 activeGroupKey 없으면 과목(기술명/"추천 자격증"/"추천 프로젝트 경험") 블록
// 목록, 있으면 그 블록의 체크리스트. "뒤로"는 항상 한 단계씩만 올라간다.
export default function RecommendedLearning({ profile, onBack, onOpenLesson }) {
  const [targets, setTargets] = useState(null) // null=로딩 중, [] = 아직 없음
  const [activeJobId, setActiveJobId] = useState(null)
  const [todos, setTodos] = useState(null) // null=로딩 중
  const [activeGroupKey, setActiveGroupKey] = useState(null) // null=과목 블록 목록, 아니면 그 블록 상세
  const [hasGap, setHasGap] = useState(false) // 이 공고에 비교분석이 뽑아둔 부족한 기술이 있는지
  const [actionError, setActionError] = useState('')
  const [generating, setGenerating] = useState(false)
  const [depth, setDepth] = useState(DEFAULT_DEPTH) // 목표 깊이(2026-11-07) — 생성할 때만 쓴다
  const [generateError, setGenerateError] = useState('')
  const [generateStatus, setGenerateStatus] = useState('') // 과제 정하기·검토 중 같은 진행 단계(2026-11-07)
  const requestIdRef = useRef(0)
  const generatingRef = useRef(false) // 캘린더 변경 알림으로 다시 읽을 때 생성 중인지 확인용
  generatingRef.current = generating
  // 추천학습 → 캘린더 연동(2026-10-24): 할 일 id → 캘린더에 들어간 날짜들. 연결 칸(calendar_event.
  // learning_todo_id, docs/supabase_schema.sql 22번)이 아직 없는 DB면 scheduleUnavailable에 안내를 담는다.
  const [scheduleByTodo, setScheduleByTodo] = useState({})
  const [scheduleUnavailable, setScheduleUnavailable] = useState('')
  const [scheduleOpen, setScheduleOpen] = useState(false)
  // 비교분석에서 기술별로 세운 공부 계획의 할 일(2026-11-07). 이 할 일은 learning_todo.job_id가 비어 있고 공고가
  // study_plan.job_id에 있어서(CLAUDE.md 3번 29번 항목), 예전처럼 job_id로만 찾으면 추천학습에 안 보였다 — 따로 읽어
  // "📘 기술 공부 계획" 블록으로 보여준다. 추천학습의 다시 생성·캘린더 넣기/빼기는 이 할 일을 건드리지 않는다.
  const [planTodos, setPlanTodos] = useState([])

  const loadPlanTodos = async (jobId) => {
    const { data, error } = await supabase
      .from('learning_todo')
      .select(
        'id, tech_id, category, stage, content, detail, step_order, is_completed, study_plan_id, ' +
          'study_plan!inner(job_id, item_name), calendar_event(event_date)'
      )
      .eq('user_id', profile.id)
      .eq('study_plan.job_id', jobId)
      .order('step_order', { ascending: true })
    // 29번(study_plan.job_id)이 없는 DB 등 — 공부 계획만 못 보여주고 나머지는 그대로
    return error ? [] : (data ?? [])
  }

  // 목표기업 목록은 비교분석과 같은 Spring Boot GET /roadmap/jobs(최근 만든 순)를 쓴다.
  const loadTargets = async () => {
    if (!profile?.id) return
    try {
      const list = ((await springFetch('/roadmap/jobs')) ?? []).map((t) => ({
        jobId: t.jobId,
        title: t.title ?? '',
        companyName: t.companyName ?? '',
      }))
      setTargets(list)
      return list
    } catch (e) {
      setActionError(e.message)
    }
  }

  const openTarget = async (jobId) => {
    setActiveJobId(jobId)
    setTodos(null)
    setActiveGroupKey(null)
    setActionError('')
    setGenerateError('')
    setPlanTodos([])

    // 할 일 체크리스트(learning_todo)는 프론트가 Supabase에서 직접(RLS로 본인 것만) 읽고,
    // "부족한 기술이 있는지"는 Spring Boot GET /roadmap/{jobId}(로드맵 스텝 조회)로 확인한다.
    loadPlanTodos(jobId).then(setPlanTodos)
    const [todoRes, stepsRes] = await Promise.allSettled([
      supabase
        .from('learning_todo')
        .select('id, tech_id, category, stage, content, detail, step_order, is_completed, techstack(name)')
        .eq('user_id', profile.id)
        .eq('job_id', jobId)
        .order('step_order', { ascending: true }),
      springFetch(`/roadmap/${jobId}`),
    ])
    const todoError = todoRes.status === 'rejected' ? todoRes.reason : todoRes.value.error
    if (todoError) {
      setActionError(todoError.message)
      return
    }
    setTodos(todoRes.value.data ?? [])
    setHasGap(stepsRes.status === 'fulfilled' && (stepsRes.value ?? []).length > 0)
    loadSchedule((todoRes.value.data ?? []).map((t) => t.id))
  }

  // 이 목표기업의 할 일들이 캘린더 어느 날짜에 들어가 있는지
  const loadSchedule = async (todoIds) => {
    setScheduleByTodo({})
    if (!profile?.id || todoIds.length === 0) return
    const { data, error } = await supabase
      .from('calendar_event')
      .select('learning_todo_id, event_date')
      .eq('user_id', profile.id)
      .in('learning_todo_id', todoIds)
      .order('event_date')
    if (error) {
      setScheduleUnavailable(
        error.message.includes('learning_todo_id')
          ? '캘린더 연동을 쓰려면 DB에 연결 칸을 먼저 추가해야 해요(docs/supabase_schema.sql 22번).'
          : `캘린더 일정을 불러오지 못했어요: ${error.message}`
      )
      return
    }
    setScheduleUnavailable('')
    const map = {}
    for (const row of data ?? []) (map[row.learning_todo_id] ??= []).push(row.event_date)
    setScheduleByTodo(map)
  }

  const removeSchedule = async () => {
    const ids = (todos ?? []).map((t) => t.id).filter((id) => !String(id).startsWith('tmp-'))
    if (ids.length === 0 || !window.confirm('캘린더에 넣은 이 목표기업의 학습 일정을 모두 뺄까요?')) return
    const { error } = await supabase.from('calendar_event').delete().eq('user_id', profile.id).in('learning_todo_id', ids)
    if (error) return setActionError(error.message)
    window.dispatchEvent(new Event('calendar-events-changed'))
    loadSchedule(ids)
  }

  // 캘린더 쪽에서 학습 일정이 바뀌면(체크, 밀린 학습 자동 미루기) 날짜 표시와 완료 상태를 다시 읽는다
  // (생성 중엔 스트리밍 결과가 화면을 채우는 중이라 건너뛰고, 보던 과목 블록은 그대로 둔다)
  useEffect(() => {
    if (!activeJobId) return
    const reload = async () => {
      if (generatingRef.current) return
      const { data, error } = await supabase
        .from('learning_todo')
        .select('id, tech_id, category, stage, content, detail, step_order, is_completed, techstack(name)')
        .eq('user_id', profile.id)
        .eq('job_id', activeJobId)
        .order('step_order', { ascending: true })
      if (error || generatingRef.current) return
      setTodos(data ?? [])
      loadSchedule((data ?? []).map((t) => t.id))
      setPlanTodos(await loadPlanTodos(activeJobId))
    }
    window.addEventListener('calendar-events-changed', reload)
    return () => window.removeEventListener('calendar-events-changed', reload)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeJobId])

  // 목표기업 블록을 직접 눌러야 열린다 — Compare.jsx와 같은 이유로 자동 오픈하지 않는다.
  useEffect(() => {
    loadTargets()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?.id])

  // 스트리밍(2026-10-24): 기술 하나의 학습 계획이 완성될 때마다 블록이 하나씩 나타난다 — 예전엔
  // 전부(10초 넘게) 끝나야 한꺼번에 보였다. 스트리밍 중 항목은 아직 DB에 저장 전이라 임시 id
  // ("tmp-")를 붙이고 체크를 막아두고, 마지막 "done"에서 저장된 목록(진짜 id)으로 바꾼다.
  const generate = async (jobId) => {
    // 학습 계획을 다시 만들면 예전 할 일이 지워지면서 거기서 만든 캘린더 일정도 같이 지워진다(cascade).
    if (
      Object.keys(scheduleByTodo).length > 0 &&
      !window.confirm('다시 생성하면 캘린더에 넣은 이 목표기업의 학습 일정도 지워져요. 계속할까요?')
    )
      return
    const requestId = ++requestIdRef.current
    const isCurrent = () => requestIdRef.current === requestId
    let tempSeq = 0
    const toTemp = (category, techName, stage, content) => ({
      id: `tmp-${tempSeq++}`,
      tech_id: null,
      category,
      stage,
      content,
      step_order: tempSeq,
      is_completed: false,
      techstack: { name: techName },
    })

    setGenerating(true)
    setGenerateError('')
    setTodos([])
    setActiveGroupKey(null) // 다시 만들면 내용이 바뀌니 블록 목록으로 돌아간다
    try {
      await postNdjson('/api/roadmap/learning/stream', { job_id: jobId, depth }, (event) => {
        if (!isCurrent()) return
        if (event.type === 'status') {
          setGenerateStatus(event.message ?? '')
        } else if (event.type === 'tech') {
          const items = (event.stages ?? []).flatMap((stage) =>
            (stage.todos ?? []).map((content) => toTemp('tech', event.techName, stage.stage ?? null, content))
          )
          setTodos((prev) => [...(prev ?? []), ...items])
        } else if (event.type === 'suggestions') {
          const items = [
            ...(event.certificates ?? []).map((c) => toTemp('certificate', '', null, c)),
            ...(event.projects ?? []).map((p) => toTemp('project', '', null, p)),
          ]
          setTodos((prev) => [...(prev ?? []), ...items])
        } else if (event.type === 'done') {
          setScheduleByTodo({}) // 예전 할 일과 함께 캘린더 일정도 지워졌다(cascade)
          window.dispatchEvent(new Event('calendar-events-changed'))
          setTodos(
            (event.todos ?? []).map((t) => ({
              id: t.id,
              tech_id: t.techId,
              category: t.category,
              stage: t.stage,
              content: t.content,
              detail: t.detail ?? '',
              step_order: t.stepOrder,
              is_completed: t.isCompleted,
              techstack: { name: t.techName },
            }))
          )
        }
      })
    } catch (e) {
      if (isCurrent()) setGenerateError(e.message)
    } finally {
      if (isCurrent()) {
        setGenerating(false)
        setGenerateStatus('')
      }
    }
  }

  const toggleTodo = async (todo) => {
    if (String(todo.id).startsWith('tmp-')) return // 아직 저장 전(스트리밍 중)인 항목
    const next = !todo.is_completed
    const setList = todo.study_plan_id ? setPlanTodos : setTodos // 공부 계획 할 일은 따로 들고 있다
    setList((prev) => prev.map((t) => (t.id === todo.id ? { ...t, is_completed: next } : t)))
    const { error } = await supabase.from('learning_todo').update({ is_completed: next }).eq('id', todo.id)
    if (error) {
      setList((prev) => prev.map((t) => (t.id === todo.id ? { ...t, is_completed: !next } : t)))
      setActionError(error.message)
      return
    }
    // 캘린더·오늘 할 학습·비교분석 공부계획 화면이 같은 행을 보므로 알린다(공부 계획 할 일만 — 예전 동작은 그대로)
    if (todo.study_plan_id) window.dispatchEvent(new Event('calendar-events-changed'))
  }

  const closeJobDetail = () => {
    requestIdRef.current += 1 // 진행 중인 생성 스트림의 남은 이벤트는 무시
    setGenerating(false)
    setActiveJobId(null)
    setTodos(null)
    setActiveGroupKey(null)
    setHasGap(false)
    setGenerateError('')
    setScheduleByTodo({})
    setScheduleOpen(false)
    setPlanTodos([])
  }

  // 브라우저 뒤로가기(2026-11-08, navHistory.js) — 목표기업 블록 → 과목 블록 → 체크리스트를 스택에 쌓는다
  useNavLayer('v.learning', activeJobId, (id) => (id == null ? closeJobDetail() : openTarget(id)), { ready: !!profile?.id })
  useNavLayer('v.learning.g', activeGroupKey, setActiveGroupKey)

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
  // 공통 과제(2026-11-07): 공고 업무를 본뜬 포트폴리오 과제 한 줄(category='project', stage='공통 과제') — 기술별 "과제" 단계가
  // 이 과제의 구성요소를 만든다. 자격증·프로젝트 아이디어(제안)와는 따로 맨 앞 블록으로 보여준다.
  const anchorItems = useMemo(
    () => (todos ?? []).filter((t) => t.category === 'project' && t.stage === '공통 과제'),
    [todos]
  )
  const projectItems = useMemo(
    () => (todos ?? []).filter((t) => t.category === 'project' && t.stage !== '공통 과제'),
    [todos]
  )

  // 비교분석에서 세운 공부 계획 — 계획(=기술) 하나당 블록 하나. 캘린더 날짜는 같이 읽어 온 calendar_event에서.
  const planBlocks = useMemo(() => {
    const map = new Map()
    for (const t of planTodos) {
      if (!map.has(t.study_plan_id)) map.set(t.study_plan_id, { name: t.study_plan?.item_name || '공부', items: [] })
      map.get(t.study_plan_id).items.push(t)
    }
    return [...map.entries()].map(([planId, { name, items }]) => ({
      key: `plan:${planId}`,
      label: `📘 ${name} 공부 계획`,
      items,
    }))
  }, [planTodos])
  const planDatesByTodo = useMemo(() => {
    const map = {}
    for (const t of planTodos) map[t.id] = (t.calendar_event ?? []).map((e) => e.event_date).sort()
    return map
  }, [planTodos])
  const datesOf = (todo) => (todo.study_plan_id ? planDatesByTodo[todo.id] : scheduleByTodo[todo.id])

  // 과목별 블록 목록 — 공부 계획 블록이 먼저, 그다음 기술명 하나당 블록 하나, 자격증/프로젝트는 있을 때만 블록 하나씩 더.
  const blocks = useMemo(() => {
    const list = [
      ...anchorItems.map((t) => ({ key: `anchor:${t.id}`, label: `🎯 공통 과제: ${t.content}`, items: [t] })),
      ...planBlocks,
      ...grouped.map(([techName, items]) => ({ key: `tech:${techName}`, label: techName, items })),
    ]
    if (certItems.length > 0) list.push({ key: 'certificate', label: '🎓 추천 자격증', items: certItems })
    if (projectItems.length > 0) list.push({ key: 'project', label: '🚀 추천 프로젝트 경험', items: projectItems })
    return list
  }, [anchorItems, planBlocks, grouped, certItems, projectItems])

  const activeBlock = blocks.find((b) => b.key === activeGroupKey)
  const activeTarget = targets?.find((t) => t.jobId === activeJobId)

  // 캘린더에 넣을 수 있는 건 기술 학습 할 일(기간이 붙어 있음)만 — 자격증/프로젝트 제안은 제외
  const techBlocks = useMemo(
    () =>
      blocks
        .filter((b) => b.key.startsWith('tech:'))
        .filter((b) => b.items.every((t) => !String(t.id).startsWith('tmp-'))),
    [blocks]
  )
  const scheduledRange = useMemo(() => {
    const dates = Object.values(scheduleByTodo).flat().sort()
    if (dates.length === 0) return ''
    const fmt = (key) => `${fromDateKey(key).getMonth() + 1}/${fromDateKey(key).getDate()}`
    return `${fmt(dates[0])} ~ ${fmt(dates[dates.length - 1])}`
  }, [scheduleByTodo])

  // 블록 상세(기술 하나) 안에서 "학습"/"실습"/"미니 프로젝트" 단계별로 다시 묶는다 —
  // stage가 없는(예전에 생성됐거나 자격증/프로젝트 블록) 경우엔 그냥 평평하게 보여준다.
  const activeBlockStages = useMemo(() => {
    const items = activeBlock?.items ?? []
    if (items.length === 0 || items.every((i) => !i.stage)) return null
    const map = new Map()
    for (const item of items) {
      const stage = item.stage || ''
      if (!map.has(stage)) map.set(stage, [])
      map.get(stage).push(item)
    }
    return [...map.entries()]
  }, [activeBlock])

  // 목표기업을 고른 상태 — 과목 블록 목록 또는 그중 하나의 상세를 보여준다. "뒤로"는
  // 목표기업 블록 목록으로 돌아간다(closeJobDetail).
  if (activeJobId) {
    return (
      <section className="panel cream roadmap">
        <div className="roadmap-topbar">
          <h2 className="roadmap-title">추천학습</h2>
          <div className="roadmap-topbar-controls">
            <button type="button" className="roadmap-back" onClick={closeJobDetail}>
              뒤로
            </button>
          </div>
        </div>

        {actionError && <p className="roadmap-error">{actionError}</p>}
        {generateError && <p className="roadmap-error">{generateError}</p>}

        <div className="roadmap-banner">
          {activeTarget?.companyName} · {activeTarget?.title}
        </div>

        {todos === null ? (
          <p className="roadmap-empty">불러오는 중...</p>
        ) : !hasGap && planBlocks.length === 0 ? (
          <p className="roadmap-empty">
            이 공고는 비교분석에서 뽑아둔 부족한 기술이 없어요. 먼저 "비교분석"에서 분석을 진행해보세요.
          </p>
        ) : generating && todos.length === 0 && planBlocks.length === 0 ? (
          <p className="roadmap-empty roadmap-loading">
            {generateStatus || '학습 계획을 만들고 있어요'}<LoadingDots />
          </p>
        ) : todos.length === 0 && planBlocks.length === 0 ? (
          <div className="learning-start">
            <p className="roadmap-empty">아직 학습 계획을 안 만들었어요.</p>
            <DepthPicker value={depth} onChange={setDepth} disabled={generating} />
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
            {activeBlockStages ? (
              activeBlockStages.map(([stage, items]) => (
                <div className="learning-stage" key={stage}>
                  {stage && <h4 className="learning-stage-title">{stage}</h4>}
                  <ul className="roadmap-steps">
                    {items.map((todo) => (
                      <li key={todo.id} className={todo.is_completed ? 'roadmap-step done' : 'roadmap-step'}>
                        <label>
                          <input
                            type="checkbox"
                            checked={todo.is_completed}
                            disabled={String(todo.id).startsWith('tmp-')}
                            onChange={() => toggleTodo(todo)}
                          />
                          <span>{todo.content}</span>
                          <ScheduleBadge dates={datesOf(todo)} />
                        </label>
                        <TodoDetail text={todo.detail} />
                        <LessonButton todo={todo} onOpenLesson={onOpenLesson} />
                      </li>
                    ))}
                  </ul>
                </div>
              ))
            ) : (
              <ul className="roadmap-steps">
                {activeBlock.items.map((todo) => (
                  <li key={todo.id} className={todo.is_completed ? 'roadmap-step done' : 'roadmap-step'}>
                    <label>
                      <input
                            type="checkbox"
                            checked={todo.is_completed}
                            disabled={String(todo.id).startsWith('tmp-')}
                            onChange={() => toggleTodo(todo)}
                          />
                      <span>{todo.content}</span>
                          <ScheduleBadge dates={datesOf(todo)} />
                    </label>
                    <TodoDetail text={todo.detail} />
                    <LessonButton todo={todo} onOpenLesson={onOpenLesson} />
                  </li>
                ))}
              </ul>
            )}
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

            {generating && (
              <p className="roadmap-empty roadmap-loading">
                {generateStatus || '나머지 학습 계획을 만들고 있어요'} ({grouped.length}개 기술 완료)<LoadingDots />
              </p>
            )}
            {planBlocks.length > 0 && (
              <p className="learning-schedule-status">
                📘 공부 계획은 비교분석에서 세운 것이에요. 다시 세우거나 지우는 건 비교분석의 "공부계획"에서 할 수 있어요.
              </p>
            )}

            {scheduledRange && (
              <p className="learning-schedule-status">
                📅 {scheduledRange} 캘린더에 학습 일정이 들어가 있어요. 캘린더에서 체크해도 여기 완료로 표시돼요.
              </p>
            )}
            {scheduleUnavailable && <p className="roadmap-error">{scheduleUnavailable}</p>}

            <div className="roadmap-detail-actions">
              <button
                type="button"
                onClick={() => setScheduleOpen(true)}
                disabled={generating || techBlocks.length === 0 || Boolean(scheduleUnavailable)}
              >
                📅 {scheduledRange ? '캘린더 일정 다시 넣기' : '캘린더에 학습 일정 넣기'}
              </button>
              {scheduledRange && (
                <button type="button" onClick={removeSchedule} disabled={generating}>
                  일정 빼기
                </button>
              )}
              {(hasGap || todos.length > 0) && (
                <button type="button" onClick={() => generate(activeJobId)} disabled={generating}>
                  {todos.length > 0 ? '다시 생성하기' : '추천학습 생성하기'}
                </button>
              )}
            </div>
            {(hasGap || todos.length > 0) && (
              <DepthPicker value={depth} onChange={setDepth} disabled={generating} label="다시 생성할 때 깊이" />
            )}

            {scheduleOpen && (
              <LearningScheduleModal
                profile={profile}
                techBlocks={techBlocks}
                allTodoIds={(todos ?? []).map((t) => t.id)}
                label={activeTarget ? `${activeTarget.companyName} · ${activeTarget.title}` : ''}
                onClose={() => setScheduleOpen(false)}
                onSaved={() => {
                  setScheduleOpen(false)
                  loadSchedule((todos ?? []).map((t) => t.id))
                }}
              />
            )}
          </>
        )}
      </section>
    )
  }

  // 목표기업을 아직 안 고른 상태 — 비교분석의 "목표기업 목록"과 같은 블록 목록.
  return (
    <section className="panel cream roadmap">
      <div className="roadmap-topbar">
        <h2 className="roadmap-title">추천학습</h2>
        <div className="roadmap-topbar-controls">
          <button type="button" className="roadmap-back" onClick={onBack}>
            뒤로
          </button>
        </div>
      </div>

      {actionError && <p className="roadmap-error">{actionError}</p>}

      {targets === null ? (
        <p className="roadmap-empty">불러오는 중...</p>
      ) : targets.length === 0 ? (
        <p className="roadmap-empty">
          아직 설정한 목표 기업이 없어요. "비교분석"에서 먼저 공고를 분석해보세요.
        </p>
      ) : (
        <div className="roadmap-target-list-section">
          <h3 className="roadmap-section-title">목표기업 목록</h3>
          <ul className="roadmap-target-list">
            {targets.map((t) => (
              <li key={t.jobId} className="roadmap-target-row">
                <button type="button" className="roadmap-target-body" onClick={() => openTarget(t.jobId)}>
                  <span className="roadmap-target-title">
                    {t.companyName} · {t.title}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}

// 할 일 설명(learning_todo.detail, 2026-11-07) — "목표: …", "왜 필요한가: …", "산출물: …", "완료 기준: …", "자료: URL" 줄.
// 자료 링크는 서버가 검증된 목록에서만 붙인 것(roadmap.py LEARNING_RESOURCES)이라 그대로 링크로 연다.
function TodoDetail({ text }) {
  if (!text) return null
  return (
    <div className="learning-todo-detail">
      {text.split('\n').map((line, i) => {
        const url = line.startsWith('자료: ') ? line.slice(4).trim() : ''
        return url.startsWith('https://') ? (
          <p key={i}>
            자료:{' '}
            <a href={url} target="_blank" rel="noreferrer">
              {url}
            </a>
          </p>
        ) : (
          <p key={i}>{line}</p>
        )
      })}
    </div>
  )
}

// 할 일 옆에 캘린더에 들어간 날짜를 작게 보여준다("📅 10/26~10/27").
function ScheduleBadge({ dates }) {
  if (!dates?.length) return null
  const fmt = (key) => `${fromDateKey(key).getMonth() + 1}/${fromDateKey(key).getDate()}`
  const first = fmt(dates[0])
  const last = fmt(dates[dates.length - 1])
  return <span className="learning-schedule-badge">📅 {first === last ? first : `${first}~${last}`}</span>
}

// 학습 상세보기의 이 할 일 수업 노트로(2026-11-16). 스트리밍 중 임시 항목(tmp-)은 아직 DB에 없어서 안 그린다.
function LessonButton({ todo, onOpenLesson }) {
  if (!onOpenLesson || String(todo.id).startsWith('tmp-')) return null
  return (
    <button type="button" className="lesson-open-link" onClick={() => onOpenLesson(todo.id)}>
      📖 수업 노트 보기
    </button>
  )
}
