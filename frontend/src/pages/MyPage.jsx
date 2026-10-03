import { useEffect, useRef, useState } from 'react'
import { supabase } from '../supabaseClient'
import { CalendarIcon, ResumeIcon } from '../components/icons.jsx'
import Resume from './Resume.jsx'
import ResumeList from './ResumeList.jsx'
import './MyPage.css'

const NAME_RE = /^[A-Za-z가-힣]{2,10}$/

export default function MyPage({
  profile,
  onChangePassword,
  onAvatarChange,
  onNameChange,
  onBirthChange,
  onOpenCareer,
  resumeListRequest,
  onResumeListOpened,
}) {
  // null = 마이페이지 기본 화면, 'list' = 이력서 목록, 숫자 = 그 id의 이력서 편집 중
  const [resumeView, setResumeView] = useState(null)
  const [pendingUploadFile, setPendingUploadFile] = useState(null)
  const [quickUploadError, setQuickUploadError] = useState('')

  useEffect(() => {
    // resumeListRequest는 "요청 1건"을 나타내는 카운터라, 처리하자마자 부모(Dashboard)에게
    // 알려서 0으로 리셋해야 한다 — 안 그러면 MyPage가 나중에 아무 이유로 다시 마운트될 때마다
    // (예: 경력 수정에서 뒤로가기) 예전 요청이 남아있어서 또 이력서 목록으로 튕겨버린다.
    if (!resumeListRequest) return
    // resumeView가 숫자면 지금 이력서 하나를 편집 중이라는 뜻 — 저장 안 한 내용이 그냥
    // 날아가지 않도록 먼저 확인한다. 취소해도 요청 자체는 소비해서 카운터는 리셋한다.
    const shouldSwitch =
      typeof resumeView !== 'number' ||
      window.confirm('지금 편집 중인 이력서가 저장되지 않았을 수 있어요. 이력서 목록으로 이동할까요?')
    if (shouldSwitch) setResumeView('list')
    onResumeListOpened?.()
  }, [resumeListRequest])
  const [avatar, setAvatar] = useState(null) // user.avatar_url
  const [modalOpen, setModalOpen] = useState(false)
  const [preview, setPreview] = useState(null)
  const [pickedFile, setPickedFile] = useState(null)
  const [avatarSaving, setAvatarSaving] = useState(false)
  const [avatarError, setAvatarError] = useState('')
  const [name, setName] = useState('') // DB의 user.name — 성/이름 구분 없는 문자열 하나
  const [nameModalOpen, setNameModalOpen] = useState(false)
  const [nameDraft, setNameDraft] = useState('')
  const [nameSaving, setNameSaving] = useState(false)
  const [nameError, setNameError] = useState('')
  const [email, setEmail] = useState('') // 로그인 계정 이메일 — 표시만, 변경 불가
  const [birth, setBirth] = useState({ year: '', month: '', day: '' })
  const [birthModalOpen, setBirthModalOpen] = useState(false)
  const [birthDraft, setBirthDraft] = useState({ year: '', month: '', day: '' })
  const [birthSaving, setBirthSaving] = useState(false)
  const [birthError, setBirthError] = useState('')
  const birthDateInputRef = useRef(null)

  useEffect(() => {
    if (!profile) return
    setName(profile.name ?? '')
    setEmail(profile.email ?? '')
    setAvatar(profile.avatar_url ?? null)
    if (profile.birth) {
      const [year, month, day] = profile.birth.split('-')
      setBirth({ year, month, day })
    }
  }, [profile])

  // 마이페이지 메인 화면의 "UPLOAD FILE"은 특정 이력서를 고르지 않은 상태라, 새 이력서를
  // 하나 만들고 바로 편집 화면으로 들어가면서 그 파일을 넘겨준다 — Resume.jsx가
  // initialUploadFile을 받으면 마운트되자마자 자동으로 분석해서 미리 채워준다.
  const handleUpload = async (e) => {
    const file = e.target.files[0]
    e.target.value = ''
    if (!file || !profile?.id) return

    setQuickUploadError('')
    const { data, error: insertError } = await supabase
      .from('resume')
      .insert({ user_id: profile.id, title: '새 이력서' })
      .select('id')
      .single()

    if (insertError) {
      setQuickUploadError(`이력서 생성 실패: ${insertError.message}`)
      return
    }

    setPendingUploadFile(file)
    setResumeView(data.id)
  }

  const openModal = () => {
    setPreview(avatar)
    setPickedFile(null)
    setAvatarError('')
    setModalOpen(true)
  }

  const handleAvatarPick = (e) => {
    const file = e.target.files[0]
    if (!file) return
    setPickedFile(file)
    setPreview(URL.createObjectURL(file))
  }

  const handleSave = async () => {
    if (!pickedFile) {
      setModalOpen(false)
      return
    }

    setAvatarSaving(true)
    setAvatarError('')
    const { data: userData } = await supabase.auth.getUser()
    const uid = userData?.user?.id
    if (!uid) {
      setAvatarError('세션을 확인할 수 없어요.')
      setAvatarSaving(false)
      return
    }

    // 확장자 없이 고정 경로를 써서 upsert로 항상 덮어쓴다 (파일이 계속 안 쌓이게).
    // upsert가 내부적으로 "이미 있는지" 확인하려면 select 정책이 필요한데(docs/supabase_schema.sql
    // 6번 항목 참고) 그게 빠져있어서 한동안 원인불명의 RLS 오류가 났었다 — select_own 정책 추가로 해결.
    const path = `${uid}/avatar`
    const { error: uploadError } = await supabase.storage
      .from('avatars')
      .upload(path, pickedFile, { upsert: true, contentType: pickedFile.type })

    if (uploadError) {
      setAvatarError(`업로드 실패: ${uploadError.message}`)
      setAvatarSaving(false)
      return
    }

    const { data: urlData } = supabase.storage.from('avatars').getPublicUrl(path)
    // 경로가 그대로라 캐시된 옛날 이미지가 보일 수 있어서 쿼리스트링으로 캐시를 무효화한다.
    const publicUrl = `${urlData.publicUrl}?v=${Date.now()}`

    const { error: updateError } = await supabase
      .from('user')
      .update({ avatar_url: publicUrl })
      .eq('id', uid)

    setAvatarSaving(false)

    if (updateError) {
      setAvatarError(`저장 실패: ${updateError.message}`)
      return
    }

    setAvatar(publicUrl)
    onAvatarChange?.(publicUrl) // 대시보드 사이드바 아바타도 같이 갱신
    setModalOpen(false)
  }

  const openNameModal = () => {
    setNameDraft(name)
    setNameError('')
    setNameModalOpen(true)
  }

  const handleNameSave = async () => {
    const trimmed = nameDraft.trim()
    if (!NAME_RE.test(trimmed)) {
      setNameError('한글/영문 2~10자로 입력하세요.')
      return
    }

    setNameSaving(true)
    const { data: userData } = await supabase.auth.getUser()
    const uid = userData?.user?.id
    const { error } = uid
      ? await supabase.from('user').update({ name: trimmed }).eq('id', uid)
      : { error: new Error('세션을 확인할 수 없어요.') }
    setNameSaving(false)

    if (error) {
      setNameError(`저장 실패: ${error.message}`)
      return
    }

    setName(trimmed)
    onNameChange?.(trimmed) // 대시보드 사이드바 이름도 같이 갱신
    setNameModalOpen(false)
  }

  const openBirthModal = () => {
    setBirthDraft(birth)
    setBirthError('')
    setBirthModalOpen(true)
  }

  // birthDraft(연/월/일)가 유효한 날짜면 "YYYY-MM-DD"로, 아니면 빈 문자열(달력이 오늘 날짜로 열림)
  const birthDraftIso = (() => {
    const { year, month, day } = birthDraft
    if (!/^\d{4}$/.test(year) || !/^\d{1,2}$/.test(month) || !/^\d{1,2}$/.test(day)) return ''
    const pad = (n) => String(n).padStart(2, '0')
    return `${year}-${pad(Number(month))}-${pad(Number(day))}`
  })()

  const openCalendarPicker = () => {
    const input = birthDateInputRef.current
    if (!input) return
    if (input.showPicker) input.showPicker()
    else input.click() // showPicker 미지원 브라우저용 대체
  }

  const handleCalendarPick = (e) => {
    const value = e.target.value // "YYYY-MM-DD"
    if (!value) return
    const [year, month, day] = value.split('-')
    setBirthDraft({ year, month: String(Number(month)), day: String(Number(day)) })
  }

  const handleBirthSave = async () => {
    const { year, month, day } = birthDraft
    const y = Number(year)
    const m = Number(month)
    const d = Number(day)
    const date = new Date(y, m - 1, d)
    const isRealDate =
      /^\d{4}$/.test(year) &&
      /^\d{1,2}$/.test(month) &&
      /^\d{1,2}$/.test(day) &&
      date.getFullYear() === y &&
      date.getMonth() === m - 1 &&
      date.getDate() === d &&
      date <= new Date()

    if (!isRealDate) {
      setBirthError('올바른 생년월일을 입력하세요.')
      return
    }

    const pad = (n) => String(n).padStart(2, '0')
    const birthIso = `${y}-${pad(m)}-${pad(d)}`

    setBirthSaving(true)
    setBirthError('')
    const { data: userData } = await supabase.auth.getUser()
    const uid = userData?.user?.id
    const { error } = uid
      ? await supabase.from('user').update({ birth: birthIso }).eq('id', uid)
      : { error: new Error('세션을 확인할 수 없어요.') }
    setBirthSaving(false)

    if (error) {
      setBirthError(`저장 실패: ${error.message}`)
      return
    }

    // birthDraft는 사용자가 입력한 그대로(예: "9")라 패딩이 안 돼 있을 수 있다 — 저장한
    // birthIso(패딩됨)와 다른 값을 화면에 띄우면 새로고침 전후로 "9월"/"09월"처럼 표시가
    // 달라지는 불일치가 생겨서, 실제로 저장한 값에서 다시 쪼개 화면에도 똑같이 반영한다.
    const [savedYear, savedMonth, savedDay] = birthIso.split('-')
    setBirth({ year: savedYear, month: savedMonth, day: savedDay })
    onBirthChange?.(birthIso) // 대시보드 쪽 profile도 같이 갱신
    setBirthModalOpen(false)
  }

  return (
    <section className="panel cream mypage">
      <h2 className="mypage-title">MYPAGE</h2>

      {resumeView === 'list' ? (
        <ResumeList profile={profile} onOpen={(id) => setResumeView(id)} onBack={() => setResumeView(null)} />
      ) : typeof resumeView === 'number' ? (
        <Resume
          profile={profile}
          resumeId={resumeView}
          initialUploadFile={pendingUploadFile}
          onInitialUploadConsumed={() => setPendingUploadFile(null)}
          onBack={() => setResumeView('list')}
        />
      ) : (
        <>
          <button
            type="button"
            className="mypage-row mypage-row-button"
            onClick={openModal}
            aria-label="프로필 사진 변경"
          >
            <CameraIcon />
            <div className="mypage-body">
              <span className="mypage-label">프로필 사진</span>
            </div>
            <div
              className="mypage-avatar"
              style={avatar ? { backgroundImage: `url(${avatar})` } : undefined}
            />
          </button>

          <button type="button" className="mypage-row mypage-row-button" onClick={openNameModal}>
            <IdCardIcon />
            <div className="mypage-body">
              <span className="mypage-label">이름</span>
              <span className="mypage-value">{name}</span>
            </div>
          </button>

          <div className="mypage-row" title="이메일은 변경할 수 없어요">
            <MailIcon />
            <div className="mypage-body">
              <span className="mypage-label">이메일</span>
              <span className="mypage-value">{email}</span>
            </div>
          </div>

          <button type="button" className="mypage-row mypage-row-button" onClick={openBirthModal}>
            <CakeIcon />
            <div className="mypage-body">
              <span className="mypage-label">생년월일</span>
              <span className="mypage-value">
                {birth.year}년 {birth.month}월 {birth.day}일
              </span>
            </div>
          </button>

          <button
            type="button"
            className="mypage-row mypage-row-button"
            onClick={() => onChangePassword(profile?.email)}
          >
            <LockIcon />
            <div className="mypage-body">
              <span className="mypage-label">Future Drive 비밀번호</span>
              <span className="mypage-value">비밀번호 재설정하기 →</span>
            </div>
          </button>

          <button type="button" className="mypage-row mypage-row-button" onClick={onOpenCareer}>
            <CareerIcon />
            <div className="mypage-body">
              <span className="mypage-label">경력 수정</span>
              <span className="mypage-value">프로젝트/자격증/기술 전체 관리 →</span>
            </div>
          </button>

          <div className="mypage-row">
            <ResumeIcon />
            <button
              type="button"
              className="mypage-body mypage-body-button"
              onClick={() => setResumeView('list')}
            >
              <span className="mypage-label">이력서 수정 및 제출</span>
            </button>
            <label className="upload-button">
              UPLOAD FILE (PDF ONLY)
              <input type="file" accept="application/pdf" onChange={handleUpload} />
            </label>
          </div>
          {quickUploadError && <p className="field-error">{quickUploadError}</p>}
        </>
      )}

      {modalOpen && (
        <div className="avatar-modal-backdrop" onClick={() => setModalOpen(false)}>
          <div className="avatar-modal" onClick={(e) => e.stopPropagation()}>
            <h3 className="avatar-modal-title">프로필 사진 변경</h3>

            <div
              className="avatar-modal-preview"
              style={preview ? { backgroundImage: `url(${preview})` } : undefined}
            />

            <label className="upload-button">
              이미지 선택
              <input type="file" accept="image/*" onChange={handleAvatarPick} />
            </label>
            {avatarError && <p className="field-error">{avatarError}</p>}

            <div className="avatar-modal-actions">
              <button type="button" onClick={() => setModalOpen(false)}>
                취소
              </button>
              <button
                type="button"
                className="primary"
                onClick={handleSave}
                disabled={!pickedFile || avatarSaving}
              >
                {avatarSaving ? '저장 중...' : '저장'}
              </button>
            </div>
          </div>
        </div>
      )}

      {nameModalOpen && (
        <div className="avatar-modal-backdrop" onClick={() => setNameModalOpen(false)}>
          <div className="avatar-modal" onClick={(e) => e.stopPropagation()}>
            <h3 className="avatar-modal-title">이름 변경</h3>

            <div className="name-modal-fields">
              <label className="name-field">
                <span>이름</span>
                <input
                  type="text"
                  value={nameDraft}
                  onChange={(e) => setNameDraft(e.target.value)}
                  maxLength={10}
                />
              </label>
            </div>
            {nameError && <p className="field-error">{nameError}</p>}

            <div className="avatar-modal-actions">
              <button type="button" onClick={() => setNameModalOpen(false)}>
                취소
              </button>
              <button
                type="button"
                className="primary"
                onClick={handleNameSave}
                disabled={!nameDraft.trim() || nameSaving}
              >
                {nameSaving ? '저장 중...' : '저장'}
              </button>
            </div>
          </div>
        </div>
      )}

      {birthModalOpen && (
        <div className="avatar-modal-backdrop" onClick={() => setBirthModalOpen(false)}>
          <div className="avatar-modal" onClick={(e) => e.stopPropagation()}>
            <h3 className="avatar-modal-title">생년월일 변경</h3>

            <div className="name-modal-fields">
              <label className="name-field">
                <span>연</span>
                <input
                  type="text"
                  inputMode="numeric"
                  className="birth-input"
                  value={birthDraft.year}
                  onChange={(e) => setBirthDraft({ ...birthDraft, year: e.target.value })}
                />
              </label>
              <label className="name-field">
                <span>월</span>
                <input
                  type="text"
                  inputMode="numeric"
                  className="birth-input"
                  value={birthDraft.month}
                  onChange={(e) => setBirthDraft({ ...birthDraft, month: e.target.value })}
                />
              </label>
              <label className="name-field">
                <span>일</span>
                <input
                  type="text"
                  inputMode="numeric"
                  className="birth-input"
                  value={birthDraft.day}
                  onChange={(e) => setBirthDraft({ ...birthDraft, day: e.target.value })}
                />
              </label>

              <button
                type="button"
                className="birth-calendar-button"
                onClick={openCalendarPicker}
                aria-label="달력에서 날짜 선택"
              >
                <CalendarIcon />
              </button>
              <input
                type="date"
                ref={birthDateInputRef}
                className="birth-calendar-input"
                min="1900-01-01"
                max={new Date().toISOString().slice(0, 10)}
                value={birthDraftIso}
                onChange={handleCalendarPick}
                tabIndex={-1}
                aria-hidden="true"
              />
            </div>
            {birthError && <p className="field-error">{birthError}</p>}

            <div className="avatar-modal-actions">
              <button type="button" onClick={() => setBirthModalOpen(false)}>
                취소
              </button>
              <button
                type="button"
                className="primary"
                onClick={handleBirthSave}
                disabled={
                  !birthDraft.year.trim() ||
                  !birthDraft.month.trim() ||
                  !birthDraft.day.trim() ||
                  birthSaving
                }
              >
                {birthSaving ? '저장 중...' : '저장'}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  )
}

const iconProps = {
  width: 54,
  height: 54,
  viewBox: '0 0 48 48',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 2.2,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
  className: 'mypage-icon',
  'aria-hidden': true,
}

function CareerIcon() {
  return (
    <svg {...iconProps}>
      <rect x="6" y="16" width="36" height="24" rx="4" />
      <path d="M17 16v-4a3 3 0 0 1 3-3h8a3 3 0 0 1 3 3v4" />
      <path d="M6 25h36" />
      <path d="M20 25v4h8v-4" />
    </svg>
  )
}

function CameraIcon() {
  return (
    <svg {...iconProps}>
      <path d="M4 16a3 3 0 0 1 3-3h5l3-4h12l3 4h5a3 3 0 0 1 3 3v17a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V16Z" />
      <circle cx="21" cy="25" r="8" />
      <circle cx="37" cy="18" r="1.6" />
    </svg>
  )
}

function IdCardIcon() {
  return (
    <svg {...iconProps}>
      <rect x="5" y="9" width="38" height="30" rx="4" />
      <circle cx="17" cy="20" r="4.5" />
      <path d="M10 32c1.6-3.3 4-5 7-5s5.4 1.7 7 5M29 18h9M29 24h9M29 30h6" />
    </svg>
  )
}

function MailIcon() {
  return (
    <svg {...iconProps}>
      <rect x="4" y="11" width="40" height="26" rx="4" />
      <path d="m5 14 17.4 13a3 3 0 0 0 3.2 0L43 14" />
    </svg>
  )
}

function CakeIcon() {
  return (
    <svg {...iconProps}>
      <path d="M8 26a4 4 0 0 1 4-4h24a4 4 0 0 1 4 4v12H8V26Z" />
      <path d="M4 38h40M14 22v-5M24 22v-5M34 22v-5" />
      <path d="M14 12c0-1.5 1-2.5 1-4 0 1.5 1 2.5 1 4M23 12c0-1.5 1-2.5 1-4 0 1.5 1 2.5 1 4M33 12c0-1.5 1-2.5 1-4 0 1.5 1 2.5 1 4" />
      <path d="M8 31c3 0 3 2.5 6 2.5S17 31 20 31s3 2.5 6 2.5S29 31 32 31s3 2.5 6 2.5" />
    </svg>
  )
}

function LockIcon() {
  return (
    <svg {...iconProps}>
      <rect x="7" y="20" width="34" height="21" rx="4" />
      <path d="M15 20v-5a9 9 0 0 1 18 0v5" />
      <path d="m17 30.5.001.001M24 30.5l.001.001M31 30.5l.001.001" strokeWidth="4" />
    </svg>
  )
}
