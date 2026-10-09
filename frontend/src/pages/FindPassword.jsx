import { useEffect, useState } from 'react'
import { supabase, ephemeralAuthClient } from '../supabaseClient'
import { ArrowIcon, EyeIcon, EyeOffIcon } from '../components/icons.jsx'
import './Signup.css' // 인증 화면 공통 스타일(카드/필드/버튼) 재사용
import './FindPassword.css'

// 인증번호 확인~비밀번호 변경은 메인 로그인 세션(supabase)이 아니라 ephemeralAuthClient로
// 처리한다 — 안 그러면 인증번호만 확인하고 새 비밀번호를 실제로 입력하지 않은 채 탭을 닫아도
// (recovery 타입 verifyOtp가 그 자체로 정상 로그인 세션을 만들기 때문에) 비밀번호를 바꾸지 않고도
// 로그인된 상태가 브라우저에 남는 문제가 있었다. ephemeralAuthClient는 persistSession:false라
// 중간에 이탈하면 그냥 사라진다. 로그인 상태(마이페이지)에서 들어온 흐름이어도 이 화면 안에서는
// ephemeralAuthClient만 쓰고, 기존 로그인 세션(supabase)은 건드리지 않다가 성공했을 때만 같이
// 로그아웃한다(기존 스펙 유지: 비밀번호 변경 성공하면 항상 다시 로그인하게 함).

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const CODE_TTL = 300 // 인증번호 유효시간(초), 5분

