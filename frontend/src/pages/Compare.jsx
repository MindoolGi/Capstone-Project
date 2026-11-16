import { useEffect, useRef, useState } from 'react'
import { useNavLayer } from '../navHistory.js'
import { supabase } from '../supabaseClient'
import { springFetch } from '../springApi.js'
import { postNdjson } from '../ndjsonStream.js'
import { splitComment } from '../commentSections.js'
import { CALENDAR_CHANGED, TARGETS_CHANGED } from '../learningAgenda.js'
import { createStudyPlan, deleteStudyPlan } from '../studyPlanApi.js'
import {
  completionUpdates,
  isMissingPlanColumns,
  loadJobStudyPlans,
  planKey,
  plansByTech,
  setPlanTodoDone,
} from '../jobStudyPlans.js'
import { JobStudyPlanList, StudyPlanSetupModal } from './CompareStudyPlans.jsx'
import './Roadmap.css'

// Gemini 응답을 기다리는 동안 보여줄 점 3개짜리 타이핑 인디케이터 — Roadmap.css의
// .roadmap-loading-dots 애니메이션을 그려주는 마크업만 담당한다.
function LoadingDots() {
  return (
    <span className="roadmap-loading-dots">
      <span />
      <span />
      <span />
    </span>
  )
}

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
// 기술별 공부 계획(2026-11-04, 사용자 요청): "이러한 학습을 추천해요"의 부족한 기술은 체크 대신 "공부 계획 세우기" 버튼 —
// 누르면 공부 요일·시간을 묻는 창이 뜨고, 그 공고 업무에 맞춘 단계별 할 일을 만들어 캘린더에 넣는다(jobStudyPlans.js).
// "공부계획" 버튼은 이 공고에서 세운 계획들을 계획 설명·할 일 설명·날짜와 함께 보여준다. 로드맵 완료(완료율)는 계획의 할 일을
// 다 끝냈는지로 자동으로 맞춘다(계획이 없는 기술은 예전에 체크한 값 그대로).
export default function Compare({ profile, openJobId, onOpenJobIdConsumed, onBack, onGoCalendar, onOpenLesson }) {
  const [targets, setTargets] = useState(null) // null=로딩 중, [] = 아직 없음
  const [activeJobId, setActiveJobId] = useState(null)
  const [steps, setSteps] = useState(null)
  const [explanation, setExplanation] = useState('')
  // 공고에 요구 기술(jobtech) 데이터 자체가 없는 경우("다 갖췄다"가 아니라 "비교할 데이터가
  // 없다")와 진짜로 다 갖춘 경우를 구분하기 위한 값 — roadmap_summary에 같이 저장돼 있어서
  // 기존 로드맵을 다시 열 때도 정확히 복원된다.
  const [hasRequirements, setHasRequirements] = useState(true)
  // 내 스펙(마스터 풀)엔 있지만 선택한 이력서엔 안 넣은 요구 기술 — 배울 게 아니라 이력서에
  // 넣으면 되는 거라 "학습 추천" 체크리스트와 따로 안내만 한다(2026-10-14).
  const [missingInResume, setMissingInResume] = useState([])
  const [ownedTechs, setOwnedTechs] = useState([]) // 공고 요구 기술 중 이미 가진 것 — 체크된 채로 표시
  const [actionError, setActionError] = useState('')

  // 기술별 공부 계획 — detailView: 'analysis'(비교분석) | 'plans'(공부계획 목록)
  const [detailView, setDetailView] = useState('analysis')
  const [plans, setPlans] = useState(null) // null = 불러오는 중
  const [plansError, setPlansError] = useState('')
  const [planTech, setPlanTech] = useState(null) // 계획 세우기 창을 띄운 기술 이름, null = 닫힘
  const [planBusy, setPlanBusy] = useState(false)
  const [planError, setPlanError] = useState('')
  const [focusPlan, setFocusPlan] = useState(null) // 공부계획 목록에서 스크롤해 보여줄 기술

  // 어떤 이력서(부분집합) 기준으로 분석할지 — null이면 유저 전체 마스터 풀을 본다(기존
  // 동작, 이력서가 아직 없는 경우 등). resumes는 이력서 목록(선택용), selectedResumeId는
  // 지금 선택돼 있는 값 — 새 목표기업을 추가할 때도, 기존 걸 다시 분석할 때도 이 값을
  // 그대로 /api/roadmap에 보낸다.
  const [resumes, setResumes] = useState([])
  const [selectedResumeId, setSelectedResumeId] = useState(null)

  const [keyword, setKeyword] = useState('')
  const [debouncedKeyword, setDebouncedKeyword] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [generating, setGenerating] = useState(false)
  const [generateError, setGenerateError] = useState('')
  const requestIdRef = useRef(0)

  // "내 스펙에 맞는 추천 공고" — match.py(적합도 계산)의 결과를 정렬 순서로만 쓴다.
  // 점수는 API 응답엔 있지만 화면엔 절대 숫자로 안 보여준다(CLAUDE.md 6번 "적합도 점수
  // 비노출" 결정) — 대신 "내 스펙과 일치하는 기술"을 보여준다(챗봇 공고 카드와 같은 방식).
  // null = 아직 불러오는 중, [] = 계산된 결과 없음.
  const [recommendations, setRecommendations] = useState(null)
  const [recommending, setRecommending] = useState(false)
  const [recommendError, setRecommendError] = useState('')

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

    // Spring Boot GET /jobs?keyword= — 공고 제목/회사명 부분일치, 마감 안 된 공고만.
    // (회사명은 PostgREST or()로 바로 못 걸러서 서버가 회사 id를 먼저 찾는 2단계로 처리)
    async function search() {
      try {
        const data = await springFetch(`/jobs?keyword=${encodeURIComponent(debouncedKeyword)}&size=8`)
        if (!cancelled) setSearchResults(data?.items ?? [])
      } catch (e) {
        if (!cancelled) console.error('공고 검색 실패:', e)
      }
    }

    search()
    return () => {
      cancelled = true
    }
  }, [debouncedKeyword])

  // match.py는 chat.py/roadmap.py처럼 Supabase 로그인 토큰으로 사용자를 확인한다.
  const matchFetch = async (path, options = {}) => {
    const { data: sessionData } = await supabase.auth.getSession()
    const res = await fetch(path, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${sessionData.session?.access_token ?? ''}`,
      },
    })
    const body = await res.json().catch(() => null)
    if (!res.ok) {
      throw new Error(typeof body?.detail === 'string' ? body.detail : `추천 공고를 불러오지 못했어요. (HTTP ${res.status})`)
    }
    return body ?? []
  }

  // 화면에 들어오면 예전에 계산해둔 결과(matchresult)만 가볍게 읽는다 — 매번 새로 계산하면
  // 공고 30건을 임베딩해야 해서 느리고 Gemini 한도도 금방 찬다. 새로 계산은 버튼으로만.
  useEffect(() => {
    if (!profile?.id) return
    matchFetch('/api/match/top?size=10')
      .then(setRecommendations)
      .catch((e) => {
        setRecommendations([])
        setRecommendError(e.message)
      })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?.id])

  const refreshRecommendations = async () => {
    setRecommending(true)
    setRecommendError('')
    try {
      const list = await matchFetch('/api/match', { method: 'POST', body: JSON.stringify({}) })
      setRecommendations(list)
    } catch (e) {
      setRecommendError(e.message)
    } finally {
      setRecommending(false)
    }
  }

  // 이력서 목록은 한 번만 불러와서 선택지로 쓴다 — 기본 이력서(is_default)가 있으면 그걸,
  // 없으면 가장 먼저 만든 이력서를 처음 선택값으로 깔아둔다(Dashboard.jsx "내 커리어"와
  // 같은 기본값 규칙).
  useEffect(() => {
    if (!profile?.id) return
    springFetch('/resume')
      .then((data) => {
        const list = data ?? []
        setResumes(list)
        const defaultResume = list.find((r) => r.is_default) ?? list[0]
        setSelectedResumeId((prev) => prev ?? defaultResume?.id ?? null)
      })
      .catch((e) => setActionError(e.message))
  }, [profile?.id])

  // Spring Boot GET /roadmap/jobs — 공고별 완료/전체 스텝 수(실제 집계값)까지 묶어서 준다.
  const loadTargets = async () => {
    if (!profile?.id) return
    try {
      const list = (await springFetch('/roadmap/jobs')) ?? []
      setTargets(list)
      window.dispatchEvent(new Event(TARGETS_CHANGED)) // 사이드바 목표기업 목록도 같이 맞춘다
      return list
    } catch (e) {
      setActionError(e.message)
    }
  }

  useEffect(() => {
    if (openJobId) {
      // 사이드바 선택 바(이미 만든 목표기업) 또는 챗봇 공고 카드(처음 보는 공고일 수도 있음,
      // 2026-10-24)에서 특정 공고를 골라서 들어온 경우 — 그 공고를 바로 연다. 처음 보는 공고면
      // openTarget이 기본 이력서 기준으로 새 비교분석을 만든다(= 목표기업 추가).
      loadTargets().then(() => openTarget(openJobId))
      onOpenJobIdConsumed?.()
      return
    }

    // 사이드바 선택 없이 그냥 들어온 경우엔 목록만 불러오고 자동으로 열지 않는다 — 사용자가
    // "목표기업 목록"에서 직접 블록을 눌러야 그 분석이 펼쳐진다.
    loadTargets()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?.id, openJobId])

  // 목표기업을 열 때마다 매번 자동으로 다시 분석한다(사용자 요청: "매번 다시 분석을 누르기
  // 귀찮은데 매번 들어갈때마다 분석하게 해주라") — 캐시된 예전 결과만 보여주면 그 사이
  // "경력 수정"에서 기술을 추가해도 반영이 안 돼서 "스펙에 AWS를 추가했는데 비교분석이
  // 인식을 못 한다"처럼 보이는 문제가 생긴다(버그라기보다 캐시가 안 새로고침된 것 —
  // 실제로 추가한 기술이 이 목표기업에 연결된 이력서에도 포함돼 있는지는 확인 필요).
  // 어떤 이력서로 분석했었는지는 그대로 유지해야 하니 resume_id만 먼저 가볍게 조회하고
  // 그 값으로 generate를 호출한다(완료 체크는 generate_roadmap이 같은 기술이면 이어감).
  const openTarget = async (jobId) => {
    setActiveJobId(jobId)
    setDetailView('analysis')
    setPlans(null)
    loadPlans(jobId)
    setExplanation('')
    setHasRequirements(true)
    setMissingInResume([])
    setOwnedTechs([])
    setSteps(null)
    setActionError('')

    const { data: summaryRow } = await supabase
      .from('roadmap_summary')
      .select('resume_id')
      .eq('user_id', profile.id)
      .eq('job_id', jobId)
      .maybeSingle()

    // 이미 분석한 공고면 그때 고른 이력서 그대로, 처음 보는 공고(챗봇 카드에서 바로 온 경우 등)면
    // 검색해서 추가할 때와 같이 기본 이력서 기준 — 이력서 목록은 비동기로 따로 불러와서 아직 state에
    // 없을 수 있어 여기서 직접 확인한다.
    const resumeId = summaryRow ? summaryRow.resume_id ?? null : await defaultResumeId()
    await generate(jobId, resumeId)
  }

  const defaultResumeId = async () => {
    if (selectedResumeId) return selectedResumeId
    try {
      const list = (await springFetch('/resume')) ?? []
      return (list.find((r) => r.is_default) ?? list[0])?.id ?? null
    } catch {
      return null
    }
  }

  // resumeIdOverride를 안 주면 지금 드롭다운에 선택된 값(selectedResumeId)을 그대로 쓴다 —
  // 드롭다운 onChange에서는 state 갱신이 비동기라 그 자리에서 바로 못 읽으니 override로 넘긴다.
  // force=true("다시 분석하기" 버튼)면 항상 Gemini로 새로 분석한다. 그 밖의 경우엔 서버가 지난번과
  // 입력(공고 요구 기술·내 기술·이력서·자기소개·프로젝트)이 같으면 저장된 결과를 바로 돌려준다
  // — 목표기업을 열 때마다 매번 2~16초씩 재분석하던 것을 바꾼 것(2026-10-24 속도 개선).
  const generate = async (jobId, resumeIdOverride, { force = false } = {}) => {
    const resumeId = resumeIdOverride !== undefined ? resumeIdOverride : selectedResumeId
    // 스트리밍(2026-10-24): 부족한 기술 체크리스트가 먼저 거의 바로 오고, 설명(COMMENT)은 Gemini가
    // 쓰는 대로 조각조각 붙는다. 기다리는 동안 다른 목표기업으로 나가면(closeDetail) 늦게 온
    // 이벤트가 화면을 덮어쓰지 않게 요청 번호로 막는다.
    const requestId = ++requestIdRef.current
    const isCurrent = () => requestIdRef.current === requestId
    setGenerating(true)
    setGenerateError('')
    try {
      await postNdjson('/api/roadmap/stream', { job_id: jobId, resume_id: resumeId, force }, (event) => {
        if (!isCurrent()) return
        if (event.type === 'steps') {
          setActiveJobId(jobId)
          if (plansJobRef.current !== jobId) loadPlans(jobId) // 검색·추천에서 바로 추가한 공고(openTarget을 안 거침)
          setHasRequirements(event.hasRequirements)
          setMissingInResume(event.missingInResume ?? [])
          setOwnedTechs(event.ownedTechs ?? [])
          setSelectedResumeId(event.resumeId ?? null)
          setSteps(
            (event.steps ?? []).map((s) => ({
              id: s.id,
              step_order: s.stepOrder,
              is_completed: s.isCompleted,
              techstack: { name: s.techName },
            }))
          )
          setExplanation('')
          loadTargets() // 처음 추가하는 공고면 체크리스트가 방금 저장돼서 목록/배너에 바로 보이게
        } else if (event.type === 'text') {
          setExplanation((prev) => prev + event.delta)
        } else if (event.type === 'done') {
          setExplanation(event.explanation)
        }
      })
      if (!isCurrent()) return
      setKeyword('')
      await loadTargets()
    } catch (e) {
      if (isCurrent()) setGenerateError(e.message)
    } finally {
      if (isCurrent()) setGenerating(false)
    }
  }

  // 이 공고에서 세운 기술별 공부 계획 — 요청 번호로 늦게 온 다른 공고 결과가 덮어쓰지 않게 한다
  const plansJobRef = useRef(null)
  const loadPlans = async (jobId) => {
    plansJobRef.current = jobId
    setPlansError('')
    try {
      const list = await loadJobStudyPlans(profile.id, jobId)
      if (plansJobRef.current === jobId) setPlans(list)
    } catch (e) {
      if (plansJobRef.current !== jobId) return
      setPlans([])
      setPlansError(
        isMissingPlanColumns(e)
          ? '공부 계획을 쓰려면 DB에 docs/supabase_schema.sql 29번을 먼저 적용해야 해요.'
          : `공부 계획을 불러오지 못했어요: ${e.message}`
      )
    }
  }

  // 캘린더·오늘 할 학습에서 할 일을 체크하면 계획 진행도 다시 읽는다
  useEffect(() => {
    if (!activeJobId) return
    const reload = () => loadPlans(activeJobId)
    window.addEventListener(CALENDAR_CHANGED, reload)
    return () => window.removeEventListener(CALENDAR_CHANGED, reload)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeJobId])

  // 로드맵 완료(완료율)를 계획 진행과 맞춘다 — 계획의 할 일을 다 끝낸 기술 = 완료(jobStudyPlans.completionUpdates)
  useEffect(() => {
    if (!steps || !plans || plansJobRef.current !== activeJobId) return
    const updates = completionUpdates(steps, plans)
    if (updates.length === 0) return
    const done = new Map(updates.map((u) => [u.id, u.completed]))
    setSteps((prev) => prev.map((s) => (done.has(s.id) ? { ...s, is_completed: done.get(s.id) } : s)))
    Promise.all(
      updates.map((u) => springFetch(`/roadmap/${u.id}/complete`, { method: 'PATCH', body: { completed: u.completed } }))
    )
      .then(() => loadTargets())
      .catch((e) => setActionError(e.message))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [steps, plans, activeJobId])

  const submitPlan = async (choice) => {
    setPlanBusy(true)
    setPlanError('')
    try {
      await createStudyPlan(
        profile.id,
        { goal: `${activeTarget?.companyName ?? ''} · ${activeTarget?.title ?? ''}`, items: [{ kind: 'tech', name: planTech }], jobId: activeJobId },
        choice
      )
      await loadPlans(activeJobId)
      setFocusPlan(planTech)
      setPlanTech(null)
      setDetailView('plans') // 방금 만든 계획을 바로 보여준다
    } catch (e) {
      setPlanError(e.message)
    } finally {
      setPlanBusy(false)
    }
  }

  const togglePlanTodo = async (todo) => {
    const flip = (done) =>
      setPlans((prev) =>
        prev.map((p) => {
          const stages = p.stages.map((s) => ({ ...s, todos: s.todos.map((t) => (t.id === todo.id ? { ...t, done } : t)) }))
          const count = stages.flatMap((s) => s.todos).filter((t) => t.done).length
          return { ...p, stages, done: count, complete: p.total > 0 && count === p.total }
        })
      )
    flip(!todo.done)
    try {
      await setPlanTodoDone(todo.id, !todo.done)
    } catch (e) {
      flip(todo.done)
      setPlansError(`완료 표시를 저장하지 못했어요: ${e.message}`)
    }
  }

  const removePlan = async (plan) => {
    if (!window.confirm(`"${plan.name}" 공부 계획을 삭제할까요? 캘린더에 넣은 학습 일정도 같이 삭제돼요.`)) return
    try {
      await deleteStudyPlan(plan.id)
    } catch (e) {
      setPlansError(`계획을 삭제하지 못했어요: ${e.message}`)
      return
    }
    loadPlans(activeJobId)
  }

  const openPlanSetup = (techName) => {
    setPlanError('')
    setPlanTech(techName)
  }

  const showPlan = (techName) => {
    setFocusPlan(techName)
    setDetailView('plans')
  }

  const deleteTarget = async (jobId, label) => {
    if (!window.confirm(`"${label}" 목표기업을 삭제할까요? 체크리스트·추천학습 계획·캘린더 학습 일정도 같이 삭제돼요.`)) return
    try {
      await springFetch(`/roadmap/${jobId}`, { method: 'DELETE' })
    } catch (e) {
      setActionError(e.message)
      return
    }
    window.dispatchEvent(new Event(CALENDAR_CHANGED)) // 지워진 학습 일정이 캘린더·오늘 할 학습에서도 빠지게
    await loadTargets()
    // 보고 있던 분석을 지운 경우엔 목록으로 돌아간다 — 다른 목표기업을 자동으로 열지 않고,
    // 사용자가 "목표기업 목록"에서 직접 다시 골라야 열린다.
    if (activeJobId === jobId) closeDetail()
  }

  const closeDetail = () => {
    requestIdRef.current += 1 // 진행 중인 분석 스트림의 남은 이벤트는 무시
    setGenerating(false)
    setActiveJobId(null)
    setSteps(null)
    setExplanation('')
    setDetailView('analysis')
    setPlans(null)
    setPlanTech(null)
    plansJobRef.current = null
  }

  // 브라우저 뒤로가기(2026-11-08, navHistory.js) — 목록 → 목표기업 상세 → 공부계획을 스택에 쌓는다.
  // 상세로 되돌아올 땐 openTarget(입력이 같으면 저장된 분석을 바로 재사용)으로 다시 연다.
  useNavLayer('v.compare', activeJobId, (id) => (id == null ? closeDetail() : openTarget(id)), { ready: !!profile?.id })
  useNavLayer('v.compare.d', detailView, setDetailView, { def: 'analysis' })

  const activeTarget = targets?.find((t) => t.jobId === activeJobId)
  const planMap = plansByTech(plans)

  // 이미 목표기업으로 추가한 공고는 추천에서 빼고 상위 5개만 보여준다.
  const targetJobIds = new Set((targets ?? []).map((t) => t.jobId))
  const visibleRecommendations = (recommendations ?? []).filter((j) => !targetJobIds.has(j.job_id)).slice(0, 5)
  const completionPct =
    activeTarget && activeTarget.total > 0 ? Math.round((activeTarget.completed / activeTarget.total) * 100) : null

  // "이 이력서를 냈을 때" 기준으로 분석하기 위한 선택 — 바꾸는 즉시(상세 화면에서는) 그
  // 이력서로 다시 분석한다. 목록 화면(새 목표기업 추가)에서는 다음에 검색 결과를 클릭할 때
  // 반영된다. 이력서가 하나도 없으면 전체 마스터 풀만 쓸 수 있어서 드롭다운 자체를 숨긴다.
  const resumeSelect = resumes.length > 0 && (
    <label className="roadmap-resume-select">
      <span>이력서</span>
      <select
        value={selectedResumeId ?? ''}
        onChange={(e) => {
          const id = e.target.value === '' ? null : Number(e.target.value)
          setSelectedResumeId(id)
          if (activeJobId) generate(activeJobId, id)
        }}
        disabled={generating}
      >
        <option value="">전체 보유 스펙 (이력서 미지정)</option>
        {resumes.map((r) => (
          <option key={r.id} value={r.id}>
            {r.title}
            {r.is_default ? ' (기본)' : ''}
          </option>
        ))}
      </select>
    </label>
  )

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
            {resumeSelect}
            <button type="button" className="roadmap-back" onClick={closeDetail}>
              뒤로
            </button>
          </div>
        </div>

        {actionError && <p className="roadmap-error">{actionError}</p>}
        {generateError && <p className="roadmap-error">{generateError}</p>}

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

        {detailView === 'plans' ? (
          <JobStudyPlanList
            plans={plans}
            error={plansError}
            focusName={focusPlan}
            onToggleTodo={togglePlanTodo}
            onReplan={openPlanSetup}
            onDelete={removePlan}
            onGoCalendar={onGoCalendar}
            onOpenLesson={onOpenLesson}
          />
        ) : (
        <div className="roadmap-card">
          <div className="roadmap-card-head">
            <span className="roadmap-card-icon">📋</span>
            <span>이러한 학습을 추천해요!</span>
          </div>

          <div className="roadmap-card-body">
            <div className="roadmap-checklist-col">
              {steps === null ? (
                <p className="roadmap-empty roadmap-loading">
                  분석 중이에요<LoadingDots />
                </p>
              ) : steps.length === 0 && !hasRequirements ? (
                <p className="roadmap-empty">
                  이 공고는 요구 기술 정보가 등록돼 있지 않아서 비교 분석을 할 수 없어요. 다른 공고를 선택해보세요.
                </p>
              ) : (
                <>
                  {steps.length === 0 && (
                    <p className="roadmap-empty">
                      {missingInResume.length > 0
                        ? '새로 배워야 할 기술은 없어요! 아래 기술만 이력서에 넣어보세요.'
                        : '이미 요구 기술을 모두 갖추고 계세요! 🎉'}
                    </p>
                  )}
                  {/* 배울 기술(공부 계획 버튼) 다음에, 이미 가진 요구 기술을 숨기지 않고 체크된 채로 보여준다(2026-10-25 사용자
                      요청) — 공고가 요구하는 전체 중 무엇을 갖췄는지 한눈에. 보유 항목은 내 스펙에서 오는 거라 여기선 못 바꾼다. */}
                  <ul className="roadmap-steps">
                    {/* 부족한 기술 — 체크 대신 공부 계획(2026-11-04). 계획이 있으면 진행 상황과 "계획 보기" */}
                    {steps.map((step) => {
                      const name = step.techstack?.name ?? ''
                      const plan = planMap.get(planKey(name))
                      return (
                        <li key={step.id} className={`roadmap-step plan${step.is_completed ? ' done' : ''}`}>
                          <span className="roadmap-plan-name">{name}</span>
                          {plan ? (
                            <>
                              <span className="roadmap-plan-badge">
                                {plan.complete ? '✅ 학습 완료' : `공부 중 ${plan.done}/${plan.total}`}
                              </span>
                              <button type="button" className="roadmap-plan-button filled" onClick={() => showPlan(name)}>
                                계획 보기
                              </button>
                            </>
                          ) : (
                            <>
                              {step.is_completed && <span className="roadmap-plan-badge">완료</span>}
                              <button
                                type="button"
                                className="roadmap-plan-button"
                                onClick={() => openPlanSetup(name)}
                                disabled={plans === null || Boolean(plansError) || String(step.id).startsWith('tmp-')}
                              >
                                📘 공부 계획 세우기
                              </button>
                            </>
                          )}
                        </li>
                      )
                    })}
                    {ownedTechs.map((name) => (
                      <li key={`owned-${name}`} className="roadmap-step owned">
                        <label title="내 스펙(경력 수정)에 있는 기술이에요">
                          <input type="checkbox" checked readOnly disabled />
                          <span>{name}</span>
                          <span className="roadmap-owned-badge">
                            {missingInResume.includes(name) ? '보유 · 이력서에 없음' : '보유'}
                          </span>
                        </label>
                      </li>
                    ))}
                  </ul>
                </>
              )}
              {steps !== null && missingInResume.length > 0 && (
                <p className="roadmap-resume-hint">
                  💡 내 스펙에 있지만 이 이력서엔 빠진 기술: <b>{missingInResume.join(', ')}</b> — 이력서에 추가해보세요.
                </p>
              )}
              {plansError && <p className="roadmap-resume-hint">{plansError}</p>}
            </div>

            <div className="roadmap-comment-col">
              <div className="roadmap-comment-label">COMMENT</div>
              {explanation ? (
                <div className="roadmap-comment-text">
                  {splitComment(explanation).map((line, i) =>
                    line.type === 'heading' ? (
                      <h4 key={i} className="roadmap-comment-heading">
                        {line.text}
                      </h4>
                    ) : (
                      <p key={i} className="roadmap-comment-line">
                        {line.text}
                      </p>
                    )
                  )}
                </div>
              ) : generating ? (
                <p className="roadmap-comment-placeholder roadmap-loading">
                  분석 코멘트를 쓰고 있어요<LoadingDots />
                </p>
              ) : (
                <p className="roadmap-comment-placeholder">아직 분석 결과가 없어요. "다시 분석하기"를 눌러주세요.</p>
              )}
            </div>
          </div>
        </div>
        )}

        {/* steps===null일 때 이미 위 체크리스트 자리에 같은 로딩 표시가 떠서, 여기선
            "다시 분석하기"로 기존 내용이 남아있는 상태에서 재생성할 때만 보여준다 —
            둘 다 뜨면 로딩 표시가 중복돼 보인다. */}
        {generating && steps !== null && (
          <p className="roadmap-empty roadmap-loading">
            다시 분석 중이에요<LoadingDots />
          </p>
        )}

        <div className="roadmap-detail-actions">
          {detailView === 'plans' ? (
            <button type="button" onClick={() => setDetailView('analysis')}>
              ← 비교분석으로
            </button>
          ) : (
            <button type="button" onClick={() => generate(activeJobId, undefined, { force: true })} disabled={generating}>
              다시 분석하기
            </button>
          )}
          <button
            type="button"
            className={detailView === 'plans' ? 'active' : undefined}
            onClick={() => {
              setFocusPlan(null)
              setDetailView('plans')
            }}
          >
            📘 공부계획{plans?.length ? ` (${plans.length})` : ''}
          </button>
          <button
            type="button"
            className="roadmap-delete"
            onClick={() => deleteTarget(activeJobId, `${activeTarget?.companyName} · ${activeTarget?.title}`)}
          >
            삭제
          </button>
        </div>

        {planTech && (
          <StudyPlanSetupModal
            techName={planTech}
            replacing={planMap.has(planKey(planTech))}
            busy={planBusy}
            error={planError}
            onSubmit={submitPlan}
            onClose={() => setPlanTech(null)}
          />
        )}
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
        {resumeSelect}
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

      <div className="roadmap-search">
        <div className="roadmap-recommend-head">
          <h3 className="roadmap-section-title">내 스펙에 맞는 추천 공고</h3>
          <button
            type="button"
            className="roadmap-recommend-refresh"
            onClick={refreshRecommendations}
            disabled={recommending || generating}
          >
            {recommending ? '찾는 중...' : recommendations?.length ? '다시 찾기' : '추천 공고 찾기'}
          </button>
        </div>
        <p className="roadmap-recommend-hint">
          보유 기술·프로젝트·경력을 공고와 비교해서 잘 맞는 순서로 보여줘요. 누르면 바로 목표기업으로 추가돼요.
        </p>
        {recommending ? (
          <p className="roadmap-empty roadmap-loading">
            공고를 비교하는 중이에요<LoadingDots />
          </p>
        ) : recommendations === null ? (
          <p className="roadmap-empty">불러오는 중...</p>
        ) : visibleRecommendations.length === 0 ? (
          <p className="roadmap-empty">
            {recommendations.length === 0
              ? '아직 찾아본 추천 공고가 없어요. "추천 공고 찾기"를 눌러보세요.'
              : '추천 공고가 전부 이미 목표기업에 있어요.'}
          </p>
        ) : (
          <ul className="roadmap-search-results">
            {visibleRecommendations.map((job) => (
              <li key={job.job_id}>
                <button
                  type="button"
                  className="roadmap-recommend-item"
                  onClick={() => generate(job.job_id)}
                  disabled={generating}
                >
                  <span className="roadmap-search-title">{job.title}</span>
                  <span className="roadmap-search-company">{job.companyName}</span>
                  {job.matchedTechNames?.length > 0 && (
                    <span className="roadmap-recommend-match">내 스펙과 일치: {job.matchedTechNames.join(', ')}</span>
                  )}
                </button>
              </li>
            ))}
          </ul>
        )}
        {recommendError && <p className="roadmap-error">{recommendError}</p>}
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

      {generating && (
        <p className="roadmap-empty roadmap-loading">
          분석 중이에요<LoadingDots />
        </p>
      )}
    </section>
  )
}
