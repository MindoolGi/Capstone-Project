import { useMemo, useState } from 'react'
import { getHoliday } from '../data/koreanHolidays.js'
import './Calendar.css'

// "TO-DO LIST → 캘린더" 화면. 지금은 공휴일 + 테스트 일정만 보여준다.
// 일정 저장용 DB 테이블이 아직 없어서 일정은 코드에 고정값으로 넣어둠 — 일정 추가/수정 기능을
// 만들 때 Supabase 테이블로 옮길 것.
const EVENTS = [{ id: 1, date: '2026-10-09', title: '일정 테스트', start: '16:00', end: '18:00' }]

const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토']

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

export default function Calendar({ onBack }) {
  const today = todayKey()
  const [cursor, setCursor] = useState(() => {
    const now = new Date()
    return { year: now.getFullYear(), month: now.getMonth() }
  })
  const [selected, setSelected] = useState(today)

  const cells = useMemo(() => buildMonthCells(cursor.year, cursor.month), [cursor])

  const eventsByDate = useMemo(() => {
    const map = {}
    for (const ev of EVENTS) (map[ev.date] ??= []).push(ev)
    for (const list of Object.values(map)) list.sort((a, b) => a.start.localeCompare(b.start))
    return map
  }, [])

  const moveMonth = (delta) =>
    setCursor(({ year, month }) => {
      const d = new Date(year, month + delta, 1)
      return { year: d.getFullYear(), month: d.getMonth() }
    })

  const goToday = () => {
    const now = new Date()
    setCursor({ year: now.getFullYear(), month: now.getMonth() })
    setSelected(today)
  }

  const selectCell = (cell) => {
    setSelected(cell.key)
    // 앞뒤 달 날짜를 누르면 그 달로 넘어간다
    if (!cell.inMonth) {
      const [y, m] = cell.key.split('-').map(Number)
      setCursor({ year: y, month: m - 1 })
    }
  }

  const [selYear, selMonth, selDay] = selected.split('-').map(Number)
  const selWeekday = WEEKDAYS[new Date(selYear, selMonth - 1, selDay).getDay()]
  const selHoliday = getHoliday(selected)
  const selEvents = eventsByDate[selected] ?? []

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

      <div className="calendar-grid">
        {WEEKDAYS.map((w, i) => (
          <div key={w} className={`calendar-weekday${i === 0 ? ' sun' : i === 6 ? ' sat' : ''}`}>
            {w}
          </div>
        ))}

        {cells.map((cell) => {
          const holiday = getHoliday(cell.key)
          const events = eventsByDate[cell.key] ?? []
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
              {events.map((ev) => (
                <span key={ev.id} className="calendar-event" title={`${ev.title} (${formatTime(ev.start)} ~ ${formatTime(ev.end)})`}>
                  {ev.title}
                </span>
              ))}
            </button>
          )
        })}
      </div>

      <div className="calendar-detail">
        <h3 className="calendar-detail-title">
          {selMonth}월 {selDay}일 ({selWeekday})
          {selHoliday && <span className="calendar-detail-holiday">{selHoliday}</span>}
        </h3>
        {selEvents.length === 0 ? (
          <p className="calendar-empty">등록된 일정이 없어요.</p>
        ) : (
          <ul className="calendar-detail-list">
            {selEvents.map((ev) => (
              <li key={ev.id} className="calendar-detail-item">
                <span className="calendar-detail-bar" />
                <div>
                  <p className="calendar-detail-event-title">{ev.title}</p>
                  <p className="calendar-detail-time">
                    {formatTime(ev.start)} ~ {formatTime(ev.end)}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
