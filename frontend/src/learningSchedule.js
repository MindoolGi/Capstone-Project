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

/**
 * 밀린 학습 자동 미루기(2026-10-24, 사용자 요청: "오늘 할 일을 못하면 다음 날로 미뤄서 전체 일정이 뒤로 밀리게").
 *
 * events: [{ id, date, todoId, jobId, done }] — 추천학습에서 넣은 캘린더 일정(같은 jobId = 같은 학습 계획).
 * 할 일은 여러 날짜에 걸쳐 있고 완료 체크는 할 일 단위라, "마지막 날이 지났는데도 완료 안 된 할 일"만 밀린 것으로 본다
 * (3일짜리의 1일차가 지난 건 정상 진행 중). 밀린 게 있으면 그 할 일의 마지막 날부터 뒤에 있는 미완료 일정을
 * 오늘부터 다시 이어서 배치한다 → 전체가 그만큼 뒤로 밀린다. 주말·공휴일 포함 여부는 기존 일정에서 알아낸다
 * (쉬는 날에 잡힌 일정이 하나라도 있으면 포함). 완료한 할 일의 일정은 건드리지 않는다.
 * 반환: { updates: [{ id, date }], overdueTodos: 밀린 할 일 수 }
 */
export function planCatchUp(events, todayKey) {
  const updates = []
  let overdueTodos = 0
  const byPlan = new Map()
  for (const e of events) {
    if (!byPlan.has(e.jobId)) byPlan.set(e.jobId, [])
    byPlan.get(e.jobId).push(e)
  }
  for (const plan of byPlan.values()) {
    const lastDateByTodo = new Map()
    for (const e of plan) {
      if (e.done) continue
      if (!lastDateByTodo.has(e.todoId) || e.date > lastDateByTodo.get(e.todoId)) lastDateByTodo.set(e.todoId, e.date)
    }
    const overdue = [...lastDateByTodo.values()].filter((date) => date < todayKey)
    if (overdue.length === 0) continue
    overdueTodos += overdue.length
    const pivot = overdue.sort()[0]
    const includeWeekends = plan.some((e) => isRestDay(fromDateKey(e.date)))
    const days = studyDays(todayKey, includeWeekends)
    const movable = plan
      .filter((e) => !e.done && e.date >= pivot)
      .sort((a, b) => (a.date === b.date ? a.id - b.id : a.date < b.date ? -1 : 1))
    for (const e of movable) {
      const date = days.next().value
      if (date !== e.date) updates.push({ id: e.id, date })
    }
  }
  return { updates, overdueTodos }
}