function formatTimer(seconds) {
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

export default function FindPassword({ onBack, onDone, lockedEmail }) {
  const [email, setEmail] = useState(lockedEmail ?? '')
  const [code, setCode] = useState('')
  const [codeSent, setCodeSent] = useState(false)
  const [emailVerified, setEmailVerified] = useState(false)
  const [timer, setTimer] = useState(0)

  const [newPassword, setNewPassword] = useState('')
  const [newPasswordConfirm, setNewPasswordConfirm] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showPasswordConfirm, setShowPasswordConfirm] = useState(false)

  const [sendingCode, setSendingCode] = useState(false)
  const [verifyingCode, setVerifyingCode] = useState(false)
  const [resetting, setResetting] = useState(false)
  const [done, setDone] = useState(false)

  const [errors, setErrors] = useState({})
  const [notice, setNotice] = useState('')

  useEffect(() => {
    if (timer <= 0) return
    const id = setInterval(() => setTimer((t) => Math.max(0, t - 1)), 1000)
    return () => clearInterval(id)
  }, [timer])

  const emailValid = EMAIL_RE.test(email.trim())
  // 로그인 상태에서 들어온 흐름(lockedEmail 전달됨)은 본인 계정 이메일로 고정 — 다른
  // 계정 이메일을 잘못 입력해서 세션이 엉뚱한 계정으로 바뀌는 사고를 막는다.
  const emailLocked = codeSent || Boolean(lockedEmail)
  const passwordChecks = {
    length: newPassword.length >= 8,
    letter: /[A-Za-z]/.test(newPassword),
    digit: /\d/.test(newPassword),
    special: /[^A-Za-z0-9]/.test(newPassword),
  }
  const passwordValid = Object.values(passwordChecks).every(Boolean)
  const passwordMatch = newPassword.length > 0 && newPassword === newPasswordConfirm
  const canReset = passwordValid && passwordMatch && !resetting

  async function handleSendCode() {
    if (!emailValid) {
      setErrors({ email: '올바른 이메일 형식을 입력하세요.' })
      return
    }
    setErrors({})
    setSendingCode(true)
    setNotice('')
    // 가입 여부와 상관없이 항상 같은 응답을 준다(이메일 존재 노출 방지). 실제 가입된
    // 계정이면 코드가 오고, 아니면 조용히 아무 일도 안 일어난다.
    const { error } = await ephemeralAuthClient.auth.resetPasswordForEmail(email)
    setSendingCode(false)

    if (error) {
      setErrors({ email: error.message })
      return
    }

    setCodeSent(true)
    setCode('')
    setTimer(CODE_TTL)
    setNotice('가입된 이메일이면 인증번호가 발송됐을 거예요. 5분 안에 입력해주세요.')
  }

  async function handleResend() {
    setSendingCode(true)
    setNotice('')
    const { error } = await ephemeralAuthClient.auth.resetPasswordForEmail(email)
    setSendingCode(false)
    if (error) {
      setNotice(`재발송 실패: ${error.message}`)
      return
    }
    setTimer(CODE_TTL)
    setNotice('인증번호를 다시 보냈어요.')
  }

  async function handleVerifyCode() {
    if (code.length !== 8) return
    setVerifyingCode(true)
    const { error } = await ephemeralAuthClient.auth.verifyOtp({ email, token: code, type: 'recovery' })
    setVerifyingCode(false)

    if (error) {
      setErrors((prev) => ({ ...prev, code: '인증번호가 올바르지 않거나 만료됐어요.' }))
      return
    }
    setEmailVerified(true)
    setErrors({})
    setNotice('인증이 완료됐어요. 새 비밀번호를 입력해주세요.')
  }

  async function handleReset(e) {
    e.preventDefault()
    if (!canReset) return

    setResetting(true)
    const { error } = await ephemeralAuthClient.auth.updateUser({ password: newPassword })
    if (error) {
      setErrors({ reset: `비밀번호 변경 실패: ${error.message}` })
      setResetting(false)
      return
    }
    // ephemeralAuthClient의 임시 세션 정리 + (로그인 상태에서 들어온 흐름이면) 기존 로그인
    // 세션도 같이 로그아웃 — 비밀번호를 바꿨으면 항상 새 비밀번호로 다시 로그인하게 한다(기존 스펙).
    await ephemeralAuthClient.auth.signOut()
    await supabase.auth.signOut()
    setResetting(false)
    setDone(true)
  }

  if (done) {
    return (
      <div className="signup-page">
        <div className="signup-card signup-done">
          <h2 className="signup-title">비밀번호가 변경되었습니다</h2>
          <p className="signup-subtitle">새 비밀번호로 다시 로그인해주세요.</p>
          <button type="button" className="signup-primary-button" onClick={onDone}>
            로그인하러 가기
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="signup-page">
      <div className="signup-card">
        <button type="button" className="back-button" onClick={onBack} aria-label="로그인으로 돌아가기">
          ←
        </button>

        <h2 className="signup-title">비밀번호 찾기</h2>
        <p className="signup-subtitle">비밀번호 없으셔도 돼요</p>

        {!emailVerified ? (
          <>
            <div className="field email-field">
              <input
                type="email"
                placeholder="가입한 이메일"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                disabled={emailLocked}
                autoComplete="email"
              />
              <button
                type="button"
                className="code-button"
                onClick={codeSent ? handleResend : handleSendCode}
                disabled={sendingCode || (codeSent && timer > 0)}
              >
                {codeSent ? (timer > 0 ? `재발송 ${formatTimer(timer)}` : '재발송') : '인증번호 받기'}
              </button>
            </div>
            {errors.email && <p className="field-error">{errors.email}</p>}

            {codeSent && (
              <div className="field code-field">
                <input
                  type="text"
                  inputMode="numeric"
                  placeholder="인증번호 8자리"
                  maxLength={8}
                  value={code}
                  onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
                />
                <button
                  type="button"
                  className="code-button"
                  onClick={handleVerifyCode}
                  disabled={verifyingCode || code.length !== 8}
                >
                  확인
                </button>
              </div>
            )}
            {errors.code && <p className="field-error">{errors.code}</p>}
            {notice && <p className="field-notice">{notice}</p>}
          </>
        ) : (
          <form onSubmit={handleReset} className="findpw-reset-form">
            <div className="field">
              <input
                type={showPassword ? 'text' : 'password'}
                placeholder="새 비밀번호"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                autoComplete="new-password"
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
            {newPassword.length > 0 && (
              <ul className="password-checklist">
                <li className={passwordChecks.length ? 'ok' : ''}>8자 이상</li>
                <li className={passwordChecks.letter ? 'ok' : ''}>영문 포함</li>
                <li className={passwordChecks.digit ? 'ok' : ''}>숫자 포함</li>
                <li className={passwordChecks.special ? 'ok' : ''}>특수문자 포함</li>
              </ul>
            )}

            <div className="field">
              <input
                type={showPasswordConfirm ? 'text' : 'password'}
                placeholder="새 비밀번호 재입력"
                value={newPasswordConfirm}
                onChange={(e) => setNewPasswordConfirm(e.target.value)}
                autoComplete="new-password"
              />
              <button
                type="button"
                className="eye-button"
                onClick={() => setShowPasswordConfirm((v) => !v)}
                aria-label={showPasswordConfirm ? '비밀번호 숨기기' : '비밀번호 표시'}
              >
                {showPasswordConfirm ? <EyeIcon /> : <EyeOffIcon />}
              </button>
            </div>
            {newPasswordConfirm.length > 0 && !passwordMatch && (
              <p className="field-error">비밀번호가 일치하지 않습니다.</p>
            )}
            {errors.reset && <p className="field-error">{errors.reset}</p>}

            <button type="submit" className="submit-button" aria-label="비밀번호 재설정" disabled={!canReset}>
              <ArrowIcon />
            </button>
          </form>
        )}
      </div>
    </div>
  )
}
