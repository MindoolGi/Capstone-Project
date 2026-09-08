import { useState } from 'react'
import useFitScale from '../useFitScale.js'
import './Login.css'

// 로그인 카드(650px)와 좌우 여백이 원본 크기로 들어가는 최소 폭
const DESIGN_WIDTH = 700

export default function Login({ onSuccess }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)

  useFitScale(DESIGN_WIDTH)

  const handleSubmit = (e) => {
    e.preventDefault()
    // TODO: 로그인 API 연동. 지금은 제출하면 바로 메인 페이지로 넘어간다.
    onSuccess()
  }

  return (
    <div className="login-page">
      <form className="login-card" onSubmit={handleSubmit}>
        <h2 className="login-title">로그인</h2>
        <p className="login-subtitle">오늘의 로그인이 당신의 첫 출근이 될 수 있도록</p>

        <div className="field">
          <input
            type="text"
            placeholder="계정이름"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
          />
        </div>

        <div className="field">
          <input
            type={showPassword ? 'text' : 'password'}
            placeholder="비밀번호"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
          />
          <button
            type="button"
            className="eye-button"
            onClick={() => setShowPassword((v) => !v)}
            aria-label={showPassword ? '비밀번호 숨기기' : '비밀번호 표시'}
          >
            {showPassword ? <EyeIcon /> : <EyeOffIcon />}
          </button>
        </div>

        <button type="submit" className="submit-button" aria-label="로그인">
          <ArrowIcon />
        </button>

        <div className="links">
          <a href="#signup">회원가입</a>
          <a href="#find">아이디 / 비밀번호 찾기</a>
        </div>
      </form>
    </div>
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

function EyeOffIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M3 10c2.5 3.2 5.6 4.8 9 4.8S18.5 13.2 21 10M6 13.6 4.4 16.2M18 13.6l1.6 2.6M10.2 15.3 9.6 18.3M13.8 15.3l.6 3"
        stroke="#8a8f98"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
    </svg>
  )
}

function EyeIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"
        stroke="#8a8f98"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
      <circle cx="12" cy="12" r="3" stroke="#8a8f98" strokeWidth="1.6" />
    </svg>
  )
}
