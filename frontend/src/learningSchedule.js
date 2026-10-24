import { getHoliday } from './data/koreanHolidays.js'

// 추천학습 할 일(learning_todo) → 캘린더 일정(calendar_event) 배치 (2026-10-24, 추천학습 ↔ 캘린더 연동).
// 할 일 문구 맨 앞의 기간 "(2일)"/"(2~3일)"/"(1주)"만큼 공부일을 차례로 잡아서, 공부하는 날마다 일정을 하나씩
// 만든다("Docker: Minikube 환경 구축 (1/2일차)"). 화면과 분리해 둔 순수 함수라 learningSchedule.test.js로 검사한다.

const pad = (n) => String(n).padStart(2, '0')
const DURATION = /^\s*\((\d+)(?:\s*~\s*(\d+))?\s*(일|주)\)\s*/

export function toDateKey(date) {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export function fromDateKey(key) {
  const [y, m, d] = key.split('-').map(Number)
  return new Date(y, m - 1, d)
}

// "(2~3일) 공식 문서 읽기" → { days: 3, text: '공식 문서 읽기' }. 범위면 넉넉하게 큰 쪽, 기간이 없으면 1일.
export function parseDuration(content) {
  const text = content ?? ''
  const match = text.match(DURATION)
  if (!match) return { days: 1, text: text.trim() }
  const amount = Number(match[2] ?? match[1])
  return { days: Math.max(1, match[3] === '주' ? amount * 7 : amount), text: text.slice(match[0].length).trim() }
}

function isRestDay(date) {
  const day = date.getDay()
  return day === 0 || day === 6 || Boolean(getHoliday(toDateKey(date)))
}

// startKey부터 공부할 수 있는 날을 하나씩 돌려준다(includeWeekends=false면 주말·공휴일 건너뜀).
function* studyDays(startKey, includeWeekends) {
  const date = fromDateKey(startKey)
  for (;;) {
    if (includeWeekends || !isRestDay(date)) yield toDateKey(date)
    date.setDate(date.getDate() + 1)
  }
}

/**
 * todos: [{ id, content, stage, techName, step_order }] — 넣을 순서대로(같은 기술끼리, 학습 → 실습 → 미니 프로젝트).
 * 반환: { events: calendar_event에 넣을 행들(user_id 제외), totalDays, firstDate, lastDate }
 */
export function buildSchedule(todos, { startDate, startTime, endTime, includeWeekends, label }) {
  const days = studyDays(startDate, includeWeekends)
  const events = []
  for (const todo of todos) {
    const { days: span, text } = parseDuration(todo.content)
    for (let i = 1; i <= span; i++) {
      events.push({
        learning_todo_id: todo.id,
        event_date: days.next().value,
        start_time: startTime,
        end_time: endTime || null,
        title: `${todo.techName}: ${text}${span > 1 ? ` (${i}/${span}일차)` : ''}`.slice(0, 120),
        summary: [todo.stage, label ? `추천학습 · ${label}` : '추천학습'].filter(Boolean).join(' · '),
      })
    }
  }
  return {
    events,
    totalDays: events.length,
    firstDate: events[0]?.event_date ?? null,
    lastDate: events[events.length - 1]?.event_date ?? null,
  }
}
