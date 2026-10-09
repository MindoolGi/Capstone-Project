import { useEffect, useState } from 'react'
import { ephemeralAuthClient as supabase } from '../supabaseClient'
import { ArrowIcon, EyeIcon, EyeOffIcon } from '../components/icons.jsx'
import './Signup.css'

// 가입 과정 전체(인증번호 발송~최종 제출)는 메인 로그인 세션과 완전히 분리된 ephemeralAuthClient로
// 처리한다(위 import에서 supabase라는 이름으로 그대로 씀) — persistSession:false라 중간에 탭을
// 닫아도 세션이 브라우저에 남지 않는다. 그래서 가입을 끝내지 않고 이탈해도 "로그인은 됐는데
// 이름/생년월일이 없는 반쪽 계정" 상태로 대시보드에 들어가는 일이 생기지 않는다.

const NAME_RE = /^[A-Za-z가-힣]{2,10}$/
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const CODE_TTL = 300 // 인증번호 유효시간(초), 5분

function resolveBirthIso(yyyy, mm, dd) {
  if (!/^\d{4}$/.test(yyyy) || !/^\d{1,2}$/.test(mm) || !/^\d{1,2}$/.test(dd)) return null
  const year = Number(yyyy)
  const month = Number(mm)
  const day = Number(dd)
  if (year < 1900) return null
  const date = new Date(year, month - 1, day)
  const isRealDate =
    date.getFullYear() === year && date.getMonth() === month - 1 && date.getDate() === day
  if (!isRealDate || date > new Date()) return null // 미래 날짜 불가
  const pad = (n) => String(n).padStart(2, '0')
  return `${year}-${pad(month)}-${pad(day)}`
}

