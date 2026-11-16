import { useEffect, useMemo, useRef, useState } from 'react'
import { supabase } from '../supabaseClient'
import { getHoliday } from '../data/koreanHolidays.js'
import { calendarChips } from '../learningSchedule.js'
import { LEARNING_CAUGHT_UP, lastCatchUpResult, runLearningCatchUp } from '../learningCatchUp.js'
import { addTask, deleteTask, isMissingTaskTable, loadTasks, setTaskDone, sortTasks } from '../calendarTasks.js'
import { TaskItem, TaskQuickAdd } from './CalendarTaskItem.jsx'
import { todoJobId } from '../learningAgenda.js'
import './Calendar.css'

// "TO-DO LIST → 캘린더" 화면. 공휴일 + 내 일정(calendar_event 테이블, docs/supabase_schema.sql
// 20번 항목)을 보여준다. 날짜를 누르면 그날을 24시간 타임라인으로 보여주는 모달이 뜨고, 거기서
// 일정을 추가/삭제한다. 저장은 프론트가 본인 것만(RLS) 직접 한다.
// 추천학습 연동(2026-10-24): 추천학습 화면에서 "캘린더에 학습 일정 넣기"로 넣은 일정은 learning_todo_id로
// 할 일과 연결돼 있어서(docs/supabase_schema.sql 22번) 체크박스가 붙고, 체크하면 추천학습 할 일도 완료가 된다.
// 현재 목표기업(2026-10-24): 학습 일정은 공고마다 따로라, 사이드바에서 고른 현재 목표기업(jobId) 것만 보여준다.
// 직접 넣은 일반 일정은 항상 보인다. jobId가 없으면(목표기업이 하나도 없음) 학습 일정도 전부 보여준다.
// 챗봇 "직무 준비" 공부 계획(2026-11-04)의 학습 일정·시험 일정은 특정 기업 것이 아니라 항상 보인다.
// 할 일(2026-11-04, 구글 캘린더 Tasks 같은 것): 시간이 정해진 일정과 별개로 날짜에 붙는 체크리스트(calendar_task, 28번).
// 날짜 상세에서 제목만 적어 바로 추가하거나, 하루 보기의 "+ 할 일"에서 시간·메모까지. 목표기업과 무관하게 항상 보인다.

const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토']
const HOURS = Array.from({ length: 24 }, (_, h) => h)

// 모바일에선 캘린더가 "캘린더" 탭과 "메뉴 > 캘린더" 두 군데에 동시에 떠 있을 수 있어서(Dashboard.jsx),
// 한쪽에서 일정을 바꾸면 이 이벤트로 알려서 다른 쪽도 다시 불러오게 한다.
const CALENDAR_CHANGED = 'calendar-events-changed'

const pad = (n) => String(n).padStart(2, '0')
const toKey = (y, m, d) => `${y}-${pad(m + 1)}-${pad(d)}` // m은 0부터(JS Date 기준)

function todayKey() {
  const now = new Date()
  return toKey(now.getFullYear(), now.getMonth(), now.getDate())
}

// '16:00' → '오후 4:00'
function formatTime(hhmm) {
  const [h, m] = hhmm.split(':').map(Number)
  const period = h < 12 ? '오전' : '오후'
  const hour12 = h % 12 === 0 ? 12 : h % 12
  return `${period} ${hour12}:${pad(m)}`
}

// '16:00', '18:00' → '오후 4:00 ~ 오후 6:00' (종료 시각은 선택이라 없으면 시작만)
function formatRange(ev) {
  return ev.end ? `${formatTime(ev.start)} ~ ${formatTime(ev.end)}` : formatTime(ev.start)
}

// 해당 월을 6주(42칸) 그리드로 만든다 — 앞뒤 달 날짜로 빈칸을 채워서 달마다 높이가 안 바뀌게
function buildMonthCells(year, month) {
  const firstWeekday = new Date(year, month, 1).getDay()
  return Array.from({ length: 42 }, (_, i) => {
    const date = new Date(year, month, 1 - firstWeekday + i)
    return {
      key: toKey(date.getFullYear(), date.getMonth(), date.getDate()),
      day: date.getDate(),
      weekday: date.getDay(),
      inMonth: date.getMonth() === month,
    }
  })
}

function dateLabel(key) {
  const [y, m, d] = key.split('-').map(Number)
  return `${m}월 ${d}일 (${WEEKDAYS[new Date(y, m - 1, d).getDay()]})`
}

