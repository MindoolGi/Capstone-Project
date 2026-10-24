import { useMemo, useState } from 'react'
import { supabase } from '../supabaseClient'
import { buildSchedule, fromDateKey, toDateKey } from '../learningSchedule.js'

// 추천학습 → 캘린더 연동(2026-10-24). 목표기업 하나의 학습 할 일을 기간("(2일)")만큼 캘린더에 매일 일정으로
// 넣는다. 넣을 기술·시작일·공부 시간·주말 포함 여부를 고르고, 미리보기(며칠, 언제까지)를 본 뒤 확정한다.
// 이 목표기업에서 예전에 넣은 일정은 지우고 새로 넣는다(calendar_event.learning_todo_id로 연결,
// docs/supabase_schema.sql 22번). 완료한 할 일은 넣지 않는다. 저장은 프론트가 본인 것만(RLS) 직접 한다.

const CALENDAR_CHANGED = 'calendar-events-changed' // Calendar.jsx와 같은 이벤트 — 열려 있는 캘린더를 새로고침

function tomorrowKey() {
  const d = new Date()
  d.setDate(d.getDate() + 1)
  return toDateKey(d)
}

function shortDate(key) {
  const d = fromDateKey(key)
  return `${d.getMonth() + 1}/${d.getDate()}`
}

export default function LearningScheduleModal({ profile, techBlocks, allTodoIds, label, onClose, onSaved }) {
  const [selected, setSelected] = useState(() => new Set(techBlocks.map((b) => b.label)))
  const [startDate, setStartDate] = useState(tomorrowKey)
  const [startTime, setStartTime] = useState('20:00')
  const [endTime, setEndTime] = useState('22:00')
  const [includeWeekends, setIncludeWeekends] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  // 고른 기술의 아직 안 끝낸 할 일만, 기술 블록 순서 → 블록 안 순서(학습 → 실습 → 미니 프로젝트)대로
  const todos = useMemo(
    () =>
      techBlocks
        .filter((b) => selected.has(b.label))
        .flatMap((b) =>
          b.items
            .filter((t) => !t.is_completed)
            .map((t) => ({ id: t.id, content: t.content, stage: t.stage, techName: b.label }))
        ),
    [techBlocks, selected]
  )
  const plan = useMemo(
    () => buildSchedule(todos, { startDate, startTime, endTime, includeWeekends, label }),
    [todos, startDate, startTime, endTime, includeWeekends, label]
  )

  const toggle = (name) =>
    setSelected((prev) => {
      const next = new Set(prev)
      if (next.has(name)) next.delete(name)
      else next.add(name)
      return next
    })

  const save = async () => {
    if (!startDate) return setError('시작일을 정해주세요.')
    if (!startTime) return setError('공부 시작 시간을 정해주세요.')
    if (endTime && endTime <= startTime) return setError('끝나는 시간은 시작 시간보다 뒤여야 해요.')
    if (plan.events.length === 0) return setError('넣을 할 일이 없어요. 기술을 하나 이상 골라주세요.')
    setSaving(true)
    setError('')
    // 이 목표기업에서 예전에 넣은 학습 일정은 지우고 새로 넣는다(다시 넣어도 겹치지 않게).
    const { error: deleteError } = allTodoIds.length
      ? await supabase.from('calendar_event').delete().eq('user_id', profile.id).in('learning_todo_id', allTodoIds)
      : { error: null }
    if (deleteError) {
      setSaving(false)
      return setError(`일정을 정리하지 못했어요: ${deleteError.message}`)
    }
    const rows = plan.events.map((e) => ({ ...e, user_id: profile.id }))
    for (let i = 0; i < rows.length; i += 200) {
      const { error: insertError } = await supabase.from('calendar_event').insert(rows.slice(i, i + 200))
      if (insertError) {
        setSaving(false)
        return setError(`일정을 넣지 못했어요: ${insertError.message}`)
      }
    }
    setSaving(false)
    window.dispatchEvent(new Event(CALENDAR_CHANGED))
    onSaved()
  }

  return (
    <div className="learning-schedule-backdrop" onClick={onClose}>
      <div
        className="learning-schedule-modal"
        role="dialog"
        aria-modal="true"
        aria-label="캘린더에 학습 일정 넣기"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="learning-schedule-head">
          <h3>📅 캘린더에 학습 일정 넣기</h3>
          <button type="button" className="learning-schedule-close" onClick={onClose} aria-label="닫기">
            ×
          </button>
        </div>

        <p className="learning-schedule-hint">
          할 일마다 적힌 기간만큼 공부하는 날마다 일정이 들어가요. 이미 완료한 할 일은 빼고, 이 목표기업에서 예전에
          넣은 학습 일정은 새 일정으로 바뀌어요.
        </p>

        <fieldset className="learning-schedule-techs">
          <legend>넣을 기술</legend>
          {techBlocks.map((b) => {
            const remaining = b.items.filter((t) => !t.is_completed).length
            return (
              <label key={b.label} className="learning-schedule-tech">
                <input type="checkbox" checked={selected.has(b.label)} onChange={() => toggle(b.label)} />
                <span>{b.label}</span>
                <span className="learning-schedule-tech-count">남은 할 일 {remaining}개</span>
              </label>
            )
          })}
        </fieldset>

        <div className="learning-schedule-fields">
          <label>
            시작일
            <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </label>
          <label>
            공부 시간
            <span className="learning-schedule-times">
              <input type="time" value={startTime} onChange={(e) => setStartTime(e.target.value)} />~
              <input type="time" value={endTime} onChange={(e) => setEndTime(e.target.value)} />
            </span>
          </label>
          <label className="learning-schedule-weekend">
            <input type="checkbox" checked={includeWeekends} onChange={(e) => setIncludeWeekends(e.target.checked)} />
            주말·공휴일에도 공부하기
          </label>
        </div>

        <p className="learning-schedule-preview">
          {plan.events.length === 0
            ? '넣을 할 일이 없어요.'
            : `할 일 ${todos.length}개 · 공부하는 날 ${plan.totalDays}일 · ${shortDate(plan.firstDate)} ~ ${shortDate(plan.lastDate)}`}
        </p>
        {error && <p className="roadmap-error">{error}</p>}

        <div className="learning-schedule-actions">
          <button type="button" onClick={onClose} disabled={saving}>
            취소
          </button>
          <button type="button" className="primary" onClick={save} disabled={saving || plan.events.length === 0}>
            {saving ? '넣는 중...' : '캘린더에 넣기'}
          </button>
        </div>
      </div>
    </div>
  )
}
