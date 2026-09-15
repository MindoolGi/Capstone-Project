import { useState } from 'react'
import useFitScale from '../useFitScale.js'
import { supabase } from '../supabaseClient.js'
import './Login.css'

// 로그인 카드(650px)와 좌우 여백이 원본 크기로 들어가는 최소 폭
const DESIGN_WIDTH = 700

export default function Signup({ onSuccess, onBackToLogin }) {
  const [step, setStep] = useState('form') // 'form' | 'verify'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [otp, setOtp] = useState('')
  const [error, setError] = useState('')
  const [info, setInfo] = useState('')
  const [loading, setLoading] = useState(false)

  useFitScale(DESIGN_WIDTH)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setInfo('')

    if (password !== confirmPassword) {
      setError('비밀번호가 일치하지 않습니다.')
      return
    }

    setLoading(true)
    const { data, error: signUpError } = await supabase.auth.signUp({ email: email.trim(), password })
    setLoading(false)

    if (signUpError) {
      setError(signUpError.message)
      return
    }

    if (data.session) {
      onSuccess()
      return
    }

    // 이메일 확인이 켜져 있으면 세션 없이 가입만 완료되고, 인증번호 입력 단계로 넘어간다.
    setStep('verify')
  }

  const handleVerify = async (e) => {
    e.preventDefault()
    setError('')
    setInfo('')
    setLoading(true)

    const { data, error: verifyError } = await supabase.auth.verifyOtp({
      email: email.trim(),
      token: otp.trim(),
      type: 'signup',
    })

    setLoading(false)

    if (verifyError) {
      setError(verifyError.message)
      return
    }

    if (data.session) {
      onSuccess()
    }
  }

  const handleResend = async () => {
    setError('')
    setInfo('')
    const { error: resendError } = await supabase.auth.resend({ type: 'signup', email })

    if (resendError) {
      setError(resendError.message)
      return
    }

    setInfo('인증번호를 다시 보냈습니다.')
  }

  if (step === 'verify') {
    return (
      <div className="login-page">
        <form className="login-card" onSubmit={handleVerify}>
          <h2 className="login-title">이메일 인증</h2>
          <p className="login-subtitle">{email}로 받은 인증번호를 입력해주세요</p>

          <div className="field">
            <input
              type="text"
              inputMode="numeric"
              placeholder="인증번호 6자리"
              value={otp}
              onChange={(e) => setOtp(e.target.value)}
              autoComplete="one-time-code"
              required
            />
          </div>

          {error && <p className="login-error">{error}</p>}
          {info && <p className="login-info">{info}</p>}

          <button type="submit" className="submit-button" aria-label="인증 확인" disabled={loading}>
            <ArrowIcon />
          </button>

          <div className="links">
            <a
              href="#resend"
              onClick={(e) => {
                e.preventDefault()
                handleResend()
              }}
            >
              인증번호 다시 받기
            </a>
            <a
              href="#login"
              onClick={(e) => {
                e.preventDefault()
                onBackToLogin()
              }}
            >
              로그인으로 돌아가기
            </a>
          </div>
        </form>
      </div>
    )
  }

  return (
    <div className="login-page">
      <form className="login-card" onSubmit={handleSubmit}>
        <h2 className="login-title">회원가입</h2>
        <p className="login-subtitle">오늘의 가입이 당신의 첫 출근이 될 수 있도록</p>

        <div className="field">
          <input
            type="email"
            placeholder="이메일"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            required
          />
        </div>

        <div className="field">
          <input
            type={showPassword ? 'text' : 'password'}
            placeholder="비밀번호"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="new-password"
            minLength={6}
            required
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

        <div className="field">
          <input
            type={showPassword ? 'text' : 'password'}
            placeholder="비밀번호 확인"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            autoComplete="new-password"
            minLength={6}
            required
          />
        </div>

        {error && <p className="login-error">{error}</p>}
        {info && <p className="login-info">{info}</p>}

        <button type="submit" className="submit-button" aria-label="회원가입" disabled={loading}>
          <ArrowIcon />
        </button>

        <div className="links">
          <a
            href="#login"
            onClick={(e) => {
              e.preventDefault()
              onBackToLogin()
            }}
          >
            이미 계정이 있으신가요? 로그인
          </a>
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
