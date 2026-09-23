import { useEffect, useRef, useState } from 'react'
import { supabase } from '../supabaseClient'
import MyPage from './MyPage.jsx'
import AdminJobs from './AdminJobs.jsx'
import './Dashboard.css'

const MENU = [
  { label: '내 정보', view: 'mypage', items: ['경력 수정', '이력서 업로드', '간단 요약'] },
  { label: '취업 로드맵', items: ['목표기업 설정', '비교분석', '추천학습'] },
  { label: 'TO-DO LIST', items: [] },
  { label: '채용공고 DB', view: 'admin-jobs', items: [] },
]

const CONTACT_STATIC = [
  ['Instagram', 'minverlasting'],
  ['KakaoTalk', 'mindoolgi_'],
  ['Mastodon', 'aaaaa'],
  ['X', 'aaaaa'],
]

const TODOS = [
  '너는 지금 프로젝트가 많이 부족해. 그래서 추천한 오늘의 OO 프로젝트 진행은 완료했어?',
  '너의 목표 기업에 부합하기 위해서는 너의 Python 기술을 증명할 수 있는 방법이 부족해. 이를 위해 Python 공부 및 실습을 진행했어?',
  '너의 목표 기업은 "정보처리기사" 자격증이 필수로 요구돼. 정보처리기사 시험 일정을 확인하고, 공부를 진행했어?',
  '오늘의 투두리스트를 전부 완료했어? 그러면 이제 휴식도 취하고 취미생활도 즐겨볼까! 😊',
]

const PROJECTS = [
  {
    period: '2025 — 2026',
    title: 'PYTHON AI WEB PROJECT',
    desc: 'Kangnam Univ. Capstone Design',
    thumb: true,
  },
  {
    period: '2026 — NOW',
    title: 'AI Service Project',
    desc: 'Kangnam Univ.',
    thumb: false,
  },
]

const ACHIEVEMENT_RATE = 75

const DEFAULT_BIO = '이곳에 자기소개를 해주세요!'

export default function Dashboard({ onChangePassword, view, onViewChange }) {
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

  const handleAsk = (e) => {
    e.preventDefault()
    const text = question.trim()
    if (!text) return

    // TODO: LLM API 연동 — 지금은 입력을 그대로 되돌려주는 임시 응답
    setMessages((prev) => [
      ...prev,
      { role: 'user', text },
      { role: 'ai', text },
    ])
    setQuestion('')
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
            <li key={group.label}>
              <button
                type="button"
                className={view === group.view ? 'active' : undefined}
                onClick={() => group.view && onViewChange(group.view)}
              >
                {group.label}
              </button>
              {group.items.length > 0 && (
                <ul>
                  {group.items.map((item) => (
                    <li key={item}>
                      <a href={`#${item}`}>{item}</a>
                    </li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ul>

        <h2 className="section-label">Contact</h2>
        <dl className="contact">
          <div className="contact-row">
            <dt>Mail</dt>
            <dd>{profile?.email ?? '불러오는 중...'}</dd>
          </div>
          {CONTACT_STATIC.map(([key, value]) => (
            <div className="contact-row" key={key}>
              <dt>{key}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>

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
          />
        ) : view === 'admin-jobs' ? (
          <AdminJobs />
        ) : (
          <Home
            question={question}
            setQuestion={setQuestion}
            messages={messages}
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

        <h3 className="section-label">My Career</h3>
        <ul className="career">
          <li>C</li>
          <li>JAVA</li>
          <li>Database</li>
        </ul>

        <h3 className="section-label">PROJECT COLLECTION</h3>
        {PROJECTS.map((project) => (
          <div className="project" key={project.title}>
            <span className="project-period">{project.period}</span>
            <div className="project-body">
              <h4>{project.title}</h4>
              <p>{project.desc}</p>
              {project.thumb && <div className="project-thumb" />}
            </div>
          </div>
        ))}

        <h3 className="section-label">목표 기업</h3>
        <div className="project">
          <span className="project-period">2026</span>
          <div className="project-body">
            <h4>NAVER</h4>
            <ul className="career">
              <li>AI Developer</li>
            </ul>
          </div>
        </div>

        <div className="achievement">
          <Donut value={ACHIEVEMENT_RATE} />
          <span className="achievement-label">예상 달성률: {ACHIEVEMENT_RATE}%</span>
        </div>
      </aside>
    </div>
  )
}

function Home({ question, setQuestion, messages, onAsk, checked, onToggle }) {
  const chatEndRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [messages])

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
              <div className={`chat-row ${message.role}`} key={i}>
                <p className="chat-bubble">{message.text}</p>
              </div>
            ))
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
          <button type="submit" className="ask-button" aria-label="질문 보내기">
            <ArrowIcon />
          </button>
        </form>
      </section>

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

function Donut({ value }) {
  const radius = 42
  const circumference = 2 * Math.PI * radius

  return (
    <svg className="donut" width="128" height="128" viewBox="0 0 120 120" role="img" aria-label={`달성률 ${value}%`}>
      <g transform="rotate(-90 60 60)">
        <circle cx="60" cy="60" r={radius} fill="none" stroke="#f5c342" strokeWidth="30" />
        <circle
          cx="60"
          cy="60"
          r={radius}
          fill="none"
          stroke="#d92b2b"
          strokeWidth="30"
          strokeDasharray={`${(circumference * value) / 100} ${circumference}`}
        />
      </g>
      <circle
        cx="60"
        cy="60"
        r="32"
        fill="none"
        stroke="var(--panel-bg)"
        strokeWidth="3"
        strokeDasharray="2 6"
        strokeLinecap="round"
      />
    </svg>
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