export default function Calendar({ profile, jobId = null, targetLabel = '', onBack, onOpenLesson }) {
  const today = todayKey()
  const [cursor, setCursor] = useState(() => {
    const now = new Date()
    return { year: now.getFullYear(), month: now.getMonth() }
  })
  const [selected, setSelected] = useState(today)
  const [modalDate, setModalDate] = useState(null) // 하루 타임라인 모달을 띄운 날짜 키, null = 닫힘
  const [events, setEvents] = useState([])
  const [tasks, setTasks] = useState([])
  const [tasksMissing, setTasksMissing] = useState(false) // 28번 테이블이 없는 DB — 할 일 칸만 숨긴다
  const [loadError, setLoadError] = useState('')
  const [reloadTick, setReloadTick] = useState(0)
  // 밀린 학습을 자동으로 미뤘으면 안내(이번 접속에서 미룬 결과) — 닫으면 사라짐
  const [caughtUp, setCaughtUp] = useState(() => lastCatchUpResult())

  useEffect(() => {
    const onCaughtUp = (e) => setCaughtUp(e.detail)
    window.addEventListener(LEARNING_CAUGHT_UP, onCaughtUp)
    if (profile?.id) runLearningCatchUp(profile.id) // 대시보드에서 이미 돌았으면 바로 끝남(하루 한 번)
    return () => window.removeEventListener(LEARNING_CAUGHT_UP, onCaughtUp)
  }, [profile?.id])

  const cells = useMemo(() => buildMonthCells(cursor.year, cursor.month), [cursor])
  const rangeStart = cells[0].key
  const rangeEnd = cells[cells.length - 1].key

  // 화면에 보이는 42칸 범위의 일정만 불러온다
  useEffect(() => {
    if (!profile?.id) return
    let cancelled = false

    async function load() {
      const query = (columns) =>
        supabase
          .from('calendar_event')
          .select(columns)
          .eq('user_id', profile.id)
          .gte('event_date', rangeStart)
          .lte('event_date', rangeEnd)
          .order('start_time')
      const base = 'id, event_date, start_time, end_time, title, summary, learning_todo_id'
      // 비교분석에서 세운 공부 계획(29번)은 공고가 할 일이 아니라 계획(study_plan.job_id)에 있다
      // 할 일 설명(learning_todo.detail, 29번)도 같이 — 일정 제목만으로는 그날 무엇을 할지 안 보였다(2026-11-07)
      let { data, error } = await query(`${base}, learning_todo(is_completed, job_id, detail, study_plan(job_id))`)
      if (error && error.message.includes('detail')) ({ data, error } = await query(`${base}, learning_todo(is_completed, job_id, study_plan(job_id))`))
      if (error && error.message.includes('study_plan')) ({ data, error } = await query(`${base}, learning_todo(is_completed, job_id)`))
      // 연결 칸(22번)이 아직 없는 DB에서도 일반 일정은 보이게
      if (error && error.message.includes('learning_todo')) {
        ;({ data, error } = await query('id, event_date, start_time, end_time, title, summary'))
      }
      if (cancelled) return
      if (error) {
        console.error('일정 조회 실패:', error)
        setLoadError(`일정을 불러오지 못했어요: ${error.message}`)
        return
      }
      setLoadError('')
      setEvents(
        data.map((row) => ({
          id: row.id,
          date: row.event_date,
          start: row.start_time.slice(0, 5), // Postgres time은 'HH:MM:SS'로 온다
          end: row.end_time ? row.end_time.slice(0, 5) : null,
          title: row.title,
          summary: row.summary ?? '',
          todoId: row.learning_todo_id ?? null, // 추천학습 할 일에서 온 일정이면 그 할 일 id
          done: Boolean(row.learning_todo?.is_completed),
          todoDetail: row.learning_todo?.detail ?? '', // 그 할 일의 목표·산출물·완료 기준 등
          jobId: todoJobId(row.learning_todo),
        }))
      )
    }

    load()
    return () => {
      cancelled = true
    }
  }, [profile?.id, rangeStart, rangeEnd, reloadTick])

  // 할 일은 따로 불러온다 — 할 일 조회가 실패해도 일정은 보이게
  useEffect(() => {
    if (!profile?.id) return
    let cancelled = false
    loadTasks(profile.id, rangeStart, rangeEnd)
      .then((list) => {
        if (cancelled) return
        setTasks(list)
        setTasksMissing(false)
      })
      .catch((error) => {
        if (cancelled) return
        if (isMissingTaskTable(error)) setTasksMissing(true)
        else setLoadError(`할 일을 불러오지 못했어요: ${error.message}`)
      })
    return () => {
      cancelled = true
    }
  }, [profile?.id, rangeStart, rangeEnd, reloadTick])

  useEffect(() => {
    const reload = () => setReloadTick((n) => n + 1)
    window.addEventListener(CALENDAR_CHANGED, reload)
    return () => window.removeEventListener(CALENDAR_CHANGED, reload)
  }, [])

  const eventsByDate = useMemo(() => {
    const map = {}
    for (const ev of events) {
      // 다른 목표기업의 학습 일정 — 챗봇 "직무 준비" 계획(목표기업 없음, jobId null)은 항상 보인다
      if (jobId != null && ev.todoId && ev.jobId != null && ev.jobId !== jobId) continue
      ;(map[ev.date] ??= []).push(ev)
    }
    for (const list of Object.values(map)) list.sort((a, b) => a.start.localeCompare(b.start))
    return map
  }, [events, jobId])

  const tasksByDate = useMemo(() => {
    const map = {}
    for (const task of tasks) (map[task.date] ??= []).push(task)
    for (const key of Object.keys(map)) map[key] = sortTasks(map[key])
    return map
  }, [tasks])

  // 할 일 체크 — 바로 화면에 반영하고, 실패하면 되돌린다
  const toggleTask = async (task) => {
    const flip = (done) => setTasks((prev) => prev.map((t) => (t.id === task.id ? { ...t, done } : t)))
    flip(!task.done)
    try {
      await setTaskDone(task.id, !task.done)
    } catch (error) {
      flip(task.done)
      setLoadError(`할 일 완료 표시를 저장하지 못했어요: ${error.message}`)
    }
  }

  const removeTask = async (task) => {
    try {
      await deleteTask(task.id)
    } catch (error) {
      window.alert(`삭제 실패: ${error.message}`)
    }
  }

  const addTaskOn = (dateKey) => (fields) => {
    if (!profile?.id) return Promise.reject(new Error('로그인 정보를 확인할 수 없어요.'))
    return addTask(profile.id, { date: dateKey, ...fields })
  }

  const moveMonth = (delta) =>
    setCursor(({ year, month }) => {
      const d = new Date(year, month + delta, 1)
      return { year: d.getFullYear(), month: d.getMonth() }
    })

  // 추천학습 할 일 완료 토글 — 같은 할 일의 다른 날짜 일정들도 같이 바뀐다(learning_todo 한 행을 공유)
  const toggleLearning = async (ev) => {
    const next = !ev.done
    setEvents((prev) => prev.map((e) => (e.todoId === ev.todoId ? { ...e, done: next } : e)))
    const { error } = await supabase.from('learning_todo').update({ is_completed: next }).eq('id', ev.todoId)
    if (error) {
      setEvents((prev) => prev.map((e) => (e.todoId === ev.todoId ? { ...e, done: !next } : e)))
      setLoadError(`완료 표시를 저장하지 못했어요: ${error.message}`)
      return
    }
    window.dispatchEvent(new Event(CALENDAR_CHANGED)) // 다른 곳에 열린 캘린더도 맞춘다
  }

  const goToday = () => {
    const now = new Date()
    setCursor({ year: now.getFullYear(), month: now.getMonth() })
    setSelected(today)
  }

  const selectCell = (cell) => {
    setSelected(cell.key)
    setModalDate(cell.key)
    // 앞뒤 달 날짜를 누르면 그 달로 넘어간다
    if (!cell.inMonth) {
      const [y, m] = cell.key.split('-').map(Number)
      setCursor({ year: y, month: m - 1 })
    }
  }

  const selHoliday = getHoliday(selected)
  const selEvents = eventsByDate[selected] ?? []
  const selTasks = tasksByDate[selected] ?? []

  return (
    <section className="panel cream calendar">
      <div className="calendar-topbar">
        <div className="calendar-month-nav">
          <button type="button" className="calendar-nav-button" onClick={() => moveMonth(-1)} aria-label="이전 달">
            ‹
          </button>
          <h2 className="calendar-title">
            {cursor.year}년 {cursor.month + 1}월
          </h2>
          <button type="button" className="calendar-nav-button" onClick={() => moveMonth(1)} aria-label="다음 달">
            ›
          </button>
        </div>
        <div className="calendar-topbar-controls">
          <button type="button" className="calendar-today-button" onClick={goToday}>
            오늘
          </button>
          <button type="button" className="calendar-back" onClick={onBack}>
            뒤로
          </button>
        </div>
      </div>

      {loadError && <p className="calendar-error">{loadError}</p>}
      {jobId != null && targetLabel && (
        <p className="calendar-target-note">🎯 학습 일정은 현재 목표기업({targetLabel}) 것만 보여요 — 메인 사이드바에서 바꿀 수 있어요.</p>
      )}
      {caughtUp?.moved > 0 && (
        <p className="calendar-catchup">
          ⏰ 기간 안에 완료하지 못한 학습 {caughtUp.overdueTodos}개가 있어서, 남은 학습 일정 {caughtUp.moved}개를 오늘부터
          다시 이어서 배치했어요.
          <button type="button" onClick={() => setCaughtUp(null)} aria-label="안내 닫기">
            ×
          </button>
        </p>
      )}

      <div className="calendar-grid">
        {WEEKDAYS.map((w, i) => (
          <div key={w} className={`calendar-weekday${i === 0 ? ' sun' : i === 6 ? ' sat' : ''}`}>
            {w}
          </div>
        ))}

        {cells.map((cell) => {
          const holiday = getHoliday(cell.key)
          const dayEvents = eventsByDate[cell.key] ?? []
          const dayTasks = tasksByDate[cell.key] ?? []
          const classes = ['calendar-cell']
          if (!cell.inMonth) classes.push('outside')
          if (holiday || cell.weekday === 0) classes.push('red')
          else if (cell.weekday === 6) classes.push('blue')
          if (cell.key === today) classes.push('today')
          if (cell.key === selected) classes.push('selected')

          return (
            <button key={cell.key} type="button" className={classes.join(' ')} onClick={() => selectCell(cell)}>
              <span className="calendar-day">{cell.day}</span>
              {holiday && <span className="calendar-holiday">{holiday}</span>}
              {/* 칸에는 대제목만(학습 일정은 과목별로 하나) — 자세한 내용은 아래 목록이나 하루 보기에서 */}
              {calendarChips(dayEvents).map((chip) => (
                <span
                  key={chip.key}
                  className={`calendar-event${chip.learning ? ' learning' : ''}${chip.done ? ' done' : ''}`}
                  title={chip.titles.join('\n')}
                >
                  {chip.label}
                </span>
              ))}
              {dayTasks.map((task) => (
                <span
                  key={`t${task.id}`}
                  className={`calendar-event task${task.done ? ' done' : ''}`}
                  title={[task.time, task.title].filter(Boolean).join(' ')}
                >
                  {task.done ? '✓' : '○'} {task.title}
                </span>
              ))}
            </button>
          )
        })}
      </div>

      <div className="calendar-detail">
        <h3 className="calendar-detail-title">
          {dateLabel(selected)}
          {selHoliday && <span className="calendar-detail-holiday">{selHoliday}</span>}
          <button type="button" className="calendar-detail-open" onClick={() => setModalDate(selected)}>
            24시간 보기 · 일정/할 일 추가
          </button>
        </h3>
        {selEvents.length === 0 ? (
          selTasks.length === 0 && <p className="calendar-empty">등록된 일정이 없어요.</p>
        ) : (
          <ul className="calendar-detail-list">
            {selEvents.map((ev) => (
              <li key={ev.id} className={`calendar-detail-item${ev.done ? ' done' : ''}`}>
                <span className={`calendar-detail-bar${ev.todoId ? ' learning' : ''}`} />
                <div className="calendar-detail-body">
                  <p className="calendar-detail-event-title">
                    {ev.todoId && (
                      <input
                        type="checkbox"
                        className="calendar-learning-check"
                        checked={ev.done}
                        onChange={() => toggleLearning(ev)}
                        aria-label={`${ev.title} 완료`}
                      />
                    )}
                    {ev.title}
                  </p>
                  <p className="calendar-detail-time">{formatRange(ev)}</p>
                  {ev.summary && <p className="calendar-detail-summary">{ev.summary}</p>}
                  <LearningTodoDetail text={ev.todoDetail} />
                  <LessonLink todoId={ev.todoId} onOpenLesson={onOpenLesson} />
                </div>
              </li>
            ))}
          </ul>
        )}

        {!tasksMissing && (
          <div className="calendar-tasks">
            <p className="calendar-tasks-title">✅ 할 일</p>
            {selTasks.length > 0 && (
              <ul className="task-list">
                {selTasks.map((task) => (
                  <TaskItem key={task.id} task={task} onToggle={toggleTask} onDelete={removeTask} />
                ))}
              </ul>
            )}
            <TaskQuickAdd onAdd={(title) => addTaskOn(selected)({ title })} />
          </div>
        )}
      </div>

      {modalDate && (
        <DayModal
          dateKey={modalDate}
          events={eventsByDate[modalDate] ?? []}
          tasks={tasksMissing ? null : tasksByDate[modalDate] ?? []}
          profile={profile}
          isToday={modalDate === today}
          onToggleLearning={toggleLearning}
          onOpenLesson={onOpenLesson}
          onToggleTask={toggleTask}
          onDeleteTask={removeTask}
          onAddTask={addTaskOn(modalDate)}
          onClose={() => setModalDate(null)}
        />
      )}
    </section>
  )
}

