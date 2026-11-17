import { supabase } from './supabaseClient'
import { reportQuota } from './aiQuota.js'
import { CALENDAR_CHANGED } from './learningAgenda.js'

// 학습 상세보기(2026-11-16, 사용자 "공부 계획이 너무 단촐해 — 선생님·교수님처럼 상세하게 / 좌측 메뉴에 학습 상세보기").
// 공부 계획(study_plan: 챗봇 직무 준비·비교분석 공부 계획 세우기)과 추천학습(learning_todo.job_id)의 할 일을 "과목" 단위로 묶어
// 강의 계획표처럼 보여주고, 할 일(차시)을 열면 서버가 만든 수업 노트(POST /api/roadmap/lesson, learning_todo.guide 31번)를 보여준다.
// 조회는 본인 것만(RLS) 직접, 수업 노트만 서버(Gemini).

const TODO_COLUMNS =
  'id, job_id, study_plan_id, category, stage, content, detail, step_order, is_completed, ' +
  'techstack(name), job(title, company(name)), calendar_event(event_date, title)'
const PLAN_COLUMNS = 'id, goal, item_name, overview, job_id, created_at, job(title, company(name))'

const CATEGORY_LABEL = { certificate: '추천 자격증', project: '추천 프로젝트 경험' }
const DURATION = /^\s*\((\d+)\s*(?:[~-]\s*(\d+))?\s*(일|주)\)\s*/

/** 할 일 앞 "(2일)" 떼기 — 화면 제목용(일수는 캘린더 날짜로 보여줌) */
export const stripDuration = (text) => (text ?? '').replace(DURATION, '').trim()

/**
 * 할 일이 속한 과목 이름 — 기술 이름 → 계획의 기술 이름 → 캘린더 일정 제목 "이름: 할 일"의 앞부분 → 종류 이름.
 * 챗봇 "직무 준비" 계획은 한 계획에 여러 항목이 섞이고 자격증은 tech_id가 없어서 일정 제목(studySchedule.js가 만듦)에서 읽는다.
 * 서버 roadmap.py _lesson_item_name과 같은 규칙 — 바꾸면 둘 다.
 */
export function todoItemName(todo, plan) {
  const tech = todo.techstack?.name?.trim()
  if (tech) return tech
  if (plan?.item_name?.trim()) return plan.item_name.trim()
  for (const event of todo.calendar_event ?? []) {
    const title = event?.title ?? ''
    const i = title.indexOf(': ')
    if (i > 0) return title.slice(0, i).trim()
  }
  if (todo.stage === '공통 과제') return '공통 과제'
  return CATEGORY_LABEL[todo.category] ?? '학습'
}

const jobLabel = (job) => [job?.company?.name, job?.title].filter(Boolean).join(' · ')

/**
 * 할 일·계획 행 → 과목 목록(순수 함수).
 * course: { key, name, group, overview, jobId, kind, total, done, complete, nextDate, stages: [{ stage, todos }], todos }
 * todo:   { id, no(차시 번호), stage, title, content, detail, done, firstDate, lastDate, days }
 */
