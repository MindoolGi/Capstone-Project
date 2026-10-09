import { useEffect, useRef, useState } from 'react'
import { supabase } from '../supabaseClient'
import MyPage from './MyPage.jsx'
import AdminJobs from './AdminJobs.jsx'
import SpecPool from './SpecPool.jsx'
import Roadmap from './Roadmap.jsx'
import Calendar from './Calendar.jsx'
import ChatbotButton from '../components/ChatbotButton.jsx'
import useFitScale from '../useFitScale.js'
import './Dashboard.css'

const MENU = [
  {
    label: '내 정보',
    view: 'mypage',
    items: [
      { label: '경력 수정', view: 'career' },
      { label: '이력서 업로드', action: 'resume-list' },
      { label: '간단 요약' },
    ],
  },
  { label: '취업 로드맵', items: [{ label: '목표기업 설정', view: 'roadmap' }, { label: '비교분석' }, { label: '추천학습' }] },
  { label: 'TO-DO LIST', items: [{ label: '캘린더', view: 'calendar' }, { label: '체크리스트' }] },
  { label: '채용공고 DB', view: 'admin-jobs', items: [] },
]

const TODOS = [
  '너는 지금 프로젝트가 많이 부족해. 그래서 추천한 오늘의 OO 프로젝트 진행은 완료했어?',
  '너의 목표 기업에 부합하기 위해서는 너의 Python 기술을 증명할 수 있는 방법이 부족해. 이를 위해 Python 공부 및 실습을 진행했어?',
  '너의 목표 기업은 "정보처리기사" 자격증이 필수로 요구돼. 정보처리기사 시험 일정을 확인하고, 공부를 진행했어?',
  '오늘의 투두리스트를 전부 완료했어? 그러면 이제 휴식도 취하고 취미생활도 즐겨볼까! 😊',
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
    throw new Error(
      typeof body?.detail === 'string'
        ? body.detail
        : `챗봇 서버에 연결하지 못했어요. 잠시 후 다시 시도해주세요. (HTTP ${res.status})`
    )
  }
  return { answer: body.answer, jobs: body.jobs ?? [] }
}

