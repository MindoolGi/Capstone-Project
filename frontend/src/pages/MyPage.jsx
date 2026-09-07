import { useState } from 'react'
import Resume from './Resume.jsx'
import './MyPage.css'

export default function MyPage() {
  const [resumeOpen, setResumeOpen] = useState(false)
  const [avatar, setAvatar] = useState(null)
  const [modalOpen, setModalOpen] = useState(false)
  const [preview, setPreview] = useState(null)
  const [name, setName] = useState({ first: 'MINSOO', last: 'JUNG' })
  const [nameModalOpen, setNameModalOpen] = useState(false)
  const [nameDraft, setNameDraft] = useState({ first: '', last: '' })
  const [email, setEmail] = useState('minverlasting@gmail.com')
  const [emailModalOpen, setEmailModalOpen] = useState(false)
  const [emailDraft, setEmailDraft] = useState('')
  const [birth, setBirth] = useState({ year: '2000', month: '11', day: '17' })
  const [birthModalOpen, setBirthModalOpen] = useState(false)
  const [birthDraft, setBirthDraft] = useState({ year: '', month: '', day: '' })

  const handleUpload = (e) => {
    // TODO: 이력서 업로드 API 연동
    console.log(e.target.files[0])
  }

  const openModal = () => {
    setPreview(avatar)
    setModalOpen(true)
  }

  const handleAvatarPick = (e) => {
    const file = e.target.files[0]
    if (!file) return
    setPreview(URL.createObjectURL(file))
  }

  const handleSave = () => {
    // TODO: 프로필 사진 업로드 API 연동
    setAvatar(preview)
    setModalOpen(false)
  }

  const openNameModal = () => {
    setNameDraft(name)
    setNameModalOpen(true)
  }

  const handleNameSave = () => {
    // TODO: 이름 변경 API 연동
    setName({ first: nameDraft.first.trim(), last: nameDraft.last.trim() })
    setNameModalOpen(false)
  }

  const openEmailModal = () => {
    setEmailDraft(email)
    setEmailModalOpen(true)
  }

  const handleEmailSave = () => {
    // TODO: 이메일 변경 API 연동
    setEmail(emailDraft.trim())
    setEmailModalOpen(false)
  }

  const openBirthModal = () => {
    setBirthDraft(birth)
    setBirthModalOpen(true)
  }

  const handleBirthSave = () => {
    // TODO: 생년월일 변경 API 연동
    setBirth(birthDraft)
    setBirthModalOpen(false)
  }

  return (
    <section className="panel cream mypage">
      <h2 className="mypage-title">MYPAGE</h2>

      {resumeOpen ? (
        <Resume onUpload={handleUpload} onBack={() => setResumeOpen(false)} />
      ) : (
        <>
          <div className="mypage-row">
            <CameraIcon />
            <div className="mypage-body">
              <span className="mypage-label">프로필 사진</span>
            </div>
            <button
              type="button"
              className="mypage-avatar"
              style={avatar ? { backgroundImage: `url(${avatar})` } : undefined}
              onClick={openModal}
              aria-label="프로필 사진 변경"
            />
          </div>

          <button type="button" className="mypage-row mypage-row-button" onClick={openNameModal}>
            <IdCardIcon />
            <div className="mypage-body">
              <span className="mypage-label">이름</span>
              <span className="mypage-value">
                {name.first} {name.last}
              </span>
            </div>
          </button>

          <button type="button" className="mypage-row mypage-row-button" onClick={openEmailModal}>
            <MailIcon />
            <div className="mypage-body">
              <span className="mypage-label">이메일</span>
              <span className="mypage-value">{email}</span>
            </div>
          </button>

          <button type="button" className="mypage-row mypage-row-button" onClick={openBirthModal}>
            <CakeIcon />
            <div className="mypage-body">
              <span className="mypage-label">생년월일</span>
              <span className="mypage-value">
                {birth.year}년 {birth.month}월 {birth.day}일
              </span>
            </div>
          </button>

          <div className="mypage-row">
            <LockIcon />
            <div className="mypage-body">
              <span className="mypage-label">Future Drive 비밀번호</span>
            </div>
          </div>

          <div className="mypage-row">
            <ResumeIcon />
            <button
              type="button"
              className="mypage-body mypage-body-button"
              onClick={() => setResumeOpen(true)}
            >
              <span className="mypage-label">이력서 수정 및 제출</span>
            </button>
            <label className="upload-button">
              UPLOAD FILE (PDF ONLY)
              <input type="file" accept="application/pdf" onChange={handleUpload} />
            </label>
          </div>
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

            <div className="avatar-modal-actions">
              <button type="button" onClick={() => setModalOpen(false)}>
                취소
              </button>
              <button type="button" className="primary" onClick={handleSave} disabled={!preview}>
                저장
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
                <span>성</span>
                <input
                  type="text"
                  value={nameDraft.last}
                  onChange={(e) => setNameDraft({ ...nameDraft, last: e.target.value })}
                />
              </label>
              <label className="name-field">
                <span>이름</span>
                <input
                  type="text"
                  value={nameDraft.first}
                  onChange={(e) => setNameDraft({ ...nameDraft, first: e.target.value })}
                />
              </label>
            </div>

            <div className="avatar-modal-actions">
              <button type="button" onClick={() => setNameModalOpen(false)}>
                취소
              </button>
              <button
                type="button"
                className="primary"
                onClick={handleNameSave}
                disabled={!nameDraft.first.trim() || !nameDraft.last.trim()}
              >
                저장
              </button>
            </div>
          </div>
        </div>
      )}

      {emailModalOpen && (
        <div className="avatar-modal-backdrop" onClick={() => setEmailModalOpen(false)}>
          <div className="avatar-modal" onClick={(e) => e.stopPropagation()}>
            <h3 className="avatar-modal-title">이메일 변경</h3>

            <div className="name-modal-fields">
              <label className="name-field">
                <span>이메일</span>
                <input
                  type="email"
                  className="email-input"
                  value={emailDraft}
                  onChange={(e) => setEmailDraft(e.target.value)}
                />
              </label>
            </div>

            <div className="avatar-modal-actions">
              <button type="button" onClick={() => setEmailModalOpen(false)}>
                취소
              </button>
              <button
                type="button"
                className="primary"
                onClick={handleEmailSave}
                disabled={!emailDraft.trim()}
              >
                저장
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
            </div>

            <div className="avatar-modal-actions">
              <button type="button" onClick={() => setBirthModalOpen(false)}>
                취소
              </button>
              <button
                type="button"
                className="primary"
                onClick={handleBirthSave}
                disabled={!birthDraft.year.trim() || !birthDraft.month.trim() || !birthDraft.day.trim()}
              >
                저장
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

function ResumeIcon() {
  return (
    <svg {...iconProps}>
      <path d="M9 6h20l10 10v18" />
      <path d="M39 40v2H9V6" />
      <path d="M28 6v11h11" />
      <circle cx="19" cy="21" r="4" />
      <path d="M13 31c1.4-2.8 3.5-4.2 6-4.2s4.6 1.4 6 4.2" />
      <path d="m32 28 8 8-2.5 6-6-2.5-8-8" />
    </svg>
  )
}