export function buildCourses(todoRows, planRows) {
  const plans = new Map((planRows ?? []).map((p) => [p.id, p]))
  const courses = new Map()
  for (const row of todoRows ?? []) {
    const plan = row.study_plan_id ? plans.get(row.study_plan_id) : null
    if (row.study_plan_id && !plan) continue // 계획을 못 읽은 할 일(지워지는 중 등)은 건너뜀
    if (!plan && row.job_id == null) continue
    const name = todoItemName(row, plan)
    const key = plan ? `p${plan.id}:${name}` : `j${row.job_id}:${name}`
    if (!courses.has(key)) {
      const job = plan ? plan.job : row.job
      courses.set(key, {
        key,
        name,
        group: plan
          ? plan.job_id
            ? `📘 공부 계획 · ${jobLabel(job) || '목표기업'}`
            : `🧭 직무 준비 · ${plan.goal || '목표 직무'}`
          : `🎯 추천학습 · ${jobLabel(job) || '목표기업'}`,
        // 비교분석 계획은 기술 하나짜리라 계획 설명이 곧 과목 설명. 직무 준비 계획(여러 항목)은 설명이 없다.
        overview: plan?.item_name ? plan.overview ?? '' : '',
        jobId: plan ? plan.job_id ?? null : row.job_id,
        planId: plan?.id ?? null,
        kind: row.category === 'certificate' ? 'cert' : 'tech',
        rows: [],
      })
    }
    courses.get(key).rows.push(row)
  }

  return [...courses.values()]
    .map(({ rows, ...course }) => {
      const todos = rows
        .sort((a, b) => (a.step_order ?? 0) - (b.step_order ?? 0))
        .map((t, i) => {
          const dates = (t.calendar_event ?? []).map((e) => e.event_date).filter(Boolean).sort()
          return {
            id: t.id,
            planId: t.study_plan_id ?? null,
            no: i + 1,
            stage: t.stage || '할 일',
            title: stripDuration(t.content),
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
      const done = todos.filter((t) => t.done).length
      const nextTodo = todos.find((t) => !t.done)
      return {
        ...course,
        todos,
        stages,
        total: todos.length,
        done,
        complete: todos.length > 0 && done === todos.length,
        nextDate: nextTodo?.firstDate ?? null,
      }
    })
    .sort(
      (a, b) =>
        Number(a.complete) - Number(b.complete) || // 안 끝난 과목 먼저
        (a.nextDate ?? '9999').localeCompare(b.nextDate ?? '9999') || // 다음 공부일이 빠른 순
        a.group.localeCompare(b.group) ||
        a.name.localeCompare(b.name)
    )
}

/** 과목들을 화면 묶음(group 제목)별로 — 순서는 buildCourses 정렬에서 그 묶음이 처음 나온 순서 */
export function groupCourses(courses) {
  const groups = new Map()
  for (const course of courses ?? []) {
    if (!groups.has(course.group)) groups.set(course.group, [])
    groups.get(course.group).push(course)
  }
  return [...groups.entries()].map(([label, items]) => ({ label, courses: items }))
}

export const findCourseOfTodo = (courses, todoId) => (courses ?? []).find((c) => c.todos.some((t) => t.id === todoId)) ?? null

// ---------------------------------------------------------------- 삭제(2026-11-17)
// 학습 상세보기에서 차시(할 일)나 과목을 지운다. learning_todo를 지우면 그 캘린더 학습 일정은 DB가 같이 지운다
// (calendar_event.learning_todo_id on delete cascade, 22번) — 캘린더·오늘 할 일·사이드바는 그 일정을 읽으니 자동으로 빠진다.
// 공부 계획(study_plan)의 할 일이 하나도 안 남으면 계획째 지운다: 계획에 직접 붙은 시험 일정(27번 ③)과 비교분석 "공부계획" 카드가
// 빈 채로 남지 않게. 여러 항목이 섞인 챗봇 계획에서 자격증 과목만 지우면 그 자격증의 시험 일정만 골라 지운다.

/** 이 할 일들을 지우면 할 일이 하나도 안 남는 공부 계획 id(순수 함수) */
export function emptiedPlanIds(courses, deletedIds) {
  const gone = new Set(deletedIds)
  const remaining = new Map() // planId → 지우고 남는 할 일 수
  const touched = new Set()
  for (const course of courses ?? []) {
    for (const todo of course.todos) {
      if (todo.planId == null) continue
      remaining.set(todo.planId, (remaining.get(todo.planId) ?? 0) + (gone.has(todo.id) ? 0 : 1))
      if (gone.has(todo.id)) touched.add(todo.planId)
    }
  }
  return [...touched].filter((id) => remaining.get(id) === 0)
}

/** 자격증 과목의 시험 일정 제목들 — studySchedule.js buildExamEvents와 같은 형식(바꾸면 둘 다) */
export const examEventTitles = (certName) => [
  `📝 ${certName} 원서접수 시작`,
  `📝 ${certName} 원서접수 마감`,
  `✏️ ${certName} 시험`,
  `📢 ${certName} 합격 발표`,
]

/**
 * 할 일 지우기. todoIds가 한 과목 전체면(wholeCourse) 그 과목의 자격증 시험 일정도 지운다.
 * 반환: { removedPlans } — 같이 지워진 공부 계획 수
 */
export async function deleteLearningTodos(userId, courses, todoIds, wholeCourse = null) {
  if (!todoIds.length) return { removedPlans: 0 }
  const emptied = emptiedPlanIds(courses, todoIds)
  const { error } = await supabase.from('learning_todo').delete().eq('user_id', userId).in('id', todoIds)
  if (error) throw error
  if (emptied.length) {
    // 계획을 지우면 남은 시험 일정도 cascade(27번 ③)
    const { error: planError } = await supabase.from('study_plan').delete().eq('user_id', userId).in('id', emptied)
    if (planError) throw planError
  } else if (wholeCourse?.kind === 'cert' && wholeCourse.planId != null) {
    const { error: examError } = await supabase
      .from('calendar_event')
      .delete()
      .eq('user_id', userId)
      .eq('study_plan_id', wholeCourse.planId)
      .is('learning_todo_id', null)
      .in('title', examEventTitles(wholeCourse.name))
    if (examError) throw examError
  }
  window.dispatchEvent(new Event(CALENDAR_CHANGED)) // 캘린더·오늘 할 일·사이드바·공부계획 화면이 다시 읽는다
  return { removedPlans: emptied.length }
}

export async function loadCourses(userId) {
  const todosQuery = (columns) =>
    supabase.from('learning_todo').select(columns).eq('user_id', userId).order('step_order', { ascending: true })
  const [todoRes, planRes] = await Promise.all([
    todosQuery(TODO_COLUMNS),
    supabase.from('study_plan').select(PLAN_COLUMNS).eq('user_id', userId).order('created_at'),
  ])
  let { data: todos, error } = todoRes
  if (error && error.message.includes('detail')) ({ data: todos, error } = await todosQuery(TODO_COLUMNS.replace('detail, ', '')))
  if (error) throw error
  if (planRes.error) throw planRes.error
  return buildCourses(todos, planRes.data)
}

/** 수업 노트 — 처음이면 서버가 만들어 저장(몇 초), 다음부턴 저장된 것. force면 새로 만든다. */
export async function requestLesson(todoId, force = false) {
  const { data } = await supabase.auth.getSession()
  const res = await fetch('/api/roadmap/lesson', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${data.session?.access_token ?? ''}` },
    body: JSON.stringify({ todoId, force }),
  })
  const body = await res.json().catch(() => null)
  if (!res.ok) {
    reportQuota(body?.quota)
    throw new Error(
      typeof body?.detail === 'string' ? body.detail : `수업 노트 서버에 연결하지 못했어요. 잠시 후 다시 시도해주세요. (HTTP ${res.status})`
    )
  }
  return body // { guide, cached, saved }
}
