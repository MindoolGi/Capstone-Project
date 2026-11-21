import { useEffect, useRef, useState } from 'react'
import { supabase } from '../supabaseClient'
import { springFetch } from '../springApi.js'
import { runLearningCatchUp } from '../learningCatchUp.js'
import { TARGETS_CHANGED } from '../learningAgenda.js'
import MyPage from './MyPage.jsx'
import AdminJobs from './AdminJobs.jsx'
import SpecPool from './SpecPool.jsx'
import Compare from './Compare.jsx'
import RecommendedLearning from './RecommendedLearning.jsx'
import LearningDetail from './LearningDetail.jsx'
import Calendar from './Calendar.jsx'
import TodayChecklist, { TodayLearningSummary } from './TodayChecklist.jsx'
import ChatStudyWidget from './ChatStudyWidgets.jsx'
import ChatbotButton from '../components/ChatbotButton.jsx'
import AiQuotaModal from '../components/AiQuotaModal.jsx'
import WithdrawModal from './WithdrawModal.jsx'
import {
  AwardIcon,
  BriefcaseIcon,
  ChecklistIcon,
  CodeIcon,
  DatabaseIcon,
  FolderIcon,
  RouteIcon,
  SparkIcon,
  TargetIcon,
  UserIcon,
} from '../components/uiIcons.jsx'
import { reportQuota } from '../aiQuota.js'
import { createStudyPlan, deleteStudyPlan, requestStudySetup, studyDoneAnswer } from '../studyPlanApi.js'
import { shortDate, weekdaysLabel } from '../studySchedule.js'
import { COMPACT_QUERY, useMediaQuery } from '../useIsMobile.js'
import { useNavLayer } from '../navHistory.js'
import logoImage from '../assets/FutureDriveLogo.png'
import './Dashboard.css'

const MENU = [
  {
    // 그룹 제목("내 정보") 자체는 눌러도 아무 데도 안 가고, 마이페이지는 하위 "정보 수정"으로만 들어간다
    label: '내 정보',
    Icon: UserIcon,
    items: [
      { label: '정보 수정', view: 'mypage' },
      { label: '경력 수정', view: 'career' },
      { label: '이력서 업로드', action: 'resume-list' },
      // 데스크톱은 오른쪽 패널이 항상 요약을 보여주고 있어서 아무 동작 안 함, 모바일에선 "요약" 탭으로 이동
      { label: '간단 요약', action: 'summary' },
    ],
  },
  {
    label: '취업 로드맵',
    Icon: RouteIcon,
    // 학습 상세보기(2026-11-16) — 공부 계획·추천학습의 할 일을 과목별 강의 계획표 + 차시 수업 노트로
    items: [
      { label: '비교분석', view: 'compare' },
      { label: '추천학습', view: 'learning' },
      { label: '학습 상세보기', view: 'lessons' },
    ],
  },
  {
    label: 'TO-DO LIST',
    Icon: ChecklistIcon,
    items: [{ label: '캘린더', view: 'calendar' }, { label: '체크리스트', view: 'checklist' }],
  },
  { label: '채용공고 DB', Icon: DatabaseIcon, view: 'admin-jobs', items: [] },
]

// 채팅 첫 화면의 추천 질문(2026-11-12) — 누르면 입력칸에 채워만 준다(바로 보내지 않음, 고쳐서 보낼 수 있게)
const SUGGESTED_QUESTIONS = [
  '내 스펙에 맞는 신입 공고 찾아줘',
  '백엔드 개발자가 되려면 뭘 준비해야 해?',
  '서울 데이터 분석가 공고 보여줘',
]

const DEFAULT_BIO = '이곳에 자기소개를 해주세요!'

// 챗봇 API(frontend/api/chat.py, FastAPI)에 질문을 보내고 답변을 받는다. 배포에선 Vercel이
// 같은 도메인의 /api/chat 함수로, 로컬에선 vite.config.js 프록시가 로컬 서버로 연결해준다.
// 로그인 토큰을 같이 보내서 서버가 로그인 유저인지 확인한다.
async function requestChatAnswer(message, history) {
  const { data } = await supabase.auth.getSession()
  const res = await fetch('/api/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${data.session?.access_token ?? ''}`,
    },
    body: JSON.stringify({ message, history }),
  })
  const body = await res.json().catch(() => null)
  if (!res.ok) {
    reportQuota(body?.quota) // Gemini 사용량 한도면 "언제 다시 쓸 수 있는지" 팝업
    throw new Error(
      typeof body?.detail === 'string'
        ? body.detail
        : `챗봇 서버에 연결하지 못했어요. 잠시 후 다시 시도해주세요. (HTTP ${res.status})`
    )
  }
  return { answer: body.answer, jobs: body.jobs ?? [], widget: body.widget ?? null }
}

// chat_message.widget 칸(docs/supabase_schema.sql 27번)이 아직 없는 DB에서도 채팅은 되게 — 그 칸만 빼고 다시 한다
const missingWidgetColumn = (error) => error?.message?.includes('widget')

// 모바일 하단 탭바 — 데스크톱의 오른쪽 패널(요약) / 가운데(챗봇) / 왼쪽 패널(메뉴)을 탭 하나씩으로 나눈다
// 맨 왼쪽 "캘린더"는 메뉴 > TO-DO LIST > 캘린더의 바로가기
const MOBILE_TABS = [
  { key: 'calendar', label: '캘린더', Icon: CalendarIcon },
  { key: 'summary', label: '요약', Icon: SummaryIcon },
  { key: 'chat', label: '챗봇', Icon: ChatTabIcon },
  { key: 'menu', label: '메뉴', Icon: MenuIcon },
]

