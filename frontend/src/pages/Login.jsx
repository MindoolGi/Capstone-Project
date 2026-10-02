import { useState } from 'react'
import { supabase } from '../supabaseClient'
import { ArrowIcon, EyeIcon, EyeOffIcon } from '../components/icons.jsx'
import useFitScale from '../useFitScale.js'
import './Login.css'

export default function Login({ onSignupClick, onFindPasswordClick }) {
  useFitScale(700)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!email || !password) {
      setError('이메일과 비밀번호를 입력하세요.')
      return
    }

    setLoading(true)
    setError('')
    const { error: signInError } = await supabase.auth.signInWithPassword({ email, password })
    setLoading(false)

    if (signInError) {
      setError('이메일 또는 비밀번호가 올바르지 않습니다.')
      return
    }
    // 로그인 성공 시 App.jsx의 onAuthStateChange가 세션을 감지해서 대시보드로 넘어간다.
  }

  return (
    <div className="login-page">
      <form className="login-card" onSubmit={handleSubmit}>
        <h2 className="login-title">로그인</h2>
        <p className="login-subtitle">오늘의 로그인이 당신의 첫 출근이 될 수 있도록</p>

        <div className="field">
          <input
            type="email"
            placeholder="이메일"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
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

        {error && <p className="form-error">{error}</p>}

        <button type="submit" className="submit-button" aria-label="로그인" disabled={loading}>
          <ArrowIcon />
        </button>

        <div className="links">
          <a href="#signup" onClick={(e) => { e.preventDefault(); onSignupClick() }}>회원가입</a>
          <a href="#find" onClick={(e) => { e.preventDefault(); onFindPasswordClick() }}>비밀번호 찾기</a>
        </div>
      </form>
    </div>
  )
}
