import { useEffect, useState } from 'react'
import MyPage from './MyPage.jsx'
import './Dashboard.css'

const MENU = [
  { label: '내 정보', view: 'mypage', items: ['경력 수정', '이력서 업로드', '간단 요약'] },
  { label: '취업 로드맵', items: ['목표기업 설정', '비교분석', '추천학습'] },
  { label: 'TO-DO LIST', items: [] },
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

export default function Dashboard() {
  const [view, setView] = useState('home')
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [checked, setChecked] = useState(() => TODOS.map(() => true))
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'light')

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('theme', theme)
  }, [theme])

  const handleAsk = (e) => {
    e.preventDefault()
    // TODO: LLM API 연동
    setAnswer(question)
    setQuestion('')
  }

  const toggle = (index) =>
    setChecked((prev) => prev.map((v, i) => (i === index ? !v : v)))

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
          <MyPage />
        ) : (
          <Home
            question={question}
            setQuestion={setQuestion}
            answer={answer}
            onAsk={handleAsk}
            checked={checked}
            onToggle={toggle}
          />
        )}
      </main>

      <aside className="panel side-right">
        <div className="profile-row">
          <div className="profile-avatar" />
          <div>
            <h2 className="profile-name">MINSOO JUNG</h2>
            <p className="profile-desc">
              백엔드개발자를 꿈꾸는 강남대학교 ICT융합공학부 소프트웨어전공 학생입니다
            </p>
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

function Home({ question, setQuestion, answer, onAsk, checked, onToggle }) {
  return (
    <>
      <section className="panel cream welcome">
        <h2 className="welcome-title">WELCOME</h2>
        <p className="welcome-subtitle">무엇이든 물어보세요!</p>

        <div className="answer-area">
          {answer ? answer : <span className="answer-placeholder">궁금한게 있으면 얼마든지 물어보라구!</span>}
        </div>

        <form className="ask-row" onSubmit={onAsk}>
          <input
            type="text"
            placeholder="무엇이 궁금하신가요?"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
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
