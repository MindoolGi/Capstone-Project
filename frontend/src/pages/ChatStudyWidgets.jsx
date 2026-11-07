import { useState } from 'react'
import DepthPicker, { DEFAULT_DEPTH } from './DepthPicker.jsx'
import { toDateKey } from '../learningSchedule.js'
import { EMPTY_EXAM, WEEKDAY_LABELS, countStudyDays, examDateProblem, examDeadline, shortDate } from '../studySchedule.js'
import './ChatStudyWidgets.css'

// 챗봇 답변 아래에 붙는 "직무 준비 → 공부 계획" 입력 칸들(2026-11-04). 데이터는 chat_message.widget에 저장돼서 채팅 기록을
// 다시 열어도 보이고, 한 번 제출한 칸은 submitted가 채워져 읽기 전용이 된다(같은 계획이 두 번 만들어지지 않게).
//   role_options — 그 직무 공고들이 공통으로 요구하는 기술·자격증(이미 가진 건 뺌)을 골라 제출
//   study_setup  — 공부할 요일·시간·시작일, 자격증마다 사용자가 직접 입력하는 원서접수·시험·합격 발표일(전부 선택)
//   study_done   — 만든 계획 요약 + 캘린더/오늘 할 학습 바로가기, 계획 삭제

export default function ChatStudyWidget({ widget, disabled, onRoleSubmit, onSetupSubmit, onGoCalendar, onGoChecklist, onDeletePlan }) {
  if (widget?.type === 'role_options') return <RoleOptions widget={widget} disabled={disabled} onSubmit={onRoleSubmit} />
  if (widget?.type === 'study_setup') return <StudySetup widget={widget} disabled={disabled} onSubmit={onSetupSubmit} />
  if (widget?.type === 'study_done')
    return (
      <StudyDone widget={widget} disabled={disabled} onGoCalendar={onGoCalendar} onGoChecklist={onGoChecklist} onDelete={onDeletePlan} />
    )
  return null
}

const itemKey = (item) => `${item.kind}:${item.name}`

function RoleOptions({ widget, disabled, onSubmit }) {
  const submitted = widget.submitted ?? null
  const [selected, setSelected] = useState(() => new Set(submitted ?? []))
  const locked = Boolean(submitted) || disabled
  const groups = [
    { kind: 'tech', label: '🛠️ 기술', items: widget.items.filter((i) => i.kind === 'tech') },
    { kind: 'cert', label: '🏅 자격증·어학', items: widget.items.filter((i) => i.kind === 'cert') },
  ].filter((g) => g.items.length > 0)

  const toggle = (item) =>
    setSelected((prev) => {
      const next = new Set(prev)
      const key = itemKey(item)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })

  return (
    <div className="study-widget">
      <p className="study-widget-title">
        {widget.goal} 공고 {widget.sampleSize}건에 많이 적힌 항목
      </p>
      <p className="study-widget-hint">숫자는 그 항목이 적힌 공고 수예요. 준비하고 싶은 걸 골라주세요(여러 개 가능).</p>
      {groups.map((group) => (
        <div key={group.kind} className="study-option-group">
          <span className="study-option-label">{group.label}</span>
          <div className="study-chips">
            {group.items.map((item) => {
              const on = selected.has(itemKey(item))
              return (
                <button
                  key={itemKey(item)}
                  type="button"
                  className={on ? 'study-chip on' : 'study-chip'}
                  aria-pressed={on}
                  disabled={locked}
                  onClick={() => toggle(item)}
                >
                  {item.name}
                  <span className="study-chip-count">{item.count}건</span>
                </button>
              )
            })}
          </div>
        </div>
      ))}
      {widget.owned?.length > 0 && <p className="study-widget-note">이미 갖춰서 뺀 항목: {widget.owned.join(', ')}</p>}
      <button
        type="button"
        className="study-widget-submit"
        disabled={locked || selected.size === 0}
        onClick={() => onSubmit(widget.items.filter((i) => selected.has(itemKey(i))), [...selected])}
      >
        {submitted ? '선택 완료됨' : `선택 완료${selected.size > 0 ? ` (${selected.size}개)` : ''}`}
      </button>
    </div>
  )
}

function tomorrowKey() {
  const d = new Date()
  d.setDate(d.getDate() + 1)
  return toDateKey(d)
}

const EXAM_FIELDS = [
  ['regStart', '원서접수 시작'],
  ['regEnd', '원서접수 마감'],
  ['examDate', '시험일'],
  ['resultDate', '합격 발표'],
]

