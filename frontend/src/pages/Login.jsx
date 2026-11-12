import { useState } from 'react'
import { supabase } from '../supabaseClient'
import { ArrowIcon, EyeIcon, EyeOffIcon, LockIcon, MailIcon } from '../components/icons.jsx'
import './Login.css'

// 로그인 화면(2026-11-12 디자인 개편 — "살짝 구식 느낌"이라는 피드백): 시작 화면 사진 위에 반투명 유리 카드,
// 라벨 + 아이콘이 붙은 입력칸, 글자가 있는 가로 버튼. 클래스는 전부 login- 접두사 — 예전 .field/.links 같은 이름은
// 회원가입·비밀번호 찾기 화면과 겹쳐서 서로의 스타일이 섞였다. 테스트(tests/e2e, tests/system)가 입력칸 안내 문구
// ("이메일"/"비밀번호"), "로그인" 버튼 이름, .form-error로 이 화면을 찾으니 바꿀 때 같이 볼 것.
export default function Login({ onSignupClick, onFindPasswordClick }) {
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
      <form className="login-card" onSubmit={handleSubmit} noValidate>
        <div className="login-brand">
          <span className="login-brand-mark" aria-hidden="true">
            FD
          </span>
          <span className="login-brand-name">Future Drive</span>
        </div>

        <h2 className="login-title">다시 오신 걸 환영해요</h2>
        <p className="login-subtitle">오늘의 로그인이 당신의 첫 출근이 될 수 있도록</p>

        <div className="login-field">
          <label className="login-label" htmlFor="login-email">
            이메일
          </label>
          <div className="login-input-wrap">
            <MailIcon className="login-input-icon" />
            <input
              id="login-email"
              type="email"
              placeholder="이메일 주소를 입력하세요"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              aria-invalid={Boolean(error)}
            />
          </div>
        </div>

        <div className="login-field">
          <div className="login-label-row">
            <label className="login-label" htmlFor="login-password">
              비밀번호
            </label>
            <a
              href="#find"
              className="login-text-link"
              onClick={(e) => {
                e.preventDefault()
                onFindPasswordClick()
              }}
            >
              비밀번호 찾기
            </a>
          </div>
          <div className="login-input-wrap">
            <LockIcon className="login-input-icon" />
            <input
              id="login-password"
              type={showPassword ? 'text' : 'password'}
              placeholder="비밀번호를 입력하세요"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              aria-invalid={Boolean(error)}
            />
            <button
              type="button"
              className="login-eye-button"
              onClick={() => setShowPassword((v) => !v)}
              aria-label={showPassword ? '비밀번호 숨기기' : '비밀번호 표시'}
            >
              {showPassword ? <EyeIcon /> : <EyeOffIcon />}
            </button>
          </div>
        </div>

        {error && (
          <p className="form-error login-alert" role="alert">
            {error}
          </p>
        )}

        <button type="submit" className="login-submit" disabled={loading}>
          {loading ? (
            <>
              <span className="login-spinner" aria-hidden="true" />
              로그인 중...
            </>
          ) : (
            <>
              로그인
              <ArrowIcon />
            </>
          )}
        </button>

        <p className="login-footer">
          아직 계정이 없으신가요?{' '}
          <a
            href="#signup"
            className="login-text-link strong"
            onClick={(e) => {
              e.preventDefault()
              onSignupClick()
            }}
          >
            회원가입
          </a>
        </p>
      </form>
    </div>
  )
}