export default function Dashboard({ onChangePassword, view, onViewChange }) {
  // 창 폭에 따라 배치를 바꾼다(2026-11-12 — 예전엔 1600px보다 좁으면 화면 전체를 zoom으로 축소해서 글자가 작아졌다).
  // 1023px 이하는 하단 탭바 화면(isMobile — 이름은 예전 그대로, 태블릿·좁은 PC 창도 포함), 1024~1279px은 3단 중
  // 오른쪽 요약을 서랍(summaryOpen)으로 빼고, 1280px 이상은 3단. 글자 크기는 어느 폭에서나 그대로.
  const isMobile = useMediaQuery(COMPACT_QUERY)
  const [summaryOpen, setSummaryOpen] = useState(false) // 1024~1279px의 요약 서랍(그보다 넓으면 CSS가 무시)
  // 모바일에서 지금 보고 있는 탭. "메뉴" 탭은 view가 'home'이면 메뉴 목록을, 아니면 그 화면
  // (마이페이지/비교분석 등)을 보여준다. 데스크톱에선 쓰이지 않는다.
  const [mobileTab, setMobileTab] = useState(() => (view === 'home' ? 'chat' : 'menu'))
  const [historyOpen, setHistoryOpen] = useState(false) // 모바일 "채팅 기록" 시트
  const menuPaneRef = useRef(null)
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [withdrawOpen, setWithdrawOpen] = useState(false) // 회원 탈퇴 창(2026-11-08)
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'light')
  const [bio, setBio] = useState(DEFAULT_BIO)
  const [bioEditing, setBioEditing] = useState(false)
  const [bioDraft, setBioDraft] = useState('')
  const [bioSaving, setBioSaving] = useState(false)
  const [bioError, setBioError] = useState('')
  const [profile, setProfile] = useState(null) // { id, email, name, birth, ... } — user 테이블 본인 행
  const [resumeListRequest, setResumeListRequest] = useState(0) // 증가할 때마다 MyPage가 이력서 목록으로 이동
  // 사이드바 "🎯 목표 기업" — 이미 비교분석에서 생성해둔 목표기업들 중에서 바로 고를 수 있게
  // 하는 선택 바(비교분석 상단 드롭다운과 같은 패턴). 새 공고를 검색해서 추가하는 건 비교분석
  // 화면("+ 목표 기업 추가")의 역할로 남겨두고, 여기서는 "이미 생성된 것들 중 고르기"만 한다.
  const [targets, setTargets] = useState(null) // null = 로딩 중, [] = 아직 하나도 없음
  // 현재 목표기업(2026-10-24) — 공고마다 학습 일정/To-Do가 따로라 "지금 준비 중인 기업"을 하나 고르면
  // 사이드바 오늘 할 학습·체크리스트·캘린더가 그 기업 것만 보여준다. user.active_job_id에 저장(23번)하고,
  // 비어 있거나 목표기업에서 지웠으면 가장 최근에 추가한 목표기업을 쓴다.
  const [activeJobPref, setActiveJobPref] = useState(null)
  const [openCompareJobId, setOpenCompareJobId] = useState(null) // 사이드바에서 고른 job_id — Compare가 받아서 바로 그 목표기업을 열고 소비함
  const [openLessonTodoId, setOpenLessonTodoId] = useState(null) // 캘린더·오늘 할 일의 "📖 수업 노트" — 학습 상세보기가 그 차시를 열고 소비함
  const [careerSkills, setCareerSkills] = useState(null) // null = 로딩 중, [] = 아직 없음
  const [careerProjects, setCareerProjects] = useState(null)
  const [careerHistory, setCareerHistory] = useState(null) // 이력서(resume.parsed_data.career) 기반
  const [careerCerts, setCareerCerts] = useState(null)
  const [chatSessions, setChatSessions] = useState(null) // null = 로딩 중, 최근 대화가 위로
  const [activeSessionId, setActiveSessionId] = useState(null) // null = 아직 저장 안 된 새 채팅
  const [sending, setSending] = useState(false)
  // sending은 "새 질문을 또 보낼 수 있는지"를 막는 전역 플래그로 그대로 두고(동시에 여러 요청을
  // 보내진 못하게), "답변 준비 중..." 표시만 이 값으로 어느 대화방의 요청인지 가려서 보여준다 —
  // 안 그러면 답변을 기다리는 동안 다른 대화로 전환했을 때 그 대화 쪽에 엉뚱하게 "준비 중" 표시가
  // 뜨는 문제가 있었다.
  const [sendingSessionId, setSendingSessionId] = useState(null)
  // 답변을 기다리는 동안 다른 대화로 옮겨갔는지 판단하려면 최신 값이 필요해서 ref로도 들고 있는다
  const activeSessionRef = useRef(null)

  // 모바일 메뉴 탭은 화면이 바뀌어도 같은 스크롤 영역을 쓰니, 새 화면은 맨 위에서 시작하게 한다
  useEffect(() => {
    if (menuPaneRef.current) menuPaneRef.current.scrollTop = 0
  }, [view])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('theme', theme)
  }, [theme])

  useEffect(() => {
    let cancelled = false

    async function loadProfile() {
      try {
        const data = await springFetch('/user/me')
        if (!cancelled && data?.id) setProfile(data)
      } catch (error) {
        if (!cancelled) console.error('프로필 조회 실패:', error)
      }
    }

    loadProfile()
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (profile?.bio) setBio(profile.bio)
    if (profile?.active_job_id != null) setActiveJobPref(profile.active_job_id)
  }, [profile])

  const activeTarget = targets?.find((t) => t.jobId === activeJobPref) ?? targets?.[0] ?? null
  const activeJobId = activeTarget?.jobId ?? null
  const activeTargetLabel = activeTarget ? [activeTarget.companyName, activeTarget.title].filter(Boolean).join(' · ') : ''

  const handleActiveTargetChange = async (jobId) => {
    setActiveJobPref(jobId)
    const { error } = await supabase.from('user').update({ active_job_id: jobId }).eq('id', profile.id)
    // 23번 컬럼이 아직 없는 DB에서도 이번 접속 동안은 고른 기업으로 동작한다(저장만 안 됨)
    if (error) console.warn('현재 목표기업 저장 실패:', error.message)
  }

  // 사이드바 "내 스펙"/"내 자격증"/"내 프로젝트"는 경력 수정(SpecPool)에서 관리하는 마스터 풀을
  // 그대로 요약해서 보여준다 — 여기서 새로 입력받지 않는다. "내 커리어"(회사 재직 이력)는 마스터
  // 풀이 아니라 이력서 안에만 있는 값이라, 기본 이력서(없으면 가장 먼저 만든 이력서) 하나를 골라
  // 그 안의 career 항목을 보여준다.
  useEffect(() => {
    if (!profile?.id) return
    let cancelled = false
    // 밀린 학습 자동 미루기(2026-10-24) — 앱을 열 때 하루 한 번, 캘린더 학습 일정 중 마지막 날이 지났는데
    // 완료 안 한 할 일이 있으면 남은 일정을 오늘부터 다시 이어 배치한다(learningCatchUp.js).
    runLearningCatchUp(profile.id)

    // 스펙/자격증/프로젝트/커리어는 Spring Boot GET /user/summary가 한 번에 모아준다.
    // "목표 기업" 목록은 별도 저장 테이블이 없어서(아직 미구현, CLAUDE.md 8번) 비교분석에서
    // 만든 로드맵 공고 목록(GET /roadmap/jobs, 최근 만든 순)을 그대로 쓴다.
    async function loadCareerSummary() {
      const [summaryRes, targetsRes] = await Promise.allSettled([
        springFetch('/user/summary'),
        springFetch('/roadmap/jobs'),
      ])
      if (cancelled) return

      if (summaryRes.status === 'rejected') console.error('스펙 요약 조회 실패:', summaryRes.reason)
      else {
        const summary = summaryRes.value ?? {}
        setCareerSkills(summary.skills ?? [])
        setCareerProjects(summary.projects ?? [])
        setCareerCerts(summary.certs ?? [])
        setCareerHistory(summary.career ?? [])
      }

      if (targetsRes.status === 'rejected') console.error('목표 기업 목록 조회 실패:', targetsRes.reason)
      else
        setTargets(
          (targetsRes.value ?? []).map((t) => ({ jobId: t.jobId, title: t.title ?? '', companyName: t.companyName ?? '' }))
        )
    }

    loadCareerSummary()
    return () => {
      cancelled = true
    }
    // view도 의존성에 넣어서 경력 수정(SpecPool)에서 추가/삭제하고 돌아올 때마다 사이드바가
    // 다시 조회하도록 한다 — 안 그러면 최초 마운트 때 값을 그대로 들고 있어서 삭제해도
    // 사이드바에 남아있는 것처럼 보인다. 모바일은 화면(view)을 안 바꾸고 탭만 옮겨서 "요약"을
    // 보러 오기 때문에 mobileTab도 같이 넣는다.
  }, [profile?.id, view, mobileTab])

  // 비교분석에서 목표기업을 추가·삭제하면 사이드바 목록도 바로 맞춘다 — 위 effect는 화면(view)이 바뀔 때만 다시
  // 불러와서, 비교분석 화면에 머문 채 삭제하면 F5 전까지 사이드바에 남아 있었다(2026-10-25 사용자 보고).
  useEffect(() => {
    const reloadTargets = async () => {
      try {
        const list = (await springFetch('/roadmap/jobs')) ?? []
        setTargets(list.map((t) => ({ jobId: t.jobId, title: t.title ?? '', companyName: t.companyName ?? '' })))
      } catch (error) {
        console.error('목표 기업 목록 조회 실패:', error)
      }
    }
    window.addEventListener(TARGETS_CHANGED, reloadTargets)
    return () => window.removeEventListener(TARGETS_CHANGED, reloadTargets)
  }, [])

  // 화면 이동 — 모바일에선 하위 화면은 "메뉴" 탭 안에서, 채팅(home)은 "챗봇" 탭에서 보여준다.
  // 모바일에서 채팅으로 갈 땐 view는 그대로 두고 탭만 옮긴다 — 메뉴 탭은 어차피 탭바로 다시
  // 들어올 때 handleTabClick이 메뉴 목록으로 되돌린다.
  // 할 일(learning_todo) 하나의 수업 노트로 바로 간다 — 캘린더·오늘 할 일·공부계획 화면에서
  const openLesson = (todoId) => {
    setOpenLessonTodoId(todoId)
    goTo('lessons')
  }

  const goTo = (nextView) => {
    setSummaryOpen(false) // 요약 서랍 안의 바로가기를 눌렀으면 서랍은 닫고 그 화면으로
    if (nextView === 'home' && isMobile) {
      setMobileTab('chat')
      return
    }
    onViewChange(nextView)
    setMobileTab(nextView === 'home' ? 'chat' : 'menu')
  }

  // 브라우저 뒤로가기(2026-11-08) — 메뉴 화면 이동을 방문 기록 스택에 쌓고, 뒤로가기면 그 화면으로 되돌린다.
  // 모바일 탭 전환 자체는 쌓지 않는다(앱 탭바처럼 — 탭마다 쌓이면 뒤로가기를 여러 번 눌러야 함).
  useNavLayer(
    'v',
    view,
    (next) => {
      onViewChange(next)
      setMobileTab(next === 'home' ? 'chat' : 'menu')
    },
    { def: 'home' }
  )

  // 요약 서랍은 Esc로도 닫는다
  useEffect(() => {
    if (!summaryOpen) return
    const onKey = (e) => {
      if (e.key === 'Escape') setSummaryOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [summaryOpen])

  const handleTabClick = (tab) => {
    // 탭바의 "메뉴"는 언제 누르든 메뉴 목록부터 보여준다 — 다른 탭에 다녀왔을 때 아까 보던
    // 하위 화면(정보 수정 등)이 그대로 다시 뜨면 헷갈린다는 피드백(2026-10-13). 요약 탭의 버튼처럼
    // 특정 화면으로 바로 보내는 경우는 이 함수가 아니라 goTo를 거쳐서 영향 없음.
    if (tab === 'menu') onViewChange('home')
    setMobileTab(tab)
  }

  const openResumeList = () => {
    goTo('mypage')
    setResumeListRequest((n) => n + 1)
  }

  const handlePickTarget = (jobId) => {
    setOpenCompareJobId(jobId)
    goTo('compare')
  }

  // 좌측 "채팅 기록" — 사용자가 직접 삭제하기 전까지 chat_session/chat_message에 계속 남는다
  useEffect(() => {
    if (!profile?.id) return
    let cancelled = false

    async function loadChatSessions() {
      const { data, error } = await supabase
        .from('chat_session')
        .select('id, title, updated_at')
        .eq('user_id', profile.id)
        .order('updated_at', { ascending: false })
      if (cancelled) return
      if (error) console.error('채팅 기록 조회 실패:', error)
      setChatSessions(data ?? [])
    }

    loadChatSessions()
    return () => {
      cancelled = true
    }
  }, [profile?.id])

  const selectSession = (id) => {
    activeSessionRef.current = id
    setActiveSessionId(id)
  }

  const resetChat = () => {
    selectSession(null)
    setMessages([])
  }

  const startNewChat = () => {
    resetChat()
    setQuestion('')
    setHistoryOpen(false)
    goTo('home')
  }

  const openSession = async (id) => {
    selectSession(id)
    setMessages([])
    setHistoryOpen(false)
    goTo('home')

    const load = (columns) => supabase.from('chat_message').select(columns).eq('session_id', id).order('id')
    let { data, error } = await load('id, role, content, jobs, widget')
    if (missingWidgetColumn(error)) ({ data, error } = await load('id, role, content, jobs'))
    if (activeSessionRef.current !== id) return // 불러오는 사이 다른 대화를 눌렀으면 버린다
    if (error) {
      setMessages([{ role: 'ai', text: `대화를 불러오지 못했어요: ${error.message}`, error: true }])
      return
    }
    setMessages(data.map((m) => ({ dbId: m.id, role: m.role, text: m.content, jobs: m.jobs ?? [], widget: m.widget ?? null })))
  }

  const deleteSession = async (id) => {
    if (!window.confirm('이 채팅 기록을 삭제할까요? 삭제하면 되돌릴 수 없어요.')) return

    // chat_message는 on delete cascade라 대화방만 지우면 같이 지워진다
    const { error } = await supabase.from('chat_session').delete().eq('id', id)
    if (error) {
      window.alert(`삭제 실패: ${error.message}`)
      return
    }
    setChatSessions((prev) => (prev ?? []).filter((s) => s.id !== id))
    if (activeSessionRef.current === id) resetChat()
  }

  // AI 답변 저장 — 버튼/입력 칸(widget)이 있으면 같이. 저장한 행 id를 돌려준다(나중에 칸을 "제출됨"으로 바꿀 때 씀).
  const saveAnswer = async (sessionId, answer, jobs, widget) => {
    const row = { session_id: sessionId, user_id: profile.id, role: 'ai', content: answer, jobs: jobs.length > 0 ? jobs : null }
    const insert = (payload) => supabase.from('chat_message').insert(payload).select('id').single()
    let { data, error } = await insert(widget ? { ...row, widget } : row)
    if (widget && missingWidgetColumn(error)) ({ data, error } = await insert(row))
    if (error) throw error
    return data.id
  }

  // 질문 하나 → 답 하나를 주고받는 공통 흐름(입력창 질문, 버튼 선택, 공부 시간 제출이 같이 쓴다).
  // produce(history)가 { answer, jobs, widget }을 돌려준다. 성공하면 true.
  const runExchange = async (text, produce) => {
    if (!text || sending || !profile?.id) return false

    // 공고 카드는 id·회사·제목만 같이 보낸다 — 다음 질문에서 "두 번째 공고 자격요건 알려줘"처럼 말하면
    // 챗봇이 어느 공고인지 알고 그 공고 본문을 찾아볼 수 있게(chat.py의 get_job_detail).
    const history = messages
      .filter((m) => !m.error)
      .map(({ role, text, jobs }) => ({
        role,
        text,
        jobs: (jobs ?? []).map(({ id, company, title }) => ({ id, company, title })),
      }))
    setMessages((prev) => [...prev, { role: 'user', text }])
    setSending(true)

    let sessionId = activeSessionRef.current
    try {
      // 새 채팅의 첫 질문이면 그때 대화방을 만든다 — 질문 없이 빈 대화방이 쌓이지 않게
      if (!sessionId) {
        const { data, error } = await supabase
          .from('chat_session')
          .insert({ user_id: profile.id, title: text.slice(0, 30) })
          .select('id, title, updated_at')
          .single()
        if (error) throw error
        sessionId = data.id
        selectSession(sessionId)
        setChatSessions((prev) => [data, ...(prev ?? [])])
      }
      setSendingSessionId(sessionId)

      const { error: questionError } = await supabase
        .from('chat_message')
        .insert({ session_id: sessionId, user_id: profile.id, role: 'user', content: text })
      if (questionError) throw questionError

      const { answer, jobs = [], widget = null } = await produce(history)
      const dbId = await saveAnswer(sessionId, answer, jobs, widget)

      // 방금 대화한 방을 채팅 기록 맨 위로 올린다
      const updatedAt = new Date().toISOString()
      await supabase.from('chat_session').update({ updated_at: updatedAt }).eq('id', sessionId)
      setChatSessions((prev) => {
        const current = (prev ?? []).find((s) => s.id === sessionId)
        if (!current) return prev
        return [{ ...current, updated_at: updatedAt }, ...prev.filter((s) => s.id !== sessionId)]
      })

      if (activeSessionRef.current === sessionId) {
        setMessages((prev) => [...prev, { dbId, role: 'ai', text: answer, jobs, widget }])
      }
      return true
    } catch (err) {
      if (activeSessionRef.current === sessionId) {
        setMessages((prev) => [...prev, { role: 'ai', text: `⚠️ ${err.message}`, error: true }])
      }
      return false
    } finally {
      setSending(false)
      setSendingSessionId(null)
    }
  }

  const handleAsk = (e) => {
    e.preventDefault()
    const text = question.trim()
    if (!text || sending) return
    setQuestion('')
    runExchange(text, (history) => requestChatAnswer(text, history))
  }

  // 답변에 붙은 입력 칸을 "제출됨" 등으로 바꾼다 — 화면과 저장된 메시지 둘 다(다시 열어도 같은 계획을 또 못 만들게)
  const patchWidget = (message, patch) => {
    const widget = { ...message.widget, ...patch }
    setMessages((prev) => prev.map((m) => (m === message ? { ...m, widget } : m)))
    if (message.dbId) {
      supabase
        .from('chat_message')
        .update({ widget })
        .eq('id', message.dbId)
        .then(({ error }) => error && console.warn('입력 칸 상태 저장 실패:', error.message))
    }
  }

  // 1) 직무 공통 요구사항 버튼에서 고른 항목 → 시험 일정 확인 + 공부 시간 묻기
  const handleRoleSubmit = async (message, items, keys) => {
    const names = items.map((i) => i.name).join(', ')
    const ok = await runExchange(`${names} 준비할래요.`, () => requestStudySetup(message.widget.goal, items))
    if (ok) patchWidget(message, { submitted: keys })
  }

  // 2) 공부 시간·시험 회차 제출 → 할 일 생성(서버) + 날짜 배치·캘린더 저장(studyPlanApi.js)
  const handleSetupSubmit = async (message, choice) => {
    const when = `${weekdaysLabel(choice.weekdays)} ${choice.startTime}${choice.endTime ? `~${choice.endTime}` : ''}`
    const text = `${when}, ${shortDate(choice.startDate)}부터 공부할게요.`
    const ok = await runExchange(text, async () => {
      const done = await createStudyPlan(profile.id, message.widget, choice)
      return { answer: studyDoneAnswer(done), widget: done }
    })
    if (ok) patchWidget(message, { submitted: text })
  }

  const handleDeletePlan = async (message) => {
    if (!window.confirm('이 공부 계획을 삭제할까요? 할 일과 캘린더의 학습·시험 일정이 모두 지워져요.')) return
    try {
      await deleteStudyPlan(message.widget.planId)
      patchWidget(message, { deleted: true })
    } catch (err) {
      window.alert(`삭제 실패: ${err.message}`)
    }
  }

  const openBioEditor = () => {
    setBioDraft(bio)
    setBioError('')
    setBioEditing(true)
  }

  const handleBioSave = async () => {
    const trimmed = bioDraft.trim()
    if (!trimmed) return

    setBioSaving(true)
    setBioError('')
    const { data: userData } = await supabase.auth.getUser()
    const uid = userData?.user?.id
    const { error } = uid
      ? await supabase.from('user').update({ bio: trimmed }).eq('id', uid)
      : { error: new Error('세션을 확인할 수 없어요.') }
    setBioSaving(false)

    if (error) {
      setBioError(`저장 실패: ${error.message}`)
      return
    }

    setBio(trimmed)
    setProfile((prev) => (prev ? { ...prev, bio: trimmed } : prev))
    setBioEditing(false)
  }

  const handleLogout = async () => {
    await supabase.auth.signOut()
    // App.jsx의 onAuthStateChange가 감지해서 로그인 화면으로 돌려보낸다
  }

  // 아래 조각들은 데스크톱(3단 레이아웃)과 모바일(하단 탭바)이 그대로 같이 쓴다 — 기능은 하나도
  // 안 바꾸고 배치만 바꾸기 위해서.
  const menuList = (
    <ul className="menu">
      {MENU.map((group) => (
        <li key={group.label} className={group.items.length > 0 ? 'menu-group has-sub' : 'menu-group'}>
          <button
            type="button"
            className={view === group.view ? 'menu-group-title active' : 'menu-group-title'}
            onClick={() => group.view && goTo(group.view)}
          >
            <span className="menu-group-label">
              {group.Icon && <group.Icon className="menu-group-icon" />}
              {group.label}
            </span>
            {group.items.length > 0 && <span className="menu-chevron" aria-hidden="true" />}
          </button>
          {/* 하위 항목은 평소엔 접혀 있다가 그룹에 마우스를 올리거나(포커스 포함) 펼쳐진다 — Dashboard.css 참고.
              모바일엔 hover가 없어서 항상 펼쳐 둔다. */}
          {group.items.length > 0 && (
            <div className="menu-sub">
              <ul>
                {group.items.map((item) => (
                  <li key={item.label}>
                    <a
                      href={`#${item.label}`}
                      className={item.view && view === item.view ? 'active' : undefined}
                      onClick={(e) => {
                        if (item.action === 'resume-list') {
                          e.preventDefault()
                          openResumeList()
                          return
                        }
                        if (item.action === 'summary') {
                          e.preventDefault()
                          setMobileTab('summary') // 탭바 화면
                          setSummaryOpen(true) // 1024~1279px 서랍(3단에선 요약이 늘 보여서 CSS가 무시)
                          return
                        }
                        if (!item.view) return // 아직 화면 없는 자리(의도된 placeholder)
                        e.preventDefault()
                        goTo(item.view)
                      }}
                    >
                      {item.label}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </li>
      ))}
    </ul>
  )

  const chatHistory = (
    <div className="chat-history">
      <div className="chat-history-head">
        <h2 className="section-label">채팅 기록</h2>
        <button type="button" className="chat-history-new" onClick={startNewChat}>
          + 새 채팅
        </button>
      </div>
      {chatSessions === null ? (
        <p className="chat-history-empty">불러오는 중...</p>
      ) : chatSessions.length === 0 ? (
        <p className="chat-history-empty">아직 채팅 기록이 없어요. 메인 화면에서 챗봇에게 질문해보세요!</p>
      ) : (
        <ul className="chat-history-list">
          {chatSessions.map((session) => (
            <li
              key={session.id}
              className={session.id === activeSessionId ? 'chat-history-item active' : 'chat-history-item'}
            >
              <button
                type="button"
                className="chat-history-open"
                onClick={() => openSession(session.id)}
                title={session.title}
              >
                {session.title}
              </button>
              <button
                type="button"
                className="chat-history-delete"
                onClick={() => deleteSession(session.id)}
                aria-label="채팅 기록 삭제"
                title="삭제"
              >
                ×
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )

  const sidebarFooter = (
    <div className="sidebar-footer">
      <button
        type="button"
        className="theme-toggle"
        onClick={() => setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'))}
        aria-pressed={theme === 'dark'}
      >
        {theme === 'dark' ? <SunIcon /> : <MoonIcon />}
        {theme === 'dark' ? '라이트 모드' : '다크 모드'}
      </button>

      <button type="button" className="theme-toggle" onClick={handleLogout}>
        <LogoutIcon />
        로그아웃
      </button>
      <button type="button" className="theme-toggle" onClick={() => setWithdrawOpen(true)}>
        <WithdrawIcon />
        회원 탈퇴
      </button>
      {withdrawOpen && <WithdrawModal onClose={() => setWithdrawOpen(false)} />}
    </div>
  )

  // 'home'(채팅)이 아닌 하위 화면 — 'home'이면 null
  const pageView =
    view === 'mypage' ? (
      <MyPage
        profile={profile}
        onChangePassword={onChangePassword}
        onAvatarChange={(url) => setProfile((prev) => (prev ? { ...prev, avatar_url: url } : prev))}
        onNameChange={(name) => setProfile((prev) => (prev ? { ...prev, name } : prev))}
        onBirthChange={(birth) => setProfile((prev) => (prev ? { ...prev, birth } : prev))}
        onOpenCareer={() => goTo('career')}
        resumeListRequest={resumeListRequest}
        onResumeListOpened={() => setResumeListRequest(0)}
      />
    ) : view === 'admin-jobs' ? (
      <AdminJobs />
    ) : view === 'career' ? (
      <SpecPool profile={profile} onBack={() => onViewChange('mypage')} />
    ) : view === 'compare' ? (
      <Compare
        profile={profile}
        openJobId={openCompareJobId}
        onOpenJobIdConsumed={() => setOpenCompareJobId(null)}
        onBack={() => onViewChange('home')}
        onGoCalendar={() => goTo('calendar')}
        onOpenLesson={openLesson}
      />
    ) : view === 'learning' ? (
      <RecommendedLearning profile={profile} onBack={() => onViewChange('home')} onOpenLesson={openLesson} />
    ) : view === 'lessons' ? (
      <LearningDetail
        profile={profile}
        openTodoId={openLessonTodoId}
        onOpenTodoConsumed={() => setOpenLessonTodoId(null)}
        onBack={() => onViewChange('home')}
        onGoCalendar={() => goTo('calendar')}
      />
    ) : view === 'calendar' ? (
      <Calendar
        profile={profile}
        jobId={activeJobId}
        targetLabel={activeTargetLabel}
        onBack={() => onViewChange('home')}
        onOpenLesson={openLesson}
      />
    ) : view === 'checklist' ? (
      <TodayChecklist
        profile={profile}
        jobId={activeJobId}
        targetLabel={activeTargetLabel}
        onBack={() => onViewChange('home')}
        onGoLearning={() => goTo('learning')}
        onGoCalendar={() => goTo('calendar')}
        onOpenLesson={openLesson}
      />
    ) : null

  const homeView = (
    <Home
      question={question}
      setQuestion={setQuestion}
      messages={messages}
      sending={sending}
      awaitingHere={sending && sendingSessionId === activeSessionId}
      onAsk={handleAsk}
      noMySkills={careerSkills?.length === 0}
      onGoCareer={() => goTo('career')}
      onPickJob={handlePickTarget}
      studyHandlers={{
        onRoleSubmit: handleRoleSubmit,
        onSetupSubmit: handleSetupSubmit,
        onDeletePlan: handleDeletePlan,
        onGoCalendar: () => goTo('calendar'),
        onGoChecklist: () => goTo('checklist'),
      }}
    />
  )

  const summary = (
    <>
      <div className="profile-row">
        {/* 사진이 없으면 이름 첫 글자(예전엔 /avatar.png 기본 이미지 — 파일이 없는 환경에선 분홍 빈 원으로 보였다) */}
        <div
          className="profile-avatar"
          style={profile?.avatar_url ? { backgroundImage: `url(${profile.avatar_url})` } : undefined}
        >
          {!profile?.avatar_url && <span aria-hidden="true">{profile?.name?.trim()?.[0] ?? ''}</span>}
        </div>
        <div className="profile-text">
          <h2 className="profile-name">{profile?.name ?? '불러오는 중...'}</h2>
          {bioEditing ? (
            <div className="bio-editor">
              <textarea
                value={bioDraft}
                onChange={(e) => setBioDraft(e.target.value)}
                rows={4}
                autoFocus
              />
              {bioError && <p className="field-error">{bioError}</p>}
              <div className="bio-actions">
                <button type="button" onClick={() => setBioEditing(false)}>
                  취소
                </button>
                <button
                  type="button"
                  className="primary"
                  onClick={handleBioSave}
                  disabled={!bioDraft.trim() || bioSaving}
                >
                  {bioSaving ? '저장 중...' : '저장'}
                </button>
              </div>
            </div>
          ) : (
            <button
              type="button"
              className="profile-desc"
              onClick={openBioEditor}
              title="자기소개 수정"
            >
              {bio}
            </button>
          )}
        </div>
      </div>

      <div className="sidebar-block">
        <h3 className="section-label">
          <TargetIcon className="section-icon" />목표 기업
        </h3>
        {targets === null ? (
          <p className="sidebar-empty">불러오는 중...</p>
        ) : targets.length === 0 ? (
          <button type="button" className="sidebar-empty sidebar-empty-button" onClick={() => goTo('compare')}>
            아직 설정한 목표 기업이 없어요. 비교분석에서 공고를 검색해 추가해보세요.
          </button>
        ) : (
          // 이미 비교분석에서 만든 목표기업 중 "현재 목표기업"을 고른다 — 고르기만 하면 아래 오늘 할 학습과
          // 체크리스트·캘린더의 학습 일정이 그 기업 것으로 바뀌고(화면 이동 없음), 분석은 옆 버튼으로 연다.
          // 새 공고를 검색해서 추가하는 건 비교분석 화면의 역할이라 여기서는 다루지 않는다.
          <div className="sidebar-target-row">
            <select
              className="sidebar-target-select"
              value={activeJobId ?? ''}
              onChange={(e) => handleActiveTargetChange(Number(e.target.value))}
            >
              {targets.map((t) => (
                <option key={t.jobId} value={t.jobId}>
                  {t.companyName} · {t.title}
                </option>
              ))}
            </select>
            <button type="button" className="sidebar-target-open" onClick={() => handlePickTarget(activeJobId)}>
              비교분석 →
            </button>
          </div>
        )}
      </div>

      <TodayLearningSummary
        profile={profile}
        jobId={activeJobId}
        onOpenChecklist={() => goTo('checklist')}
        onGoLearning={() => goTo('learning')}
      />

      <div className="sidebar-block">
        <h3 className="section-label">
          <BriefcaseIcon className="section-icon" />내 커리어
        </h3>
        {careerHistory === null ? (
          <p className="sidebar-empty">불러오는 중...</p>
        ) : careerHistory.length === 0 ? (
          <button type="button" className="sidebar-empty sidebar-empty-button" onClick={openResumeList}>
            아직 등록한 경력이 없어요. 내 정보 &gt; 이력서 업로드에서 추가해보세요 →
          </button>
        ) : (
          careerHistory.map((entry, i) => (
            <div className="project" key={i}>
              {(entry.period || entry.periodSub) && (
                <span className="project-period">
                  {entry.period || '?'} — {entry.periodSub || '재직중'}
                </span>
              )}
              <div className="project-body">
                <h4>{entry.title}</h4>
                {entry.note && <p>{entry.note}</p>}
              </div>
            </div>
          ))
        )}
      </div>

      <div className="sidebar-block">
        <h3 className="section-label">
          <CodeIcon className="section-icon" />내 스펙
        </h3>
        {careerSkills === null ? (
          <p className="sidebar-empty">불러오는 중...</p>
        ) : careerSkills.length === 0 ? (
          <button type="button" className="sidebar-empty sidebar-empty-button" onClick={() => goTo('career')}>
            아직 등록한 기술이 없어요. 내 정보 &gt; 경력 수정에서 추가해보세요 →
          </button>
        ) : (
          <ul className="career">
            {careerSkills.map((name) => (
              <li key={name}>{name}</li>
            ))}
          </ul>
        )}
      </div>

      <div className="sidebar-block">
        <h3 className="section-label">
          <AwardIcon className="section-icon" />내 자격증
        </h3>
        {careerCerts === null ? (
          <p className="sidebar-empty">불러오는 중...</p>
        ) : careerCerts.length === 0 ? (
          <button type="button" className="sidebar-empty sidebar-empty-button" onClick={() => goTo('career')}>
            아직 등록한 자격증이 없어요. 내 정보 &gt; 경력 수정에서 추가해보세요 →
          </button>
        ) : (
          <ul className="career">
            {careerCerts.map((cert, i) => (
              <li key={i}>
                {cert.name}
                {cert.grade ? ` (${cert.grade})` : ''}
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="sidebar-block">
        <h3 className="section-label">
          <FolderIcon className="section-icon" />내 프로젝트
        </h3>
        {careerProjects === null ? (
          <p className="sidebar-empty">불러오는 중...</p>
        ) : careerProjects.length === 0 ? (
          <button type="button" className="sidebar-empty sidebar-empty-button" onClick={() => goTo('career')}>
            아직 등록한 프로젝트가 없어요. 내 정보 &gt; 경력 수정에서 추가해보세요 →
          </button>
        ) : (
          careerProjects.map((project) => (
            <div className="project" key={project.title}>
              {/* 날짜를 하나도 안 넣었으면 "? — 진행중" 대신 기간 줄을 뺀다 */}
              {(project.start_date || project.end_date) && (
                <span className="project-period">
                  {project.start_date || '?'} — {project.end_date || '진행중'}
                </span>
              )}
              <div className="project-body">
                <h4>{project.title}</h4>
                {project.description && <p>{project.description}</p>}
              </div>
            </div>
          ))
        )}
      </div>
    </>
  )

  if (isMobile) {
    // 탭 내용을 전부 그려두고 안 보이는 탭만 hidden으로 숨긴다 — 탭을 옮길 때마다
    // 언마운트되면 채팅 스크롤 위치 같은 게 날아가기 때문. (메뉴 탭은 탭바로 다시 들어오면
    // handleTabClick이 일부러 메뉴 목록으로 되돌린다.)
    return (
      <div className="m-shell">
        <header className="m-header">
          <button type="button" className="m-brand" onClick={() => goTo('home')}>
            <img className="m-brand-logo-img" src={logoImage} alt="Future Drive" />
          </button>
          {mobileTab === 'chat' && (
            <button type="button" className="m-header-button" onClick={() => setHistoryOpen(true)}>
              <HistoryIcon />
              채팅 기록
            </button>
          )}
          {/* 마이페이지처럼 자체 "뒤로" 버튼이 없는 화면도 있어서(데스크톱은 메뉴가 항상 보이니 필요
              없었음) 메뉴 탭의 하위 화면에선 헤더에서 메뉴 목록으로 돌아갈 수 있게 한다 */}
          {mobileTab === 'menu' && pageView && (
            <button type="button" className="m-header-button" onClick={() => onViewChange('home')}>
              ‹ 메뉴
            </button>
          )}
        </header>

        <div className="m-pane" ref={menuPaneRef} hidden={mobileTab !== 'menu'}>
          {pageView ?? (
            <div className="panel m-menu">
              {menuList}
              {sidebarFooter}
            </div>
          )}
        </div>
        <div className="m-pane m-pane-chat" hidden={mobileTab !== 'chat'}>
          {homeView}
        </div>
        <div className="m-pane" hidden={mobileTab !== 'summary'}>
          <div className="panel side-right">{summary}</div>
        </div>
        {/* 메뉴 > TO-DO LIST > 캘린더와 같은 화면을 바로가기 탭으로도 둔다. 두 군데서 따로 그려지지만,
            한쪽에서 일정을 추가/삭제하면 Calendar.jsx가 이벤트로 알려서 다른 쪽도 다시 불러온다. */}
        <div className="m-pane" hidden={mobileTab !== 'calendar'}>
          <Calendar
            profile={profile}
            jobId={activeJobId}
            targetLabel={activeTargetLabel}
            onBack={() => setMobileTab('chat')}
          />
        </div>

        {historyOpen && (
          <div className="m-sheet-backdrop" onClick={() => setHistoryOpen(false)}>
            <div className="panel m-sheet" onClick={(e) => e.stopPropagation()}>
              {chatHistory}
            </div>
          </div>
        )}

        <nav className="m-tabbar">
          {MOBILE_TABS.map(({ key, label, Icon }) => (
            <button
              key={key}
              type="button"
              className={mobileTab === key ? 'm-tab active' : 'm-tab'}
              aria-current={mobileTab === key ? 'page' : undefined}
              onClick={() => handleTabClick(key)}
            >
              <Icon />
              <span>{label}</span>
            </button>
          ))}
        </nav>
        <AiQuotaModal />
      </div>
    )
  }

  return (
    <>
    <div className={summaryOpen ? 'dashboard summary-open' : 'dashboard'}>
      <aside className="panel side-left">
        {/* 로고 이미지(2026-11-17, Image Files/FutureDriveLogo.png의 여백을 잘라 src/assets/FutureDriveLogo.png로 넣음 — 이미지에 이름이 들어 있어 글자는 뺌).
            src/assets에서 import해서 빌드에 포함되므로 예전 /logo.png처럼 파일이 없는 환경에서 빈 칸이 되지 않는다. */}
        <button type="button" className="brand-row" onClick={() => goTo('home')} aria-label="Future Drive 홈으로">
          <img className="brand-logo-img" src={logoImage} alt="Future Drive" />
          <span className="brand-tagline">당신의 꿈을 현실로!</span>
        </button>

        <h2 className="section-label">메뉴</h2>
        {menuList}
        {chatHistory}
        {sidebarFooter}
      </aside>

      <main className="center">{pageView ?? homeView}</main>

      <aside className="panel side-right" aria-label="내 요약">
        {/* 1024~1279px에서 서랍으로 열렸을 때만 보이는 닫기 버튼(CSS) */}
        <button type="button" className="summary-close" onClick={() => setSummaryOpen(false)} aria-label="요약 닫기">
          ×
        </button>
        {summary}
      </aside>

      {/* 1024~1279px — 오른쪽 요약을 여는 탭과 서랍 뒤 배경(그보다 넓으면 CSS가 숨김) */}
      {summaryOpen && <div className="summary-backdrop" onClick={() => setSummaryOpen(false)} />}
    </div>

    <button
      type="button"
      className="summary-toggle"
      onClick={() => setSummaryOpen((open) => !open)}
      aria-expanded={summaryOpen}
    >
      <SummaryIcon />
      <span>요약</span>
    </button>

    {/* 오른쪽 아래에 고정. 예전엔 눌러도 아무 동작이 없었고 채팅 화면에서도 떠 있었다 — 다른 화면에서만 보이고
        누르면 채팅으로 간다(2026-11-12). */}
    {pageView && <ChatbotButton onClick={() => goTo('home')} />}
    <AiQuotaModal />
    </>
  )
}

// 챗봇 답변의 공고 링크(https://...)를 클릭 가능한 링크로 바꾼다
const URL_PATTERN = /(https?:\/\/[^\s)]+)/g

function renderWithLinks(text) {
  return text.split(URL_PATTERN).map((part, i) =>
    i % 2 === 1 ? (
      <a key={i} href={part} target="_blank" rel="noreferrer">
        {part}
      </a>
    ) : (
      part
    )
  )
}

// 챗봇이 search_jobs로 찾은 공고를 경력 수정(SpecPool) 블록과 같은 느낌의 카드로 보여준다.
// 숫자 적합도 점수는 안 보여주고(CLAUDE.md 6번), 겹치는 보유 기술명과 회사 태그 같은 사실만 보여준다.
// noMySkills: 경력 수정에 등록한 기술(usertech)이 0개면 비교할 대상 자체가 없어서 matchedSkills가
// 항상 비는데, 그걸 "일치하는 기술이 없다"고 보여주면 스펙이 안 맞는 것처럼 오해하게 돼서 따로 안내한다.
// 카드 클릭(2026-10-24 사용자 요청): 예전엔 제목이 원티드 링크였는데, 이제 카드/제목을 누르면 그 공고를
// 목표기업으로 삼아 비교분석 화면에서 바로 분석을 시작한다(onPickJob = Dashboard의 handlePickTarget —
// 사이드바 목표기업 선택 바와 같은 흐름). 원티드 공고 페이지는 카드 아래 url 텍스트로만 연다 —
// 카드 안의 링크/버튼은 클릭이 카드까지 올라가지 않게 막는다(stopPropagation).
function ChatJobCards({ jobs, noMySkills, onGoCareer, onPickJob }) {
  const stop = (e) => e.stopPropagation()
  return (
    <>
      <p className="chat-job-cards-hint">카드를 누르면 그 공고를 목표기업으로 추가하고 비교분석을 시작해요.</p>
      <ul className="chat-job-cards">
        {jobs.map((job) => (
          <li
            className="chat-job-card"
            key={job.id}
            role="button"
            tabIndex={0}
            title="이 공고로 비교분석하기"
            onClick={() => onPickJob?.(job.id)}
            onKeyDown={(e) => {
              if (e.target !== e.currentTarget) return
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault()
                onPickJob?.(job.id)
              }
            }}
          >
            <span className="chat-job-card-title">{job.title}</span>
            <p className="chat-job-card-meta">
              {[job.company, job.career, job.location].filter(Boolean).join(' · ')}
            </p>
            {job.url && (
              <a
                href={job.url}
                target="_blank"
                rel="noreferrer"
                className="chat-job-card-url"
                title="원티드 공고 페이지 열기"
                onClick={stop}
                onKeyDown={stop}
              >
                {job.url}
              </a>
            )}
            <p className="chat-job-card-fact">
              {job.matchedSkills?.length > 0 ? (
                `내 스펙과 일치: ${job.matchedSkills.join(', ')}`
              ) : noMySkills ? (
                <>
                  등록된 기술이 없어서 비교할 수 없어요.{' '}
                  <button
                    type="button"
                    className="chat-job-card-fact-link"
                    onClick={(e) => {
                      stop(e)
                      onGoCareer()
                    }}
                    onKeyDown={stop}
                  >
                    경력 수정에서 추가하기 →
                  </button>
                </>
              ) : (
                '내 등록된 기술과 일치하는 요구 기술은 없어요.'
              )}
            </p>
            {job.companyTags?.length > 0 && (
              <div className="chat-job-card-tags">
                {job.companyTags.map((tag) => (
                  <span key={tag} className="chat-job-card-tag">
                    {tag}
                  </span>
                ))}
              </div>
            )}
          </li>
        ))}
      </ul>
    </>
  )
}

function Home({ question, setQuestion, messages, sending, awaitingHere, onAsk, noMySkills, onGoCareer, onPickJob, studyHandlers }) {
  const chatEndRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [messages, awaitingHere])

  // 입력 줄 수에 맞춰 높이 조절
  useEffect(() => {
    const el = inputRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${el.scrollHeight}px`
  }, [question])

  const handleKeyDown = (e) => {
    // 한글 조합 중의 Enter는 글자 확정용이므로 전송하지 않는다
    if (e.key !== 'Enter' || e.shiftKey || e.nativeEvent.isComposing) return
    e.preventDefault()
    onAsk(e)
  }

  const hasMessages = messages.length > 0

  return (
    <>
      {/* 메시지가 없을 땐 ChatGPT 홈 화면처럼 제목+입력창만 패널 중앙에 띄우고, 메시지가
          쌓이기 시작하면 그 자리를 그대로 대화 로그가 차지한다 — 예전엔 "패널 안에 또
          테두리/그림자 있는 박스(.answer-area)"가 중첩돼서 "틀에 갇힌 위젯"처럼 보였는데,
          그 안쪽 박스 자체를 없애고 메시지가 패널 배경 위에 바로 쌓이게 바꿨다. */}
      <section className={`panel cream welcome${hasMessages ? '' : ' welcome-empty'}`}>
        {!hasMessages && (
          <>
            <span className="welcome-mark" aria-hidden="true">
              <SparkIcon />
            </span>
            <h2 className="welcome-title">무엇을 도와드릴까요?</h2>
            <p className="welcome-subtitle">공고 찾기, 내 스펙 비교, 공부 계획까지 — 무엇이든 물어보세요.</p>
          </>
        )}

        {hasMessages && (
          <div className="answer-area">
            {messages.map((message, i) => (
              <div className={`chat-row ${message.role}${message.error ? ' error' : ''}`} key={i}>
                <div className="chat-col">
                  <p className="chat-bubble">{renderWithLinks(message.text)}</p>
                  {message.jobs?.length > 0 && (
                    <ChatJobCards
                      jobs={message.jobs}
                      noMySkills={noMySkills}
                      onGoCareer={onGoCareer}
                      onPickJob={onPickJob}
                    />
                  )}
                  {message.widget && (
                    <ChatStudyWidget
                      widget={message.widget}
                      disabled={sending}
                      onRoleSubmit={(items, keys) => studyHandlers.onRoleSubmit(message, items, keys)}
                      onSetupSubmit={(choice) => studyHandlers.onSetupSubmit(message, choice)}
                      onDeletePlan={() => studyHandlers.onDeletePlan(message)}
                      onGoCalendar={studyHandlers.onGoCalendar}
                      onGoChecklist={studyHandlers.onGoChecklist}
                    />
                  )}
                </div>
              </div>
            ))}
            {awaitingHere && (
              <div className="chat-row ai">
                <p className="chat-bubble chat-bubble-pending">답변을 준비하고 있어요...</p>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>
        )}

        <form className="ask-row" onSubmit={onAsk}>
          <textarea
            ref={inputRef}
            rows={1}
            placeholder="무엇이 궁금하신가요?"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={handleKeyDown}
          />
          <button type="submit" className="ask-button" aria-label="질문 보내기" disabled={sending}>
            <ArrowIcon />
          </button>
        </form>

        {!hasMessages && (
          <div className="welcome-suggestions">
            {SUGGESTED_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                className="welcome-suggestion"
                onClick={() => {
                  setQuestion(q)
                  inputRef.current?.focus()
                }}
              >
                {q}
              </button>
            ))}
          </div>
        )}
      </section>
    </>
  )
}

function ArrowIcon() {
  return (
    <svg width="30" height="30" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M4 12h14M13 6l6 6-6 6"
        stroke="currentColor"
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function MoonIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M21 13.2A9 9 0 0 1 10.8 3a9 9 0 1 0 10.2 10.2Z"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function SunIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="4.2" stroke="currentColor" strokeWidth="1.8" />
      <path
        d="M12 2v2.4M12 19.6V22M22 12h-2.4M4.4 12H2M19.1 4.9l-1.7 1.7M6.6 17.4l-1.7 1.7M19.1 19.1l-1.7-1.7M6.6 6.6 4.9 4.9"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
    </svg>
  )
}

function MenuIcon() {
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M4 6.5h16M4 12h16M4 17.5h16" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
    </svg>
  )
}

function ChatTabIcon() {
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M20 12a8 8 0 0 1-11.6 7.1L4 20l1-4.1A8 8 0 1 1 20 12Z"
        stroke="currentColor"
        strokeWidth="1.9"
        strokeLinejoin="round"
      />
      <circle cx="8.5" cy="12" r="1.1" fill="currentColor" />
      <circle cx="12" cy="12" r="1.1" fill="currentColor" />
      <circle cx="15.5" cy="12" r="1.1" fill="currentColor" />
    </svg>
  )
}

function CalendarIcon() {
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="3.5" y="5" width="17" height="15.5" rx="2.5" stroke="currentColor" strokeWidth="1.9" />
      <path d="M3.5 10h17M8 3v4M16 3v4" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
    </svg>
  )
}

function SummaryIcon() {
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="8" r="3.6" stroke="currentColor" strokeWidth="1.9" />
      <path d="M4.5 20.5a7.5 7.5 0 0 1 15 0" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
    </svg>
  )
}

function HistoryIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="8.5" stroke="currentColor" strokeWidth="1.9" />
      <path d="M12 7.5V12l3 2" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

// 회원 탈퇴 — 사람 + 빼기 표시(LogoutIcon과 같은 크기·선 굵기)
function WithdrawIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8M17 11h6"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function LogoutIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}
