import { supabase } from './supabaseClient'
import { CALENDAR_CHANGED } from './learningAgenda.js'

// 비교분석의 기술별 공부 계획(2026-11-04, docs/supabase_schema.sql 29번). "이러한 학습을 추천해요"에서 부족한 기술을 누르면
// 체크 대신 그 기술의 공부 계획을 세우고(studyPlanApi.createStudyPlan, jobId 포함), "공부계획" 화면이 그 공고의 계획들을
// 계획 설명·단계별 할 일·할 일 설명·캘린더 날짜와 함께 보여준다. 조회/체크/삭제는 본인 것만(RLS) 직접.

const PLAN_COLUMNS =
  'id, goal, item_name, overview, weekdays, created_at, ' +
  'learning_todo(id, stage, content, detail, step_order, is_completed, calendar_event(event_date, start_time, end_time))'

// 29번이 없는 DB — 화면에서 "SQL을 먼저 적용해 주세요" 안내를 띄우려고 구분한다
export const isMissingPlanColumns = (error) =>
  ['job_id', 'item_name', 'overview', 'detail'].some((col) => error?.message?.includes(col))

// 기술 이름 비교 키 — 대소문자·공백·점·하이픈 무시(roadmap.py _tech_key와 같은 규칙)
export const planKey = (name) => (name ?? '').toLowerCase().replace(/[\s.\-_]/g, '')

export async function loadJobStudyPlans(userId, jobId) {
  const { data, error } = await supabase
    .from('study_plan')
    .select(PLAN_COLUMNS)
    .eq('user_id', userId)
    .eq('job_id', jobId)
    .order('created_at')
  if (error) throw error
  return (data ?? []).map(summarizePlan)
}

/**
 * DB 계획 한 건 → 화면용.
 *   { id, name, overview, total, done, complete, firstDate, lastDate, time, stages: [{ stage, todos }] }
 *   todo: { id, content, detail, done, firstDate, lastDate, days }  (days = 캘린더에 들어간 공부일 수)
 */
export function summarizePlan(plan) {
  const todos = [...(plan.learning_todo ?? [])]
    .sort((a, b) => a.step_order - b.step_order)
    .map((t) => {
      const dates = (t.calendar_event ?? []).map((e) => e.event_date).sort()
      return {
        id: t.id,
        stage: t.stage || '할 일',
        content: t.content,
        detail: t.detail ?? '',
        done: Boolean(t.is_completed),
        firstDate: dates[0] ?? null,
        lastDate: dates.at(-1) ?? null,
        days: dates.length,
      }
    })
  const stages = []
  for (const todo of todos) {
    const last = stages.at(-1)
    if (last && last.stage === todo.stage) last.todos.push(todo)
    else stages.push({ stage: todo.stage, todos: [todo] })
  }
  const events = (plan.learning_todo ?? []).flatMap((t) => t.calendar_event ?? [])
  const dates = events.map((e) => e.event_date).sort()
  const first = events[0]
  const done = todos.filter((t) => t.done).length
  return {
    id: plan.id,
    name: plan.item_name || plan.goal,
    overview: plan.overview ?? '',
    weekdays: plan.weekdays ?? [],
    total: todos.length,
    done,
    complete: todos.length > 0 && done === todos.length,
    firstDate: dates[0] ?? null,
    lastDate: dates.at(-1) ?? null,
    time: first ? [first.start_time, first.end_time].filter(Boolean).map((t) => t.slice(0, 5)).join('~') : '',
    stages,
  }
}

// 기술 이름 → 계획(같은 기술 계획이 여럿이면 나중 것 — 서버가 다시 세우면 예전 걸 지우지만 혹시 남아도 최신을 보이게)
export function plansByTech(plans) {
  const map = new Map()
  for (const plan of plans ?? []) map.set(planKey(plan.name), plan)
  return map
}

/**
 * 로드맵 완료(roadmap.is_completed, "로드맵 완료율")를 공부 계획 진행과 맞춘다 — 체크박스를 없애고 계획으로 바꿔서(2026-11-04),
 * 계획이 있는 기술은 "계획의 할 일을 다 끝냈는가"가 곧 완료다. 계획이 없는 기술은 건드리지 않는다(예전에 직접 체크한 값 유지).
 * 반환: 바꿔야 할 [{ id, completed }]
 */
export function completionUpdates(steps, plans) {
  const byTech = plansByTech(plans)
  const updates = []
  for (const step of steps ?? []) {
    const plan = byTech.get(planKey(step.techstack?.name))
    if (plan && plan.complete !== Boolean(step.is_completed)) updates.push({ id: step.id, completed: plan.complete })
  }
  return updates
}

export async function setPlanTodoDone(todoId, done) {
  const { error } = await supabase.from('learning_todo').update({ is_completed: done }).eq('id', todoId)
  if (error) throw error
  window.dispatchEvent(new Event(CALENDAR_CHANGED))
}
