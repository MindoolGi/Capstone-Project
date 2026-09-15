import { useEffect, useRef, useState } from 'react'
import MyPage from './MyPage.jsx'
import useFitScale from '../useFitScale.js'
import { supabase } from '../supabaseClient.js'
import './Dashboard.css'

// 이 폭에서 보이는 모습이 기준이 된다. 화면이 이보다 좁으면 배치를 바꾸는 대신
// 가운데 열 비율까지 포함해 전체를 그대로 축소한다.
const DESIGN_WIDTH = 1600

const MENU = [
  { label: '내 정보', view: 'mypage', items: ['경력 수정', '이력서 업로드', '간단 요약'] },
  { label: '취업 로드맵', items: ['목표기업 설정', '비교분석', '추천학습'] },
  { label: 'TO-DO LIST', items: [] },
  { label: '캘린더', items: [] },
]

const CONTACT = [
  ['Mail', 'minverlasting@gmail.com'],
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

const DEFAULT_BIO = '이곳에 간략한 자기소개를 작성해주세요'

const EMPTY_PROFILE = {
  id: null,
  firstName: '',
  lastName: '',
  email: '',
  birth: { year: '', month: '', day: '' },
  bio: '',
  avatarUrl: null,
}

// Supabase Auth 사용자의 user_metadata를 화면에서 쓰는 모양으로 변환한다.
function toProfile(user) {
  const meta = user.user_metadata
  const [year = '', month = '', day = ''] = (meta.birth ?? '').split('-')

  return {
    id: user.id,
    firstName: meta.first_name ?? '',
    lastName: meta.last_name ?? '',
    email: user.email ?? '',
    birth: { year, month, day },
    bio: meta.bio ?? '',
    avatarUrl: meta.avatar_url ?? null,
  }
}

export default function Dashboard() {
  const [view, setView] = useState('home')
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [checked, setChecked] = useState(() => TODOS.map(() => true))
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'light')
  const [profile, setProfile] = useState(EMPTY_PROFILE)
  const [bioEditing, setBioEditing] = useState(false)
  const [bioDraft, setBioDraft] = useState('')
  const [bioError, setBioError] = useState('')

  useFitScale(DESIGN_WIDTH)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('theme', theme)
  }, [theme])

  const refreshProfile = async () => {
    const { data } = await supabase.auth.getUser()
    if (data.user) setProfile(toProfile(data.user))
  }

  useEffect(() => {
    refreshProfile()
  }, [])

  // user_metadata를 갱신하고 실패하면 에러 메시지를, 성공하면 null을 돌려준다.
  const updateProfile = async (patch) => {
    const { data, error } = await supabase.auth.updateUser({ data: patch })
    if (error) return error.message

    setProfile(toProfile(data.user))
    return null
  }

  const fullName = `${profile.lastName}${profile.firstName}`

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
    setBioDraft(profile.bio)
    setBioError('')
    setBioEditing(true)
  }

  const handleBioSave = async () => {
    const message = await updateProfile({ bio: bioDraft.trim() })
    if (message) {
      setBioError(message)
      return
    }

    setBioEditing(false)
  }

  return (
    <div className="dashboard">
      <aside className="panel side-left">
        <button type="button" className="brand-row" onClick={() => setView('home')}>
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
                onClick={() => group.view && setView(group.view)}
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
          {CONTACT.map(([key, value]) => (
            <div className="contact-row" key={key}>
              <dt>{key}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>

        <button
          type="button"
          className="theme-toggle"
          onClick={() => setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'))}
          aria-pressed={theme === 'dark'}
        >
          {theme === 'dark' ? <SunIcon /> : <MoonIcon />}
          {theme === 'dark' ? '라이트 모드' : '다크 모드'}
        </button>
      </aside>

      <main className="center">
        {view === 'mypage' ? (
          <MyPage
            profile={profile}
            onUpdateProfile={updateProfile}
            onRefreshProfile={refreshProfile}
          />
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
            style={profile.avatarUrl ? { backgroundImage: `url(${profile.avatarUrl})` } : undefined}
          />
          <div>
            <h2 className="profile-name">{fullName || '이름을 등록해주세요'}</h2>
            {bioEditing ? (
              <div className="bio-editor">
                <textarea
                  value={bioDraft}
                  onChange={(e) => setBioDraft(e.target.value)}
                  rows={4}
                  autoFocus
                />
                {bioError && <p className="modal-error">{bioError}</p>}
                <div className="bio-actions">
                  <button type="button" onClick={() => setBioEditing(false)}>
                    취소
                  </button>
                  <button
                    type="button"
                    className="primary"
                    onClick={handleBioSave}
                    disabled={!bioDraft.trim()}
                  >
                    저장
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
                {profile.bio || DEFAULT_BIO}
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
