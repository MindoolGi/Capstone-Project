import { useEffect, useMemo, useState } from 'react'
import { fromDateKey, toDateKey } from '../learningSchedule.js'
import { runLearningCatchUp } from '../learningCatchUp.js'
import { CALENDAR_CHANGED, buildAgenda, loadLearningAgenda, setLearningTodoDone } from '../learningAgenda.js'
import './Roadmap.css'
import './TodayChecklist.css'

// "TO-DO LIST → 체크리스트" 화면(2026-10-24). 원래 메뉴에만 있고 화면이 없던 자리를 "오늘 할 학습"으로 채웠다.
// 추천학습에서 캘린더에 넣은 학습 일정 중 오늘 것을 목표기업별 체크리스트로, 내일부터 일주일은 미리보기로 보여준다.
// 체크하면 learning_todo 완료가 바뀌어서 캘린더·추천학습과 같은 상태가 된다(learningAgenda.js).
// 공고마다 학습 일정이 따로라, 사이드바에서 고른 현재 목표기업(jobId, user.active_job_id) 것만 보여준다(2026-10-24).
// 불러온 행(rows)은 그대로 두고 목표기업을 바꾸면 화면에서만 다시 거른다 — 다시 조회하지 않음.

// 체크 즉시 화면 반영 — 같은 할 일(todoId)의 행을 전부 바꾼다
const flipRows = (todoId, done) => (rows) =>
  rows.map((r) =>
    r.learning_todo_id === todoId ? { ...r, learning_todo: { ...r.learning_todo, is_completed: done } } : r
  )

const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토']
const UPCOMING_DAYS = 7

function dayLabel(key) {
  const d = fromDateKey(key)
  return `${d.getMonth() + 1}월 ${d.getDate()}일 (${WEEKDAYS[d.getDay()]})`
}

