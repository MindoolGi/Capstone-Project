import { supabase } from './supabaseClient'
import { CALENDAR_CHANGED } from './learningAgenda.js'
import {
  buildExamEvents,
  buildStudySchedule,
  countStudyDays,
  examDeadline,
  shortDate,
  weekdaysLabel,
} from './studySchedule.js'

// 챗봇 "직무 준비 → 공부 계획" 흐름(2026-11-04)의 서버 호출과 캘린더 저장.
//   1) 챗봇이 직무 공통 요구사항을 버튼(role_options)으로 보여줌 → 사용자가 고름
//   2) requestStudySetup: 공부 시간·자격증 시험 일정(사용자가 직접 입력)을 묻는 답(study_setup) — chat.py, Gemini 안 씀
//   3) createStudyPlan: 서버가 할 일을 만들어 저장(study_plan + learning_todo) → 여기서 날짜를 배치해 캘린더에 넣음
// 캘린더 저장은 추천학습의 "캘린더에 넣기"처럼 프론트가 본인 것만(RLS) 직접 한다.

async function postJson(path, body) {
  const { data } = await supabase.auth.getSession()
  const res = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${data.session?.access_token ?? ''}` },
    body: JSON.stringify(body),
  })
  const json = await res.json().catch(() => null)
  if (!res.ok) {
    throw new Error(
      typeof json?.detail === 'string' ? json.detail : `챗봇 서버에 연결하지 못했어요. 잠시 후 다시 시도해주세요. (HTTP ${res.status})`
    )
  }
  return json
}

const sameName = (a, b) => (a ?? '').replace(/\s+/g, '').toLowerCase() === (b ?? '').replace(/\s+/g, '').toLowerCase()

export async function requestStudySetup(goal, items) {
  const body = await postJson('/api/chat/study/setup', { goal, items: items.map(({ kind, name }) => ({ kind, name })) })
  return { answer: body.answer, jobs: [], widget: body.widget }
}

/**
 * setup: study_setup 위젯 데이터 { goal, items } — jobId가 있으면 비교분석의 "공부 계획 세우기"(그 공고의 기술 하나, 2026-11-04):
 *        서버가 공고 내용을 보고 계획 설명까지 쓰고, 같은 공고·기술의 예전 계획은 교체한다.
 * choice: { startDate, weekdays, skipHolidays, startTime, endTime, depth('basic'|'project'|'job'), exams: { 자격증 이름: { regStart, regEnd, examDate, resultDate } } }
 * 반환: 계획 요약(study_done 위젯 데이터)
 */
export async function createStudyPlan(userId, setup, choice) {
  const { startDate, weekdays, skipHolidays, startTime, endTime } = choice
  const exams = choice.exams ?? {}
  const items = setup.items.map((item) => {
    const deadline = item.kind === 'cert' ? examDeadline(exams[item.name]) : null
    return {
      kind: item.kind,
      name: item.name,
      deadline,
      availableDays: deadline ? countStudyDays(startDate, deadline, { weekdays, skipHolidays }) : null,
    }
  })

  const plan = await postJson('/api/chat/study/plan', {
    goal: setup.goal,
    items,
    weekdays,
    skipHolidays,
    startTime,
    endTime: endTime || null,
    jobId: setup.jobId ?? null,
    depth: choice.depth ?? 'project',
  })

  const schedule = buildStudySchedule(
    items.map((item) => ({ ...item, todos: plan.todos.filter((t) => t.kind === item.kind && sameName(t.itemName, item.name)) })),
    {
      startDate,
      weekdays,
      skipHolidays,
      startTime,
      endTime,
      goal: plan.goal,
      planId: plan.planId,
      label: setup.jobId ? `비교분석 · ${plan.goal}` : undefined,
    }
  )
  const examEvents = items
    .filter((i) => i.kind === 'cert')
    .flatMap((i) => buildExamEvents(i.name, exams[i.name], plan.planId))
  const rows = [...schedule.events, ...examEvents].map((e) => ({ ...e, user_id: userId }))

  for (let i = 0; i < rows.length; i += 200) {
    const { error } = await supabase.from('calendar_event').insert(rows.slice(i, i + 200))
    if (error) {
      // 일정이 반쯤만 들어간 계획이 남지 않게 계획째 지운다(할 일·이미 넣은 일정은 cascade로 같이 지워짐)
      await supabase.from('study_plan').delete().eq('id', plan.planId)
      throw new Error(`캘린더에 일정을 넣지 못했어요: ${error.message}`)
    }
  }
  window.dispatchEvent(new Event(CALENDAR_CHANGED))

  return {
    type: 'study_done',
    planId: plan.planId,
    goal: plan.goal,
    todoCount: plan.todos.length,
    studyDays: schedule.studyDays,
    firstDate: schedule.firstDate,
    lastDate: schedule.lastDate,
    examCount: examEvents.length,
    when: `${weekdaysLabel(weekdays)} ${startTime}${endTime ? `~${endTime}` : ''}`,
    deadlines: items.filter((i) => i.deadline).map((i) => ({ name: i.name, date: i.deadline })),
    warnings: schedule.warnings,
  }
}

export function studyDoneAnswer(done) {
  const lines = ['공부 계획을 만들어 캘린더에 넣었어요!']
  if (done.firstDate) {
    lines.push(
      `• 공부: 할 일 ${done.todoCount}개 · ${done.studyDays}일 (${shortDate(done.firstDate)}~${shortDate(done.lastDate)}, ${done.when})`
    )
  }
  for (const d of done.deadlines) lines.push(`• ${d.name}: 시험 ${shortDate(d.date)} 전에 공부가 끝나게 맞췄어요.`)
  if (done.examCount > 0) lines.push(`• 시험 접수·시험·발표 일정 ${done.examCount}개도 캘린더에 넣었어요.`)
  for (const w of done.warnings) {
    lines.push(
      w.type === 'late'
        ? `• ⚠️ ${w.name}: 시험 전에 공부할 수 있는 날이 없어서 시험일 뒤로 배치됐어요. 다음 시험 일정으로 다시 만들어 보세요.`
        : `• ⚠️ ${w.name}: 시험 전까지 공부할 수 있는 날이 ${w.available}일이라 계획(${w.needed}일)을 줄여서 맞췄어요. 요일을 늘리면 여유가 생겨요.`
    )
  }
  lines.push("진행 상황은 '오늘 할 학습'과 캘린더에서 체크할 수 있어요. 못 끝낸 날이 있으면 다음 공부일로 자동으로 밀려요.")
  return lines.join('\n')
}

export async function deleteStudyPlan(planId) {
  // 계획을 지우면 할 일(learning_todo)과 캘린더 일정(학습·시험)이 cascade로 같이 지워진다(docs/supabase_schema.sql 27번)
  const { error } = await supabase.from('study_plan').delete().eq('id', planId)
  if (error) throw error
  window.dispatchEvent(new Event(CALENDAR_CHANGED))
}
