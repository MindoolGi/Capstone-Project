import { supabase } from './supabaseClient'
import { CALENDAR_CHANGED } from './learningAgenda.js'

// 캘린더 "할 일"(2026-11-04) — 구글 캘린더 Tasks처럼 날짜에 붙는 체크리스트(calendar_task, docs/supabase_schema.sql 28번).
// 시간은 선택, 체크하면 완료. 캘린더(Calendar.jsx)와 체크리스트(TodayChecklist.jsx)가 같이 쓴다. 본인 것만(RLS) 직접 조회/저장.
// 바꾸면 CALENDAR_CHANGED를 보내서 다른 곳에 열린 캘린더·체크리스트도 다시 불러오게 한다.

const COLUMNS = 'id, task_date, due_time, title, details, is_completed'

// 28번 테이블이 아직 없는 DB — 할 일만 빼고 캘린더의 나머지는 그대로 보이게 하려고 구분한다
export const isMissingTaskTable = (error) => Boolean(error?.message?.includes('calendar_task'))

export function rowToTask(row) {
  return {
    id: row.id,
    date: row.task_date,
    time: row.due_time ? row.due_time.slice(0, 5) : null, // Postgres time은 'HH:MM:SS'로 온다
    title: row.title,
    details: row.details ?? '',
    done: Boolean(row.is_completed),
  }
}

// 안 한 것 먼저(완료한 건 아래로, 구글 Tasks처럼) → 시간 없는 것 먼저 → 시간순 → 만든 순
export function sortTasks(tasks) {
  return [...tasks].sort(
    (a, b) =>
      Number(a.done) - Number(b.done) ||
      (a.time ?? '').localeCompare(b.time ?? '') ||
      a.id - b.id
  )
}

/**
 * 체크리스트 화면용으로 나눈다.
 *   overdue: 오늘 전 날짜인데 아직 안 한 것(날짜순) — 자동으로 옮기지는 않고 "지난 할 일"로 계속 보여준다
 *   today: 오늘 것(정렬)
 *   upcoming: 내일부터 날짜별 [{ date, items }]
 */
export function splitTasks(tasks, todayKey) {
  const overdue = tasks
    .filter((t) => t.date < todayKey && !t.done)
    .sort((a, b) => a.date.localeCompare(b.date) || a.id - b.id)
  const today = sortTasks(tasks.filter((t) => t.date === todayKey))
  const byDate = new Map()
  for (const t of tasks) {
    if (t.date <= todayKey) continue
    if (!byDate.has(t.date)) byDate.set(t.date, [])
    byDate.get(t.date).push(t)
  }
  const upcoming = [...byDate.keys()].sort().map((date) => ({ date, items: sortTasks(byDate.get(date)) }))
  return { overdue, today, upcoming }
}

export async function loadTasks(userId, fromKey, toKey) {
  const { data, error } = await supabase
    .from('calendar_task')
    .select(COLUMNS)
    .eq('user_id', userId)
    .gte('task_date', fromKey)
    .lte('task_date', toKey)
  if (error) throw error
  return (data ?? []).map(rowToTask)
}

// 오늘 전인데 안 한 할 일 — 체크리스트의 "지난 할 일"용(오래된 게 너무 많이 쌓이지 않게 최근 것부터 최대 50개)
export async function loadOverdueTasks(userId, todayKey) {
  const { data, error } = await supabase
    .from('calendar_task')
    .select(COLUMNS)
    .eq('user_id', userId)
    .eq('is_completed', false)
    .lt('task_date', todayKey)
    .order('task_date', { ascending: false })
    .limit(50)
  if (error) throw error
  return (data ?? []).map(rowToTask)
}

const changed = () => window.dispatchEvent(new Event(CALENDAR_CHANGED))

export async function addTask(userId, { date, time = null, title, details = '' }) {
  const { error } = await supabase.from('calendar_task').insert({
    user_id: userId,
    task_date: date,
    due_time: time || null,
    title: title.trim(),
    details: details.trim() || null,
  })
  if (error) throw error
  changed()
}

export async function setTaskDone(taskId, done) {
  const { error } = await supabase
    .from('calendar_task')
    .update({ is_completed: done, completed_at: done ? new Date().toISOString() : null })
    .eq('id', taskId)
  if (error) throw error
  changed()
}

export async function deleteTask(taskId) {
  const { error } = await supabase.from('calendar_task').delete().eq('id', taskId)
  if (error) throw error
  changed()
}
