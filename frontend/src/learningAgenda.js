import { supabase } from './supabaseClient'

// "오늘 할 학습" (2026-10-24) — 추천학습에서 캘린더에 넣은 학습 일정(calendar_event.learning_todo_id)을 날짜별로 모아
// 체크리스트 화면(TodayChecklist.jsx)과 메인 사이드바 요약이 같이 쓴다. 체크는 learning_todo.is_completed 한 칸을
// 바꾸는 거라 캘린더·추천학습 화면과 자동으로 같은 상태가 된다(셋 다 같은 행을 봄).

export const CALENDAR_CHANGED = 'calendar-events-changed'
// 목표기업이 추가·삭제됐을 때(비교분석 화면) — 메인 사이드바 "🎯 목표 기업"이 새로고침 없이 바로 다시 불러오게.
export const TARGETS_CHANGED = 'targets-changed'

// [from, to] 범위의 학습 일정을 할 일 완료 상태·목표기업 이름과 함께 불러온다(본인 것만, RLS).
export async function loadLearningAgenda(userId, fromKey, toKey) {
  const { data, error } = await supabase
    .from('calendar_event')
    .select(
      'id, event_date, start_time, end_time, title, learning_todo_id, ' +
        'learning_todo(is_completed, job_id, job(title, company(name)))'
    )
    .eq('user_id', userId)
    .not('learning_todo_id', 'is', null)
    .gte('event_date', fromKey)
    .lte('event_date', toKey)
    .order('event_date')
    .order('start_time')
  if (error) throw error
  return data ?? []
}

/**
 * 불러온 행 → 화면용 구조.
 *   today: 오늘 일정을 목표기업별로 묶은 것 [{ jobId, label, items }]
 *   todayTotal / todayDone: 오늘 할 일 수 / 그중 완료 수(같은 할 일이 하루에 두 번 있어도 한 번으로)
 *   upcoming: 내일부터의 일정을 날짜별로 [{ date, items }]
 * item: { eventId, todoId, title, time, done, jobId }
 * jobId를 주면 그 목표기업(공고)의 학습 일정만 — 사이드바에서 고른 "현재 목표기업"(user.active_job_id) 기준.
 */
export function buildAgenda(allRows, todayKey, jobId = null) {
  const rows = jobId == null ? allRows : allRows.filter((r) => r.learning_todo?.job_id === jobId)
  const toItem = (row) => {
    const job = row.learning_todo?.job
    return {
      eventId: row.id,
      todoId: row.learning_todo_id,
      title: row.title,
      time: [row.start_time, row.end_time].filter(Boolean).map((t) => t.slice(0, 5)).join(' ~ '),
      done: Boolean(row.learning_todo?.is_completed),
      jobId: row.learning_todo?.job_id ?? null,
      jobLabel: job ? [job.company?.name, job.title].filter(Boolean).join(' · ') : '',
    }
  }
  const todayItems = rows.filter((r) => r.event_date === todayKey).map(toItem)
  const groups = new Map()
  for (const item of todayItems) {
    if (!groups.has(item.jobId)) groups.set(item.jobId, { jobId: item.jobId, label: item.jobLabel, items: [] })
    groups.get(item.jobId).items.push(item)
  }
  const todayTodos = new Map(todayItems.map((i) => [i.todoId, i.done]))
  const upcomingMap = new Map()
  for (const row of rows) {
    if (row.event_date <= todayKey) continue
    if (!upcomingMap.has(row.event_date)) upcomingMap.set(row.event_date, [])
    upcomingMap.get(row.event_date).push(toItem(row))
  }
  return {
    today: [...groups.values()],
    todayTotal: todayTodos.size,
    todayDone: [...todayTodos.values()].filter(Boolean).length,
    upcoming: [...upcomingMap.entries()].map(([date, items]) => ({ date, items })),
  }
}

// 체크 — 같은 할 일의 다른 날짜 일정/캘린더/추천학습 화면도 따라 바뀌게 알린다.
export async function setLearningTodoDone(todoId, done) {
  const { error } = await supabase.from('learning_todo').update({ is_completed: done }).eq('id', todoId)
  if (error) throw error
  window.dispatchEvent(new Event(CALENDAR_CHANGED))
}