export default function TodayChecklist({ profile, jobId = null, targetLabel = '', onBack, onGoLearning, onGoCalendar }) {
  const [rows, setRows] = useState(null) // null = 불러오는 중
  const [error, setError] = useState('')
  const today = toDateKey(new Date())

  useEffect(() => {
    if (!profile?.id) return
    let cancelled = false
    const load = async () => {
      try {
        await runLearningCatchUp(profile.id) // 밀린 학습이 있으면 먼저 오늘로 당겨오고(하루 한 번)
        const end = new Date()
        end.setDate(end.getDate() + UPCOMING_DAYS)
        const data = await loadLearningAgenda(profile.id, today, toDateKey(end))
        if (!cancelled) {
          setRows(data)
          setError('')
        }
      } catch (e) {
        if (!cancelled) setError(`학습 일정을 불러오지 못했어요: ${e.message}`)
      }
    }
    load()
    window.addEventListener(CALENDAR_CHANGED, load)
    return () => {
      cancelled = true
      window.removeEventListener(CALENDAR_CHANGED, load)
    }
  }, [profile?.id, today])

  const agenda = useMemo(() => (rows ? buildAgenda(rows, today, jobId) : null), [rows, today, jobId])

  const toggle = async (item) => {
    const next = !item.done
    setRows(flipRows(item.todoId, next))
    try {
      await setLearningTodoDone(item.todoId, next)
    } catch (e) {
      setRows(flipRows(item.todoId, !next))
      setError(`완료 표시를 저장하지 못했어요: ${e.message}`)
    }
  }

  const pct = agenda?.todayTotal ? Math.round((agenda.todayDone / agenda.todayTotal) * 100) : 0

  return (
    <section className="panel cream roadmap">
      <div className="roadmap-topbar">
        <h2 className="roadmap-title">오늘 할 학습</h2>
        <div className="roadmap-topbar-controls">
          <button type="button" className="roadmap-back" onClick={onGoCalendar}>
            캘린더
          </button>
          <button type="button" className="roadmap-back" onClick={onBack}>
            뒤로
          </button>
        </div>
      </div>

      {error && <p className="roadmap-error">{error}</p>}

      <div className="roadmap-banner">
        {dayLabel(today)}
        {jobId != null && targetLabel && ` · 🎯 ${targetLabel}`}
      </div>

      {agenda === null ? (
        <p className="roadmap-empty">불러오는 중...</p>
      ) : agenda.todayTotal === 0 && agenda.upcoming.length === 0 ? (
        <div className="checklist-empty">
          <p className="roadmap-empty">
            {jobId != null
              ? '현재 목표기업의 학습 일정이 없어요. 추천학습에서 이 목표기업을 열고 "캘린더에 학습 일정 넣기"를 눌러보세요. (다른 목표기업 일정은 메인 사이드바에서 목표기업을 바꾸면 보여요)'
              : '캘린더에 넣은 학습 일정이 없어요. 추천학습에서 목표기업을 고르고 "캘린더에 학습 일정 넣기"를 눌러보세요.'}
          </p>
          <button type="button" onClick={onGoLearning}>
            추천학습으로 가기
          </button>
        </div>
      ) : (
        <>
          {agenda.todayTotal > 0 ? (
            <div className="roadmap-progress">
              <div className="roadmap-progress-track">
                <div className="roadmap-progress-fill" style={{ width: `${pct}%` }} />
              </div>
              <span className="roadmap-progress-label">
                오늘 {agenda.todayTotal}개 중 <b>{agenda.todayDone}개</b> 완료
              </span>
            </div>
          ) : (
            <p className="roadmap-empty">오늘은 학습 일정이 없어요. 아래 다가오는 일정을 확인해보세요.</p>
          )}

          {agenda.today.map((group) => (
            <div className="checklist-group" key={group.jobId ?? 'none'}>
              <h3 className="roadmap-section-title">{group.label || '학습'}</h3>
              <ul className="roadmap-steps">
                {group.items.map((item) => (
                  <li key={item.eventId} className={item.done ? 'roadmap-step done' : 'roadmap-step'}>
                    <label>
                      <input type="checkbox" checked={item.done} onChange={() => toggle(item)} />
                      <span>{item.title}</span>
                      {item.time && <span className="checklist-time">{item.time}</span>}
                    </label>
                  </li>
                ))}
              </ul>
            </div>
          ))}

          {agenda.upcoming.length > 0 && (
            <div className="checklist-upcoming">
              <h3 className="roadmap-section-title">다가오는 일정 (일주일)</h3>
              {agenda.upcoming.map((day) => (
                <div key={day.date} className="checklist-upcoming-day">
                  <p className="checklist-upcoming-date">{dayLabel(day.date)}</p>
                  <ul>
                    {day.items.map((item) => (
                      <li key={item.eventId} className={item.done ? 'done' : undefined}>
                        {item.title}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </section>
  )
}

// 메인 화면 오른쪽 사이드바의 "📋 오늘 할 학습" 요약 — 오늘 할 일 진행률 + 최대 3개를 바로 체크할 수 있게 보여주고,
// 나머지는 체크리스트 화면으로. 재방문했을 때 오늘 뭘 해야 하는지 바로 보이게(핵심 가치: To-Do로 재방문 유도).
const SUMMARY_LIMIT = 3

export function TodayLearningSummary({ profile, jobId = null, onOpenChecklist, onGoLearning }) {
  const [rows, setRows] = useState(null)
  const today = toDateKey(new Date())

  useEffect(() => {
    if (!profile?.id) return
    let cancelled = false
    const load = async () => {
      try {
        const data = await loadLearningAgenda(profile.id, today, today)
        if (!cancelled) setRows(data)
      } catch {
        if (!cancelled) setRows([])
      }
    }
    load()
    window.addEventListener(CALENDAR_CHANGED, load)
    return () => {
      cancelled = true
      window.removeEventListener(CALENDAR_CHANGED, load)
    }
  }, [profile?.id, today])

  const agenda = useMemo(() => (rows ? buildAgenda(rows, today, jobId) : null), [rows, today, jobId])
  const items = (agenda?.today ?? []).flatMap((g) => g.items)
  const seen = new Set()
  const unique = items.filter((i) => (seen.has(i.todoId) ? false : seen.add(i.todoId)))

  const toggle = async (item) => {
    setRows(flipRows(item.todoId, !item.done))
    try {
      await setLearningTodoDone(item.todoId, !item.done)
    } catch {
      window.dispatchEvent(new Event(CALENDAR_CHANGED)) // 실패하면 다시 읽어서 원래대로
    }
  }

  return (
    <div className="sidebar-block">
      <h3 className="section-label">📋 오늘 할 학습</h3>
      {agenda === null ? (
        <p className="sidebar-empty">불러오는 중...</p>
      ) : agenda.todayTotal === 0 ? (
        <button type="button" className="sidebar-empty sidebar-empty-button" onClick={onGoLearning}>
          {jobId != null
            ? '오늘은 이 목표기업의 학습 일정이 없어요. 추천학습에서 캘린더에 학습 일정을 넣어보세요 →'
            : '오늘은 학습 일정이 없어요. 추천학습에서 캘린더에 학습 일정을 넣어보세요 →'}
        </button>
      ) : (
        <div className="today-summary">
          <p className="today-summary-count">
            {agenda.todayTotal}개 중 <b>{agenda.todayDone}개</b> 완료
            {agenda.todayDone === agenda.todayTotal && ' 🎉'}
          </p>
          <ul className="today-summary-list">
            {unique.slice(0, SUMMARY_LIMIT).map((item) => (
              <li key={item.todoId} className={item.done ? 'done' : undefined}>
                <label>
                  <input type="checkbox" checked={item.done} onChange={() => toggle(item)} />
                  <span>{item.title}</span>
                </label>
              </li>
            ))}
          </ul>
          <button type="button" className="today-summary-more" onClick={onOpenChecklist}>
            {unique.length > SUMMARY_LIMIT ? `${unique.length - SUMMARY_LIMIT}개 더 보기 →` : '체크리스트 열기 →'}
          </button>
        </div>
      )}
    </div>
  )
}