// 학습 일정 → 학습 상세보기의 그 차시 수업 노트(2026-11-16). 학습 일정이 아니면(todoId 없음) 안 그린다.
function LessonLink({ todoId, onOpenLesson }) {
  if (!todoId || !onOpenLesson) return null
  return (
    <button type="button" className="lesson-open-link" onClick={() => onOpenLesson(todoId)}>
      📖 수업 노트 보기
    </button>
  )
}

// kind: 'event'(시간이 정해진 일정) | 'task'(할 일 — 시간은 선택, taskTime)
// 학습 일정에 연결된 할 일 설명(2026-11-07) — "목표: …", "산출물: …", "자료: URL" 같은 줄. 자료 링크는 서버가 검증된 목록에서만
// 붙인 것이라 링크로 연다(roadmap.py LEARNING_RESOURCES). 공부 계획의 설명은 한 문단이라 그대로 보인다.
function LearningTodoDetail({ text }) {
  if (!text) return null
  return (
    <div className="calendar-todo-detail">
      {text.split('\n').map((line, i) => {
        const url = line.startsWith('자료: ') ? line.slice(4).trim() : ''
        return (
          <p key={i}>
            {url.startsWith('https://') ? (
              <>
                자료:{' '}
                <a href={url} target="_blank" rel="noreferrer">
                  {url}
                </a>
              </>
            ) : (
              line
            )}
          </p>
        )
      })}
    </div>
  )
}

