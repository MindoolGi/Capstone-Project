import { Fragment, useState } from 'react'
import './Resume.css'

const PERSONAL_FIELDS = [
  { label: '이름' },
  { label: '생년월일', type: 'date' },
  { label: '연락처' },
  { label: '주소' },
]

const SECTIONS = [
  { key: 'personal', ko: '기본정보', en: 'Personal Information', simple: true, fixed: true, ph: ['', '내용'] },
  { key: 'education', ko: '학력사항', en: 'Education', ph: ['기간', '학교 / 전공'] },
  { key: 'license', ko: '자격증', en: 'License', ph: ['취득일', '자격증명'] },
  { key: 'career', ko: '경력사항', en: 'Career', ph: ['기간', '회사 / 직무'] },
  { key: 'project', ko: '프로젝트', en: 'Project', ph: ['기간', '프로젝트명'] },
  { key: 'skills', ko: '보유 기술', en: 'Skills Possessed', simple: true, ph: ['기술', '수준 / 설명'] },
]

const EMPTY_ENTRY = { period: '', periodSub: '', title: '', note: '' }

const INITIAL_RESUME = {
  ...Object.fromEntries(SECTIONS.map((section) => [section.key, []])),
  personal: PERSONAL_FIELDS.map((field) => ({
    ...EMPTY_ENTRY,
    period: field.label,
    type: field.type ?? 'text',
  })),
}

export default function Resume({ onUpload, onBack }) {
  const [resume, setResume] = useState(INITIAL_RESUME)
  const [draft, setDraft] = useState(null)

  const editing = draft !== null
  const data = draft ?? resume

  const handleSave = () => {
    // TODO: 이력서 저장 API 연동
    setResume(draft)
    setDraft(null)
  }

  const addEntry = (key) =>
    setDraft((prev) => ({ ...prev, [key]: [...prev[key], EMPTY_ENTRY] }))

  const removeEntry = (key, index) =>
    setDraft((prev) => ({ ...prev, [key]: prev[key].filter((_, i) => i !== index) }))

  const updateEntry = (key, index, field, value) =>
    setDraft((prev) => ({
      ...prev,
      [key]: prev[key].map((entry, i) => (i === index ? { ...entry, [field]: value } : entry)),
    }))

  return (
    <div className="resume">
      <div className="resume-head">
        <ResumeIcon />
        <h3 className="resume-head-title">이력서 수정 및 제출</h3>
        <label className="upload-button">
          UPLOAD FILE (PDF ONLY)
          <input type="file" accept="application/pdf" onChange={onUpload} />
        </label>
        {editing ? (
          <>
            <button type="button" className="resume-button" onClick={() => setDraft(null)}>
              취소
            </button>
            <button type="button" className="resume-button primary" onClick={handleSave}>
              저장
            </button>
          </>
        ) : (
          <>
            <button type="button" className="resume-button" onClick={onBack}>
              뒤로
            </button>
            <button type="button" className="resume-button" onClick={() => setDraft(resume)}>
              편집
            </button>
          </>
        )}
      </div>

      {SECTIONS.map((section) => (
        <div className="resume-section" key={section.key}>
          <div
            className="resume-cell resume-label-cell"
            style={{ gridRow: `span ${Math.max(data[section.key].length, 1)}` }}
          >
            <span>{section.ko}</span>
            <span className="resume-section-en">{section.en}</span>
          </div>

          {data[section.key].map((entry, i) => (
            <Fragment key={i}>
              <div className="resume-cell">
                {section.fixed ? (
                  entry.period
                ) : editing ? (
                  <>
                    <input
                      type="text"
                      className="resume-input"
                      placeholder={section.ph[0]}
                      value={entry.period}
                      onChange={(e) => updateEntry(section.key, i, 'period', e.target.value)}
                    />
                    {!section.simple && (
                      <input
                        type="text"
                        className="resume-input"
                        placeholder="기간 상세"
                        value={entry.periodSub}
                        onChange={(e) => updateEntry(section.key, i, 'periodSub', e.target.value)}
                      />
                    )}
                  </>
                ) : (
                  <>
                    {entry.period}
                    {entry.periodSub && <span className="resume-period-sub">{entry.periodSub}</span>}
                  </>
                )}
              </div>

              <div className="resume-cell">
                {editing ? (
                  <>
                    <input
                      type={entry.type ?? 'text'}
                      className="resume-input"
                      placeholder={section.ph[1]}
                      value={entry.title}
                      onChange={(e) => updateEntry(section.key, i, 'title', e.target.value)}
                    />
                    {!section.simple && (
                      <input
                        type="text"
                        className="resume-input"
                        placeholder="상세 설명"
                        value={entry.note}
                        onChange={(e) => updateEntry(section.key, i, 'note', e.target.value)}
                      />
                    )}
                  </>
                ) : (
                  <>
                    {entry.title}
                    {entry.note && <span className="resume-note">{entry.note}</span>}
                  </>
                )}
              </div>

              <div className="resume-cell resume-action-cell">
                {editing && !section.fixed && (
                  <button
                    type="button"
                    className="resume-remove-button"
                    onClick={() => removeEntry(section.key, i)}
                    aria-label="이 항목 삭제"
                  >
                    ×
                  </button>
                )}
              </div>
            </Fragment>
          ))}

          {!editing && data[section.key].length === 0 && (
            <div className="resume-cell resume-add-cell resume-empty-cell" />
          )}

          {editing && !section.fixed && (
            <div
              className={
                data[section.key].length === 0
                  ? 'resume-cell resume-add-cell resume-empty-cell'
                  : 'resume-cell resume-add-cell'
              }
            >
              <button
                type="button"
                className="resume-add-button"
                onClick={() => addEntry(section.key)}
              >
                + 추가
              </button>
            </div>
          )}
        </div>
      ))}
    </div>
  )
}

function ResumeIcon() {
  return (
    <svg
      width="54"
      height="54"
      viewBox="0 0 48 48"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="resume-head-icon"
      aria-hidden="true"
    >
      <path d="M9 6h20l10 10v18" />
      <path d="M39 40v2H9V6" />
      <path d="M28 6v11h11" />
      <circle cx="19" cy="21" r="4" />
      <path d="M13 31c1.4-2.8 3.5-4.2 6-4.2s4.6 1.4 6 4.2" />
      <path d="m32 28 8 8-2.5 6-6-2.5-8-8" />
    </svg>
  )
}