export default function Dashboard({ onChangePassword, view, onViewChange }) {
  useFitScale(1600)
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [checked, setChecked] = useState(() => TODOS.map(() => true))
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'light')
  const [bio, setBio] = useState(DEFAULT_BIO)
  const [bioEditing, setBioEditing] = useState(false)
  const [bioDraft, setBioDraft] = useState('')
  const [bioSaving, setBioSaving] = useState(false)
  const [bioError, setBioError] = useState('')
  const [profile, setProfile] = useState(null) // { id, email, name, birth, ... } — user 테이블 본인 행
  const [resumeListRequest, setResumeListRequest] = useState(0) // 증가할 때마다 MyPage가 이력서 목록으로 이동
  const [careerSkills, setCareerSkills] = useState(null) // null = 로딩 중, [] = 아직 없음
  const [careerProjects, setCareerProjects] = useState(null)
  const [careerHistory, setCareerHistory] = useState(null) // 이력서(resume.parsed_data.career) 기반
  const [careerCerts, setCareerCerts] = useState(null)
  const [targetJob, setTargetJob] = useState(undefined) // undefined=로딩 중, null=아직 설정 안 함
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

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('theme', theme)
  }, [theme])

  useEffect(() => {
    let cancelled = false

    async function loadProfile() {
      const { data: userData } = await supabase.auth.getUser()
      const uid = userData?.user?.id
      if (!uid) return

      const { data, error } = await supabase.from('user').select('*').eq('id', uid).single()
      if (!cancelled) {
        if (error) console.error('프로필 조회 실패:', error)
        else setProfile(data)
      }
    }

    loadProfile()
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (profile?.bio) setBio(profile.bio)
  }, [profile])

  // 사이드바 "내 스펙"/"내 자격증"/"내 프로젝트"는 경력 수정(SpecPool)에서 관리하는 마스터 풀을
  // 그대로 요약해서 보여준다 — 여기서 새로 입력받지 않는다. "내 커리어"(회사 재직 이력)는 마스터
  // 풀이 아니라 이력서 안에만 있는 값이라, 기본 이력서(없으면 가장 먼저 만든 이력서) 하나를 골라
  // 그 안의 career 항목을 보여준다.
  useEffect(() => {
    if (!profile?.id) return
    let cancelled = false

    async function loadCareerSummary() {
      const uid = profile.id
      const [techRes, projectRes, certRes, resumeRes, roadmapRes] = await Promise.all([
        supabase.from('usertech').select('techstack(name)').eq('user_id', uid),
        supabase
          .from('project')
          .select('title, description, start_date, end_date')
          .eq('user_id', uid)
          .order('id'),
        supabase.from('usercertificate').select('grade, certificate(name)').eq('user_id', uid),
        supabase
          .from('resume')
          .select('parsed_data')
          .eq('user_id', uid)
          .order('is_default', { ascending: false })
          .order('id', { ascending: true })
          .limit(1)
          .maybeSingle(),
        // "목표 기업"은 별도 테이블이 없어서(아직 미구현, CLAUDE.md 8번) 취업 로드맵 화면에서
        // 가장 최근에 만든 로드맵의 공고를 그대로 목표 기업으로 보여준다.
        supabase
          .from('roadmap')
          .select('job_id, job(title, company(name))')
          .eq('user_id', uid)
          .order('id', { ascending: false })
          .limit(1)
          .maybeSingle(),
      ])
      if (cancelled) return

      if (techRes.error) console.error('기술 스택 조회 실패:', techRes.error)
      else setCareerSkills((techRes.data ?? []).map((row) => row.techstack?.name).filter(Boolean))

      if (projectRes.error) console.error('프로젝트 조회 실패:', projectRes.error)
      else setCareerProjects(projectRes.data ?? [])

      if (certRes.error) console.error('자격증 조회 실패:', certRes.error)
      else
        setCareerCerts(
          (certRes.data ?? [])
            .map((row) => ({ name: row.certificate?.name, grade: row.grade }))
            .filter((c) => c.name)
        )

      if (resumeRes.error) console.error('경력 조회 실패:', resumeRes.error)
      else setCareerHistory(resumeRes.data?.parsed_data?.career ?? [])

      if (roadmapRes.error) console.error('목표 기업 조회 실패:', roadmapRes.error)
      else
        setTargetJob(
          roadmapRes.data
            ? { title: roadmapRes.data.job?.title ?? '', companyName: roadmapRes.data.job?.company?.name ?? '' }
            : null
        )
    }

    loadCareerSummary()
    return () => {
      cancelled = true
    }
    // view도 의존성에 넣어서 경력 수정(SpecPool)에서 추가/삭제하고 돌아올 때마다 사이드바가
    // 다시 조회하도록 한다 — 안 그러면 최초 마운트 때 값을 그대로 들고 있어서 삭제해도
    // 사이드바에 남아있는 것처럼 보인다.
  }, [profile?.id, view])

  const openResumeList = () => {
    onViewChange('mypage')
    setResumeListRequest((n) => n + 1)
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
    onViewChange('home')
  }

  const openSession = async (id) => {
    selectSession(id)
    setMessages([])
    onViewChange('home')

    const { data, error } = await supabase
      .from('chat_message')
      .select('role, content')
      .eq('session_id', id)
      .order('id')
    if (activeSessionRef.current !== id) return // 불러오는 사이 다른 대화를 눌렀으면 버린다
    if (error) {
      setMessages([{ role: 'ai', text: `대화를 불러오지 못했어요: ${error.message}`, error: true }])
      return
    }
    setMessages(data.map((m) => ({ role: m.role, text: m.content })))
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

  const handleAsk = async (e) => {
    e.preventDefault()
    const text = question.trim()
    if (!text || sending || !profile?.id) return

    const history = messages.filter((m) => !m.error).map(({ role, text }) => ({ role, text }))
    setQuestion('')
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

      const { answer, jobs } = await requestChatAnswer(text, history)

      const { error: answerError } = await supabase
        .from('chat_message')
        .insert({ session_id: sessionId, user_id: profile.id, role: 'ai', content: answer })
      if (answerError) throw answerError

      // 방금 대화한 방을 채팅 기록 맨 위로 올린다
      const updatedAt = new Date().toISOString()
      await supabase.from('chat_session').update({ updated_at: updatedAt }).eq('id', sessionId)
      setChatSessions((prev) => {
        const current = (prev ?? []).find((s) => s.id === sessionId)
        if (!current) return prev
        return [{ ...current, updated_at: updatedAt }, ...prev.filter((s) => s.id !== sessionId)]
      })

      if (activeSessionRef.current === sessionId) {
        // jobs는 chat_message에 저장 공간이 없어서(content는 텍스트 한 칸) 이 턴에서만 보여주고,
        // 채팅 기록을 다시 열었을 때는 텍스트 답변만 남는다.
        setMessages((prev) => [...prev, { role: 'ai', text: answer, jobs }])
      }
    } catch (err) {
      if (activeSessionRef.current === sessionId) {
        setMessages((prev) => [...prev, { role: 'ai', text: `⚠️ ${err.message}`, error: true }])
      }
    } finally {
      setSending(false)
      setSendingSessionId(null)
    }
  }

  const toggle = (index) =>
    setChecked((prev) => prev.map((v, i) => (i === index ? !v : v)))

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

  return (
    <>
    <div className="dashboard">
      <aside className="panel side-left">
        <button type="button" className="brand-row" onClick={() => onViewChange('home')}>
          <div className="brand-logo" />
          <div>
            <h1 className="brand-name">Future Drive</h1>
            <p className="brand-tagline">당신의 꿈을 현실로!</p>
          </div>
        </button>

        <h2 className="section-label">MENU</h2>
        <ul className="menu">
          {MENU.map((group) => (
            <li key={group.label} className={group.items.length > 0 ? 'menu-group has-sub' : 'menu-group'}>
              <button
                type="button"
                className={view === group.view ? 'menu-group-title active' : 'menu-group-title'}
                onClick={() => group.view && onViewChange(group.view)}
              >
                <span>{group.label}</span>
                {group.items.length > 0 && <span className="menu-chevron" aria-hidden="true" />}
              </button>
              {/* 하위 항목은 평소엔 접혀 있다가 그룹에 마우스를 올리거나(포커스 포함) 펼쳐진다 — Dashboard.css 참고 */}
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
                            if (!item.view) return // 아직 화면 없는 자리(의도된 placeholder)
                            e.preventDefault()
                            onViewChange(item.view)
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
        </div>
      </aside>

      <main className="center">
        {view === 'mypage' ? (
          <MyPage
            profile={profile}
            onChangePassword={onChangePassword}
            onAvatarChange={(url) => setProfile((prev) => (prev ? { ...prev, avatar_url: url } : prev))}
            onNameChange={(name) => setProfile((prev) => (prev ? { ...prev, name } : prev))}
            onBirthChange={(birth) => setProfile((prev) => (prev ? { ...prev, birth } : prev))}
            onOpenCareer={() => onViewChange('career')}
            resumeListRequest={resumeListRequest}
            onResumeListOpened={() => setResumeListRequest(0)}
          />
        ) : view === 'admin-jobs' ? (
          <AdminJobs />
        ) : view === 'career' ? (
          <SpecPool profile={profile} onBack={() => onViewChange('mypage')} />
        ) : view === 'roadmap' ? (
          <Roadmap profile={profile} onBack={() => onViewChange('home')} />
        ) : view === 'calendar' ? (
          <Calendar onBack={() => onViewChange('home')} />
        ) : (
          <Home
            profile={profile}
            question={question}
            setQuestion={setQuestion}
            messages={messages}
            sending={sending}
            awaitingHere={sending && sendingSessionId === activeSessionId}
            onAsk={handleAsk}
            checked={checked}
            onToggle={toggle}
          />
        )}
      </main>

      <aside className="panel side-right">
        <div className="profile-row">
          <div
            className="profile-avatar"
            style={profile?.avatar_url ? { backgroundImage: `url(${profile.avatar_url})` } : undefined}
          />
          <div>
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
          <h3 className="section-label">🎯 목표 기업</h3>
          {targetJob === undefined ? (
            <p className="sidebar-empty">불러오는 중...</p>
          ) : targetJob === null ? (
            <button type="button" className="sidebar-empty sidebar-empty-button" onClick={() => onViewChange('roadmap')}>
              아직 목표 기업을 설정하지 않았어요. 취업 로드맵에서 설정할 수 있어요.
            </button>
          ) : (
            <button type="button" className="sidebar-target-job" onClick={() => onViewChange('roadmap')}>
              <span className="sidebar-target-title">{targetJob.title}</span>
              <span className="sidebar-target-company">{targetJob.companyName}</span>
            </button>
          )}
        </div>

        <div className="sidebar-block">
          <h3 className="section-label">💼 내 커리어</h3>
          {careerHistory === null ? (
            <p className="sidebar-empty">불러오는 중...</p>
          ) : careerHistory.length === 0 ? (
            <button type="button" className="sidebar-empty sidebar-empty-button" onClick={openResumeList}>
              아직 등록한 경력이 없어요. 내 정보 &gt; 이력서 업로드에서 추가해보세요 →
            </button>
          ) : (
            careerHistory.map((entry, i) => (
              <div className="project" key={i}>
                <span className="project-period">
                  {entry.period || '?'} — {entry.periodSub || '재직중'}
                </span>
                <div className="project-body">
                  <h4>{entry.title}</h4>
                  {entry.note && <p>{entry.note}</p>}
                </div>
              </div>
            ))
          )}
        </div>

        <div className="sidebar-block">
          <h3 className="section-label">🛠️ 내 스펙</h3>
          {careerSkills === null ? (
            <p className="sidebar-empty">불러오는 중...</p>
          ) : careerSkills.length === 0 ? (
            <button type="button" className="sidebar-empty sidebar-empty-button" onClick={() => onViewChange('career')}>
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
          <h3 className="section-label">🏅 내 자격증</h3>
          {careerCerts === null ? (
            <p className="sidebar-empty">불러오는 중...</p>
          ) : careerCerts.length === 0 ? (
            <button type="button" className="sidebar-empty sidebar-empty-button" onClick={() => onViewChange('career')}>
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
          <h3 className="section-label">📁 내 프로젝트</h3>
          {careerProjects === null ? (
            <p className="sidebar-empty">불러오는 중...</p>
          ) : careerProjects.length === 0 ? (
            <button type="button" className="sidebar-empty sidebar-empty-button" onClick={() => onViewChange('career')}>
              아직 등록한 프로젝트가 없어요. 내 정보 &gt; 경력 수정에서 추가해보세요 →
            </button>
          ) : (
            careerProjects.map((project) => (
              <div className="project" key={project.title}>
                <span className="project-period">
                  {project.start_date || '?'} — {project.end_date || '진행중'}
                </span>
                <div className="project-body">
                  <h4>{project.title}</h4>
                  {project.description && <p>{project.description}</p>}
                </div>
              </div>
            ))
          )}
        </div>
      </aside>
    </div>

    {/* zoom이 걸린 .dashboard 밖에 둬서 화면 배율과 무관하게 오른쪽 아래에 고정 */}
    <ChatbotButton />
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
function ChatJobCards({ jobs }) {
  return (
    <ul className="chat-job-cards">
      {jobs.map((job) => (
        <li className="chat-job-card" key={job.id}>
          <a
            href={job.url}
            target="_blank"
            rel="noreferrer"
            className="chat-job-card-title"
          >
            {job.title}
          </a>
          <p className="chat-job-card-meta">
            {[job.company, job.career, job.location].filter(Boolean).join(' · ')}
          </p>
          <p className="chat-job-card-url">{job.url}</p>
          <p className="chat-job-card-fact">
            {job.matchedSkills?.length > 0
              ? `내 스펙과 일치: ${job.matchedSkills.join(', ')}`
              : '내 등록된 기술과 일치하는 요구 기술은 없어요.'}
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
  )
}

function Home({ profile, question, setQuestion, messages, sending, awaitingHere, onAsk, checked, onToggle }) {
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

  return (
    <>
      <section className="panel cream welcome">
        <h2 className="welcome-title">WELCOME</h2>
        <p className="welcome-subtitle">무엇이든 물어보세요!</p>

        <div className="answer-area">
          {messages.length === 0 ? (
            <span className="answer-placeholder">궁금한게 있으면 얼마든지 물어보라구!</span>
          ) : (
            messages.map((message, i) => (
              <div className={`chat-row ${message.role}${message.error ? ' error' : ''}`} key={i}>
                <div className="chat-col">
                  <p className="chat-bubble">{renderWithLinks(message.text)}</p>
                  {message.jobs?.length > 0 && <ChatJobCards jobs={message.jobs} />}
                </div>
              </div>
            ))
          )}
          {awaitingHere && (
            <div className="chat-row ai">
              <p className="chat-bubble chat-bubble-pending">답변을 준비하고 있어요...</p>
            </div>
          )}
          <div ref={chatEndRef} />
        </div>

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
      </section>

      <RecommendedJobs profile={profile} />

      <section className="panel cream todo">
        <div className="todo-head">
          <h2 className="todo-title">TO-DO LIST</h2>
          <button type="button" className="more-button">
            + 더보기
          </button>
        </div>
        <p className="todo-subtitle">너의 꿈을 이룰 수 있도록 도와줄게!</p>

        <ul className="todo-list">
          {TODOS.map((todo, i) => (
            <li key={todo}>
              <label>
                <input type="checkbox" checked={checked[i]} onChange={() => onToggle(i)} />
                <span>{todo}</span>
              </label>
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}

// "맞춤 공고 추천" — frontend/api/match.py(FastAPI + Gemini 임베딩)가 계산한 적합도 순으로
// 공고를 보여준다. 숫자 점수는 화면에 안 보여줌(CLAUDE.md 6번 "적합도 점수 비노출" 결정) —
// 순서로만 보여주고, 겹치는 기술 태그만 참고용으로 곁들인다.
// 먼저 저장된 결과(GET /api/match/top, 빠름)를 보고, 아직 계산한 적이 없으면(처음 로그인 등)
// 그때만 새로 계산한다(POST /api/match, 임베딩 호출이 들어가서 좀 더 걸림).
function RecommendedJobs({ profile }) {
  const [items, setItems] = useState(null) // null=로딩 중, [] = 추천할 공고 없음
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState('')

  const authHeader = async () => {
    const { data: sessionData } = await supabase.auth.getSession()
    return `Bearer ${sessionData.session?.access_token ?? ''}`
  }

  const recompute = async () => {
    setRefreshing(true)
    setError('')
    try {
      const res = await fetch('/api/match', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: await authHeader() },
        body: JSON.stringify({ limit: 15 }),
      })
      const body = await res.json().catch(() => null)
      if (!res.ok) {
        throw new Error(
          typeof body?.detail === 'string' ? body.detail : `추천 공고 계산에 실패했어요. (HTTP ${res.status})`
        )
      }
      setItems(body.slice(0, 5))
    } catch (e) {
      setError(e.message)
    } finally {
      setRefreshing(false)
    }
  }

  useEffect(() => {
    if (!profile?.id) return
    let cancelled = false

    async function load() {
      try {
        const res = await fetch('/api/match/top?size=5', { headers: { Authorization: await authHeader() } })
        const body = await res.json().catch(() => null)
        if (cancelled) return
        if (res.ok && Array.isArray(body) && body.length > 0) {
          setItems(body)
          return
        }
      } catch {
        // 조회 실패해도 아래에서 새로 계산 시도
      }
      if (!cancelled) await recompute()
    }

    load()
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?.id])

  return (
    <section className="panel cream recommended">
      <div className="recommended-head">
        <h2 className="recommended-title">맞춤 공고 추천</h2>
        <button type="button" className="more-button" onClick={recompute} disabled={refreshing}>
          {refreshing ? '분석 중...' : '다시 추천받기'}
        </button>
      </div>
      <p className="recommended-subtitle">내 기술·프로젝트·경력을 바탕으로 관련 있는 공고를 모아봤어.</p>

      {error && <p className="recommended-error">{error}</p>}

      {items === null ? (
        <p className="recommended-empty">분석 중이에요...</p>
      ) : items.length === 0 ? (
        <p className="recommended-empty">추천할 공고가 아직 없어요. 경력 수정에서 기술·프로젝트를 등록해보세요.</p>
      ) : (
        <ul className="recommended-list">
          {items.map((item) => (
            <li key={item.job_id} className="recommended-item">
              <a href={item.url} target="_blank" rel="noreferrer" className="recommended-link">
                <span className="recommended-job-title">{item.title}</span>
                <span className="recommended-company">{item.companyName}</span>
              </a>
              {item.techNames?.length > 0 && (
                <div className="recommended-tags">
                  {item.techNames.slice(0, 5).map((name) => (
                    <span key={name} className="recommended-tag">
                      {name}
                    </span>
                  ))}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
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