const EMPTY_FORM = { kind: 'event', start: '09:00', end: '10:00', taskTime: '', title: '', summary: '' }

// 하루를 00시~23시 한 시간 단위 행으로 나열하고, 각 일정은 시작 시각이 속한 시간 행에 보여준다.
// 할 일은 시간이 있으면 그 시간 행에, 없으면 타임라인 위 "할 일" 줄에 보여준다(구글 캘린더의 종일 칸처럼).
// tasks가 null이면 할 일 테이블(28번)이 없는 DB라 할 일 기능을 숨긴다.
function DayModal({
  dateKey,
  events,
  tasks,
  profile,
  isToday,
  onToggleLearning,
  onOpenLesson,
  onToggleTask,
  onDeleteTask,
  onAddTask,
  onClose,
}) {
  const [form, setForm] = useState(null) // null = 추가 폼 닫힘
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)
  const [deletingId, setDeletingId] = useState(null)
  const timelineRef = useRef(null)
  const rowRefs = useRef([])
  const tasksEnabled = tasks !== null

  const byHour = useMemo(() => {
    const map = HOURS.map(() => [])
    for (const ev of events) map[Number(ev.start.slice(0, 2))].push(ev)
    return map
  }, [events])

  const taskByHour = useMemo(() => {
    const map = HOURS.map(() => [])
    for (const task of tasks ?? []) if (task.time) map[Number(task.time.slice(0, 2))].push(task)
    return map
  }, [tasks])
  const allDayTasks = (tasks ?? []).filter((t) => !t.time)

  // 모달을 열면 첫 일정(없으면 오늘은 지금 시각, 다른 날은 오전 8시) 근처로 스크롤해둔다
  useEffect(() => {
    const firstHour = events.length > 0 ? Number(events[0].start.slice(0, 2)) : isToday ? new Date().getHours() : 8
    const row = rowRefs.current[Math.max(0, firstHour - 1)]
    if (timelineRef.current && row) timelineRef.current.scrollTop = row.offsetTop
    // 날짜를 바꿔 열 때만 맞추고, 일정이 추가/삭제될 때마다 스크롤이 튀지 않게 events는 일부러 뺀다
  }, [dateKey])

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const openForm = (hour, kind = 'event') => {
    setFormError('')
    setForm(
      hour === undefined
        ? { ...EMPTY_FORM, kind }
        : {
            ...EMPTY_FORM,
            kind,
            start: `${pad(hour)}:00`,
            end: hour < 23 ? `${pad(hour + 1)}:00` : '23:59',
            taskTime: `${pad(hour)}:00`,
          }
    )
  }

  const updateForm = (field, value) => setForm((prev) => ({ ...prev, [field]: value }))

  const handleAdd = async (e) => {
    e.preventDefault()
    const title = form.title.trim()
    if (form.kind === 'task') {
      if (!title) return setFormError('할 일을 입력해주세요.')
      setSaving(true)
      setFormError('')
      try {
        await onAddTask({ title, time: form.taskTime || null, details: form.summary })
        setForm(null)
      } catch (error) {
        setFormError(`저장 실패: ${error.message}`)
      } finally {
        setSaving(false)
      }
      return
    }
    if (!title) return setFormError('일정 이름을 입력해주세요.')
    if (!form.start) return setFormError('시작 시간을 정해주세요.')
    if (form.end && form.end <= form.start) return setFormError('종료 시간은 시작 시간보다 뒤여야 해요.')
    if (!profile?.id) return setFormError('로그인 정보를 확인할 수 없어요.')

    setSaving(true)
    setFormError('')
    const { error } = await supabase.from('calendar_event').insert({
      user_id: profile.id,
      event_date: dateKey,
      start_time: form.start,
      end_time: form.end || null,
      title,
      summary: form.summary.trim() || null,
    })
    setSaving(false)
    if (error) {
      setFormError(`저장 실패: ${error.message}`)
      return
    }
    setForm(null)
    window.dispatchEvent(new Event(CALENDAR_CHANGED))
  }

  const handleDelete = async (ev) => {
    if (!window.confirm(`"${ev.title}" 일정을 삭제할까요?`)) return
    setDeletingId(ev.id)
    const { error } = await supabase.from('calendar_event').delete().eq('id', ev.id)
    setDeletingId(null)
    if (error) {
      window.alert(`삭제 실패: ${error.message}`)
      return
    }
    window.dispatchEvent(new Event(CALENDAR_CHANGED))
  }

  const holiday = getHoliday(dateKey)

  return (
    <div className="calendar-modal-backdrop" onClick={onClose}>
      <div
        className="calendar-modal"
        role="dialog"
        aria-modal="true"
        aria-label={`${dateLabel(dateKey)} 일정`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="calendar-modal-head">
          <h3 className="calendar-modal-title">
            {dateLabel(dateKey)}
            {holiday && <span className="calendar-detail-holiday">{holiday}</span>}
          </h3>
          <div className="calendar-modal-head-actions">
            {!form && (
              <>
                <button type="button" className="calendar-modal-add" onClick={() => openForm()}>
                  + 일정 추가
                </button>
                {tasksEnabled && (
                  <button type="button" className="calendar-modal-add task" onClick={() => openForm(undefined, 'task')}>
                    + 할 일
                  </button>
                )}
              </>
            )}
            <button type="button" className="calendar-modal-close" onClick={onClose} aria-label="닫기">
              ×
            </button>
          </div>
        </div>

        {form && (
          <form className="calendar-form" onSubmit={handleAdd}>
            {/* 구글 캘린더처럼 같은 창에서 일정/할 일을 바꿔 만든다 */}
            {tasksEnabled && (
              <div className="calendar-form-kind" role="tablist">
                {[
                  ['event', '일정'],
                  ['task', '할 일'],
                ].map(([kind, label]) => (
                  <button
                    key={kind}
                    type="button"
                    role="tab"
                    aria-selected={form.kind === kind}
                    className={form.kind === kind ? 'active' : undefined}
                    onClick={() => updateForm('kind', kind)}
                  >
                    {label}
                  </button>
                ))}
              </div>
            )}
            {form.kind === 'task' ? (
              <div className="calendar-form-times">
                <label>
                  시간 <span className="calendar-form-optional">(선택 — 비우면 하루 할 일)</span>
                  <input type="time" value={form.taskTime} onChange={(e) => updateForm('taskTime', e.target.value)} />
                </label>
              </div>
            ) : (
              <div className="calendar-form-times">
                <label>
                  시작
                  <input
                    type="time"
                    value={form.start}
                    onChange={(e) => updateForm('start', e.target.value)}
                    required
                  />
                </label>
                <span className="calendar-form-tilde">~</span>
                <label>
                  종료 <span className="calendar-form-optional">(선택)</span>
                  <input type="time" value={form.end} onChange={(e) => updateForm('end', e.target.value)} />
                </label>
              </div>
            )}
            <input
              type="text"
              className="calendar-form-input"
              placeholder={form.kind === 'task' ? '할 일 (예: 자기소개서 첫 문단 고치기)' : '일정 이름 (예: 정보처리기사 필기 공부)'}
              value={form.title}
              onChange={(e) => updateForm('title', e.target.value)}
              maxLength={60}
              autoFocus
            />
            <textarea
              className="calendar-form-input"
              placeholder={form.kind === 'task' ? '메모 (선택)' : '간단한 요약 (선택)'}
              value={form.summary}
              onChange={(e) => updateForm('summary', e.target.value)}
              rows={2}
              maxLength={300}
            />
            {formError && <p className="calendar-form-error">{formError}</p>}
            <div className="calendar-form-actions">
              <button type="button" onClick={() => setForm(null)} disabled={saving}>
                취소
              </button>
              <button type="submit" className="primary" disabled={saving}>
                {saving ? '저장 중...' : '추가'}
              </button>
            </div>
          </form>
        )}

        {tasksEnabled && allDayTasks.length > 0 && (
          <div className="calendar-modal-tasks">
            <p className="calendar-tasks-title">✅ 할 일</p>
            <ul className="task-list">
              {allDayTasks.map((task) => (
                <TaskItem key={task.id} task={task} onToggle={onToggleTask} onDelete={onDeleteTask} />
              ))}
            </ul>
          </div>
        )}

        <ol className="calendar-timeline" ref={timelineRef}>
          {HOURS.map((h) => (
            <li key={h} className="calendar-hour-row" ref={(el) => (rowRefs.current[h] = el)}>
              <span className="calendar-hour-label">{pad(h)}:00</span>
              <div className="calendar-hour-slot">
                {byHour[h].map((ev) => (
                  <div key={ev.id} className={`calendar-hour-event${ev.todoId ? ' learning' : ''}${ev.done ? ' done' : ''}`}>
                    <div className="calendar-hour-event-body">
                      <p className="calendar-hour-event-title">
                        {ev.todoId && (
                          <input
                            type="checkbox"
                            className="calendar-learning-check"
                            checked={ev.done}
                            onChange={() => onToggleLearning(ev)}
                            aria-label={`${ev.title} 완료`}
                          />
                        )}
                        {ev.title}
                      </p>
                      <p className="calendar-hour-event-time">
                        {ev.start}
                        {ev.end ? ` ~ ${ev.end}` : ''}
                      </p>
                      {ev.summary && <p className="calendar-hour-event-summary">{ev.summary}</p>}
                      <LearningTodoDetail text={ev.todoDetail} />
                      <LessonLink todoId={ev.todoId} onOpenLesson={onOpenLesson} />
                    </div>
                    <button
                      type="button"
                      className="calendar-hour-event-delete"
                      onClick={() => handleDelete(ev)}
                      disabled={deletingId === ev.id}
                      aria-label={`${ev.title} 일정 삭제`}
                      title="삭제"
                    >
                      ×
                    </button>
                  </div>
                ))}
                {taskByHour[h].length > 0 && (
                  <ul className="task-list">
                    {taskByHour[h].map((task) => (
                      <TaskItem key={task.id} task={task} onToggle={onToggleTask} onDelete={onDeleteTask} />
                    ))}
                  </ul>
                )}
                {/* 빈 시간칸을 누르면 그 시각으로 미리 채운 추가 폼을 연다 */}
                <button
                  type="button"
                  className="calendar-hour-add"
                  onClick={() => openForm(h)}
                  aria-label={`${h}시에 일정 추가`}
                >
                  +
                </button>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </div>
  )
}
