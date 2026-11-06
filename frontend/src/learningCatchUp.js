import { supabase } from './supabaseClient'
import { planCatchUp, toDateKey } from './learningSchedule.js'

// 밀린 학습 자동 미루기 실행기(2026-10-24). 규칙은 learningSchedule.js의 planCatchUp(테스트 있음)이고,
// 여기는 DB에서 추천학습 일정을 읽어 계산 결과대로 날짜를 고치는 일만 한다.
// 대시보드가 처음 열릴 때와 캘린더를 열 때 부른다. 같은 날 같은 사용자로는 한 번만 돈다(동시에 불려도 1번).
// 바뀐 게 있으면 'calendar-events-changed'(열려 있는 캘린더·추천학습 새로고침)와
// 'learning-caught-up'(detail: { moved, overdueTodos }, 캘린더 안내 문구용)을 알린다.

export const LEARNING_CAUGHT_UP = 'learning-caught-up'
let running = null
let lastRunKey = ''
let lastResult = null

export function lastCatchUpResult() {
  return lastResult
}

export function runLearningCatchUp(userId) {
  const today = toDateKey(new Date())
  const runKey = `${userId}:${today}`
  if (!userId || lastRunKey === runKey) return running ?? Promise.resolve(lastResult)
  lastRunKey = runKey
  running = catchUp(userId, today).finally(() => {
    running = null
  })
  return running
}

async function catchUp(userId, today) {
  const query = (todoColumns) =>
    supabase
      .from('calendar_event')
      .select(`id, event_date, learning_todo_id, learning_todo(${todoColumns})`)
      .eq('user_id', userId)
      .not('learning_todo_id', 'is', null)
  // 챗봇 "직무 준비" 계획(docs/supabase_schema.sql 27번)은 그 계획에서 고른 요일 규칙으로 다시 배치한다.
  // 27번이 아직 없는 DB에선 예전처럼 목표기업 일정만 본다.
  let { data, error } = await query('job_id, is_completed, study_plan_id, study_plan(weekdays, skip_holidays)')
  if (error && error.message.includes('study_plan')) ({ data, error } = await query('job_id, is_completed'))
  if (error) {
    // 연결 칸(docs/supabase_schema.sql 22번)이 없는 DB 등 — 미루기 없이 넘어간다
    console.warn('밀린 학습 확인 실패:', error.message)
    lastRunKey = '' // 다음에 다시 시도
    return null
  }
  const events = (data ?? [])
    .filter((row) => row.learning_todo)
    .map((row) => ({
      id: row.id,
      date: row.event_date,
      todoId: row.learning_todo_id,
      jobId: row.learning_todo.job_id,
      planKey: row.learning_todo.study_plan_id ? `plan${row.learning_todo.study_plan_id}` : undefined,
      weekdays: row.learning_todo.study_plan?.weekdays ?? null,
      skipHolidays: row.learning_todo.study_plan?.skip_holidays ?? true,
      done: Boolean(row.learning_todo.is_completed),
    }))
  const { updates, overdueTodos } = planCatchUp(events, today)
  if (updates.length === 0) {
    lastResult = { moved: 0, overdueTodos: 0 }
    return lastResult
  }
  // id로 한 행씩 고친다(id가 자동 증가 컬럼이라 upsert로 묶을 수 없음 — CLAUDE.md 10번 참고). 20개씩 동시에.
  for (let i = 0; i < updates.length; i += 20) {
    const results = await Promise.all(
      updates
        .slice(i, i + 20)
        .map((u) => supabase.from('calendar_event').update({ event_date: u.date }).eq('id', u.id).eq('user_id', userId))
    )
    const failed = results.find((r) => r.error)
    if (failed) {
      console.warn('밀린 학습 미루기 실패:', failed.error.message)
      lastRunKey = ''
      break
    }
  }
  lastResult = { moved: updates.length, overdueTodos }
  window.dispatchEvent(new Event('calendar-events-changed'))
  window.dispatchEvent(new CustomEvent(LEARNING_CAUGHT_UP, { detail: lastResult }))
  return lastResult
}