// 비교분석의 "공부 계획 세우기" 창(CompareStudyPlans.jsx)도 이 입력 칸을 그대로 쓴다
export function StudySetup({ widget, disabled, onSubmit }) {
  const certs = widget.items.filter((i) => i.kind === 'cert')
  const [startDate, setStartDate] = useState(tomorrowKey)
  const [weekdays, setWeekdays] = useState([1, 2, 3, 4, 5])
  const [startTime, setStartTime] = useState('20:00')
  const [endTime, setEndTime] = useState('22:00')
  const [skipHolidays, setSkipHolidays] = useState(true)
  const [depth, setDepth] = useState(DEFAULT_DEPTH)
  const [exams, setExams] = useState(() => Object.fromEntries(certs.map((c) => [c.name, { ...EMPTY_EXAM }])))
  const [error, setError] = useState('')
  const today = toDateKey(new Date())

  // 자격증마다 "시험 전까지 공부할 수 있는 날" 미리보기(요일·시작일을 바꾸면 바로 다시 셈)
  const deadlines = certs.map((c) => {
    const deadline = examDeadline(exams[c.name])
    return { name: c.name, deadline, days: deadline ? countStudyDays(startDate, deadline, { weekdays, skipHolidays }) : null }
  })

  if (widget.submitted) {
    return (
      <div className="study-widget">
        <p className="study-widget-title">공부 시간</p>
        <p className="study-widget-hint">{widget.submitted}</p>
      </div>
    )
  }

  const toggleDay = (d) => setWeekdays((prev) => (prev.includes(d) ? prev.filter((x) => x !== d) : [...prev, d].sort()))
  const setExamField = (name, field, value) => setExams((prev) => ({ ...prev, [name]: { ...prev[name], [field]: value } }))

  const submit = () => {
    if (weekdays.length === 0) return setError('공부할 요일을 하나 이상 골라주세요.')
    if (!startDate || startDate < today) return setError('시작일은 오늘 이후로 정해주세요.')
    if (!startTime) return setError('공부 시작 시간을 정해주세요.')
    if (endTime && endTime <= startTime) return setError('끝나는 시간은 시작 시간보다 뒤여야 해요.')
    const problem = certs.map((c) => examDateProblem(c.name, exams[c.name], startDate)).find(Boolean)
    if (problem) return setError(problem)
    setError('')
    onSubmit({ startDate, weekdays, skipHolidays, startTime, endTime, exams, depth })
  }

  return (
    <div className="study-widget">
      <DepthPicker value={depth} onChange={setDepth} disabled={disabled} label="어디까지 공부할까요?" />
      <p className="study-widget-title">언제 공부할 수 있나요?</p>
      <div className="study-field">
        <span className="study-option-label">요일</span>
        <div className="study-chips">
          {[1, 2, 3, 4, 5, 6, 0].map((d) => (
            <button
              key={d}
              type="button"
              className={weekdays.includes(d) ? 'study-chip day on' : 'study-chip day'}
              aria-pressed={weekdays.includes(d)}
              disabled={disabled}
              onClick={() => toggleDay(d)}
            >
              {WEEKDAY_LABELS[d]}
            </button>
          ))}
        </div>
      </div>
      <div className="study-field-row">
        <label className="study-field">
          <span className="study-option-label">시간</span>
          <span className="study-times">
            <input type="time" value={startTime} disabled={disabled} onChange={(e) => setStartTime(e.target.value)} />~
            <input type="time" value={endTime} disabled={disabled} onChange={(e) => setEndTime(e.target.value)} />
          </span>
        </label>
        <label className="study-field">
          <span className="study-option-label">시작일</span>
          <input type="date" value={startDate} min={today} disabled={disabled} onChange={(e) => setStartDate(e.target.value)} />
        </label>
      </div>
      <label className="study-check">
        <input type="checkbox" checked={skipHolidays} disabled={disabled} onChange={(e) => setSkipHolidays(e.target.checked)} />
        공휴일은 쉬기
      </label>

      {certs.map((cert) => {
        const exam = exams[cert.name] ?? EMPTY_EXAM
        const info = deadlines.find((d) => d.name === cert.name)
        return (
          <fieldset key={cert.name} className="study-exam">
            <legend>{cert.name} 시험 일정</legend>
            <p className="study-widget-note">시행 기관 공지에서 확인한 날짜를 넣어 주세요. 모르는 칸은 비워 둬도 돼요.</p>
            <div className="study-exam-dates">
              {EXAM_FIELDS.map(([field, label]) => (
                <label key={field} className="study-field">
                  <span className="study-option-label">{label}</span>
                  <input
                    type="date"
                    value={exam[field]}
                    disabled={disabled}
                    onChange={(e) => setExamField(cert.name, field, e.target.value)}
                  />
                </label>
              ))}
            </div>
            <p className="study-widget-note">
              {info?.deadline ? (
                <>
                  시험 {shortDate(info.deadline)} 전까지 공부할 수 있는 날 <b>{info.days}일</b> — 그 안에 끝나게 맞출게요.
                </>
              ) : (
                '시험일을 비우면 기한 없이 공부 일정만 만들어요.'
              )}
            </p>
          </fieldset>
        )
      })}

      {error && <p className="study-widget-error">{error}</p>}
      <button type="button" className="study-widget-submit" disabled={disabled} onClick={submit}>
        {disabled ? '만드는 중...' : '공부 계획 만들기'}
      </button>
    </div>
  )
}

function StudyDone({ widget, disabled, onGoCalendar, onGoChecklist, onDelete }) {
  if (widget.deleted) {
    return (
      <div className="study-widget">
        <p className="study-widget-hint">삭제한 공부 계획이에요.</p>
      </div>
    )
  }
  return (
    <div className="study-widget">
      <p className="study-widget-title">🗓️ {widget.goal} 공부 계획</p>
      <p className="study-widget-hint">
        {widget.firstDate
          ? `공부 ${widget.studyDays}일 · ${shortDate(widget.firstDate)}~${shortDate(widget.lastDate)} · 할 일 ${widget.todoCount}개`
          : `할 일 ${widget.todoCount}개`}
        {widget.examCount > 0 && ` · 시험 일정 ${widget.examCount}개`}
      </p>
      <div className="study-widget-actions">
        <button type="button" onClick={onGoCalendar}>
          📅 캘린더 보기
        </button>
        <button type="button" onClick={onGoChecklist}>
          📋 오늘 할 학습
        </button>
        <button type="button" className="study-widget-danger" disabled={disabled} onClick={onDelete}>
          계획 삭제
        </button>
      </div>
    </div>
  )
}