function formatTimer(seconds) {
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

export default function Signup({ onDone }) {
  const [name, setName] = useState('')
  const [birthYYYY, setBirthYYYY] = useState('')
  const [birthMM, setBirthMM] = useState('')
  const [birthDD, setBirthDD] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [passwordConfirm, setPasswordConfirm] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showPasswordConfirm, setShowPasswordConfirm] = useState(false)

  const [code, setCode] = useState('')
  const [codeSent, setCodeSent] = useState(false)
  const [emailVerified, setEmailVerified] = useState(false)
  const [timer, setTimer] = useState(0)

  const [sendingCode, setSendingCode] = useState(false)
  const [verifyingCode, setVerifyingCode] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [done, setDone] = useState(false)

  const [errors, setErrors] = useState({})
  const [notice, setNotice] = useState('')

  useEffect(() => {
    if (timer <= 0) return
    const id = setInterval(() => setTimer((t) => Math.max(0, t - 1)), 1000)
    return () => clearInterval(id)
  }, [timer])

  const birthIso = resolveBirthIso(birthYYYY, birthMM, birthDD)
  const nameValid = NAME_RE.test(name.trim())
  const birthValid = birthIso !== null
  const emailValid = EMAIL_RE.test(email.trim())
  const passwordChecks = {
    length: password.length >= 8,
    letter: /[A-Za-z]/.test(password),
    digit: /\d/.test(password),
    special: /[^A-Za-z0-9]/.test(password),
  }
  const passwordValid = Object.values(passwordChecks).every(Boolean)
  const passwordMatch = password.length > 0 && password === passwordConfirm
  const allFieldsValid = nameValid && birthValid && emailValid && passwordValid && passwordMatch
  const canSubmit = allFieldsValid && emailVerified && !submitting
  const emailLocked = codeSent // 인증번호를 보낸 뒤엔 이메일을 바꾸면 다시 처음부터 해야 해서 잠근다

  async function handleSendCode() {
    const fieldErrors = {}
    if (!nameValid) fieldErrors.name = '한글/영문 2~10자로 입력하세요.'
    if (!birthValid) fieldErrors.birth = '올바른 생년월일을 입력하세요.'
    if (!emailValid) fieldErrors.email = '올바른 이메일 형식을 입력하세요.'
    if (!passwordValid) fieldErrors.password = '비밀번호 규칙을 확인하세요.'
    if (!passwordMatch) fieldErrors.passwordConfirm = '비밀번호가 일치하지 않습니다.'
    setErrors(fieldErrors)
    if (Object.keys(fieldErrors).length) return

    setSendingCode(true)
    setNotice('')
    // 계정은 여기서 이미 생성된다(비밀번호 포함). 이메일 인증 전까진 로그인은 안 되고,
    // verifyOtp가 성공해야 세션이 생긴다.
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      options: { data: { name, birth: birthIso } },
    })
    setSendingCode(false)

    if (error) {
      setErrors((prev) => ({ ...prev, email: error.message }))
      return
    }

    // Supabase는 이미 가입된(확인 완료된) 이메일이어도 에러를 안 던진다(이메일 존재 여부
    // 노출 방지용 보안 정책). 대신 이 경우 identities 배열이 비어서 온다 — 이게 유일한 구분법.
    if (data?.user && data.user.identities?.length === 0) {
      setErrors((prev) => ({ ...prev, email: '이미 가입된 이메일입니다. 로그인해주세요.' }))
      return
    }

    setCodeSent(true)
    setEmailVerified(false)
    setCode('')
    setTimer(CODE_TTL)
    setNotice('이메일로 인증번호를 보냈어요. 5분 안에 입력해주세요.')
  }

  async function handleResend() {
    setSendingCode(true)
    setNotice('')
    const { error } = await supabase.auth.resend({ type: 'signup', email })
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
    const { error } = await supabase.auth.verifyOtp({ email, token: code, type: 'signup' })
    setVerifyingCode(false)

    if (error) {
      console.error('verifyOtp error:', error) // TODO: 원인 확인되면 아래 임시 상세 노출 제거
      setErrors((prev) => ({ ...prev, code: `인증번호가 올바르지 않습니다. (${error.message})` }))
      return
    }
    setEmailVerified(true)
    setErrors((prev) => {
      const { code: _drop, ...rest } = prev
      return rest
    })
    setNotice('이메일 인증이 완료됐어요.')
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (!canSubmit) return

    setSubmitting(true)
    setErrors((prev) => {
      const { submit: _drop, ...rest } = prev
      return rest
    })

    // signUp 트리거가 id/email만 넣어뒀으니 이름/생년월일을 채워 넣는다.
    const { data: userData, error: getUserError } = await supabase.auth.getUser()
    const uid = userData?.user?.id

    if (getUserError || !uid) {
      console.error('getUser error:', getUserError)
      setErrors((prev) => ({ ...prev, submit: '세션 확인에 실패했어요. 처음부터 다시 시도해주세요.' }))
      setSubmitting(false)
      return
    }

    // 인증번호 발송 시점의 비밀번호로 계정이 이미 만들어져 있는데, 그 뒤에도 비밀번호 입력칸은
    // 계속 수정 가능하게 열어두고 — 최종 가입 버튼을 누르는 지금 시점에 현재 입력된 값으로
    // 다시 맞춰준다. 발송 이후 안 바꿨으면 같은 값을 다시 쓰는 것뿐이라 "문제 없다"고 생각했는데,
    // 실제로 테스트해보니 Supabase가 "새 비밀번호가 기존과 같으면" 이 호출 자체를 422로 거부한다
    // (New password should be different from the old password) — 그 결과 비밀번호 칸을 안 건드린
    // (제일 흔한) 경우엔 매번 여기서 막혀서 이름/생년월일 저장까지 못 가고 가입이 실패하고 있었다.
    // 그 에러만 "이미 이 비밀번호가 맞다"는 뜻이라 성공으로 간주하고 넘어간다.
    const { error: passwordError } = await supabase.auth.updateUser({ password })
    const isSamePasswordNoop = passwordError?.message?.includes('different from the old password')
    if (passwordError && !isSamePasswordNoop) {
      console.error('비밀번호 반영 실패:', passwordError)
      setErrors((prev) => ({ ...prev, submit: `비밀번호 저장 실패: ${passwordError.message}` }))
      setSubmitting(false)
      return
    }

    const { data: updated, error: updateError } = await supabase
      .from('user')
      .update({ name, birth: birthIso })
      .eq('id', uid)
      .select()

    if (updateError) {
      console.error('user 테이블 update 실패:', updateError)
      setErrors((prev) => ({ ...prev, submit: `프로필 저장 실패: ${updateError.message}` }))
      setSubmitting(false)
      return
    }
    if (!updated || updated.length === 0) {
      // RLS에 막히면 에러 없이 0건 수정으로 조용히 끝나기도 해서 따로 체크한다.
      console.error('user 테이블 update가 0건 반영됨. uid:', uid)
      setErrors((prev) => ({ ...prev, submit: '프로필 저장에 실패했어요 (권한 문제일 수 있음).' }))
      setSubmitting(false)
      return
    }

    await supabase.auth.signOut() // 메모리에만 있던 임시 세션 정리(정리 안 해도 탭 닫으면 사라지지만 깔끔하게)
    setSubmitting(false)
    setDone(true)
  }

  if (done) {
    return (
      <div className="signup-page">
        <div className="signup-card signup-done">
          <h2 className="signup-title">가입이 완료되었습니다</h2>
          <p className="signup-subtitle">이제 로그인해서 Future Drive를 시작해보세요.</p>
          <button type="button" className="signup-primary-button" onClick={onDone}>
            로그인하러 가기
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="signup-page">
      <form className="signup-card" onSubmit={handleSubmit}>
        <h2 className="signup-title">회원가입</h2>
        <p className="signup-subtitle">FUTURE DRIVE에 오신 것을 환영합니다!</p>

        <div className="field email-field">
          <input
            type="email"
            placeholder="이메일"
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
            {codeSent ? (timer > 0 ? `재발송 ${formatTimer(timer)}` : '재발송') : '인증번호 발송'}
          </button>
        </div>
        {errors.email && <p className="field-error">{errors.email}</p>}
        {!codeSent && (
          <p className="field-notice">아래 비밀번호·이름·생년월일까지 입력한 후 눌러주세요.</p>
        )}

        {codeSent && !emailVerified && (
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
        {emailVerified && <p className="field-success">이메일 인증 완료</p>}
        {notice && !errors.code && <p className="field-notice">{notice}</p>}

        <div className="field">
          <input
            type={showPassword ? 'text' : 'password'}
            placeholder="비밀번호"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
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
        {password.length > 0 && (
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
            placeholder="비밀번호 확인"
            value={passwordConfirm}
            onChange={(e) => setPasswordConfirm(e.target.value)}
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
        {passwordConfirm.length > 0 && !passwordMatch && (
          <p className="field-error">비밀번호가 일치하지 않습니다.</p>
        )}

        <div className="field">
          <input
            type="text"
            placeholder="이름"
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={10}
          />
        </div>
        {errors.name && <p className="field-error">{errors.name}</p>}

        <div className="field birth-field">
          <span className="birth-label">생년월일</span>
          <div className="birth-inputs">
            <input
              type="text"
              inputMode="numeric"
              className="birth-year"
              placeholder="YYYY"
              maxLength={4}
              value={birthYYYY}
              onChange={(e) => setBirthYYYY(e.target.value.replace(/\D/g, ''))}
            />
            <span>/</span>
            <input
              type="text"
              inputMode="numeric"
              placeholder="MM"
              maxLength={2}
              value={birthMM}
              onChange={(e) => setBirthMM(e.target.value.replace(/\D/g, ''))}
            />
            <span>/</span>
            <input
              type="text"
              inputMode="numeric"
              placeholder="DD"
              maxLength={2}
              value={birthDD}
              onChange={(e) => setBirthDD(e.target.value.replace(/\D/g, ''))}
            />
          </div>
        </div>
        {errors.birth && <p className="field-error">{errors.birth}</p>}

        {errors.submit && <p className="field-error">{errors.submit}</p>}

        <button type="submit" className="submit-button" aria-label="회원가입" disabled={!canSubmit}>
          <ArrowIcon />
        </button>

        <div className="links">
          <a href="#login" onClick={(e) => { e.preventDefault(); onDone() }}>이미 계정이 있으신가요? 로그인</a>
        </div>
      </form>
    </div>
  )
}
