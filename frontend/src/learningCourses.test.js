// learningCourses.js 단위테스트 — 학습 상세보기(2026-11-16): 할 일 → 과목 묶기, 과목 이름 규칙(서버 _lesson_item_name과 같아야 함), 정렬.
import { describe, expect, it, vi } from 'vitest'

vi.mock('./supabaseClient', () => ({ supabase: {} }))
vi.mock('./aiQuota.js', () => ({ reportQuota: () => {} }))
const { buildCourses, emptiedPlanIds, examEventTitles, findCourseOfTodo, groupCourses, stripDuration, todoItemName } =
  await import('./learningCourses.js')

const job = { title: '백엔드 개발자', company: { name: 'A사' } }
const row = (id, extra = {}) => ({
  id,
  job_id: null,
  study_plan_id: null,
  category: 'tech',
  stage: '학습',
  content: `(1일) 할 일 ${id}`,
  detail: '',
  step_order: id,
  is_completed: false,
  techstack: null,
  job: null,
  calendar_event: [],
  ...extra,
})

describe('todoItemName', () => {
  it('기술 이름 → 계획의 기술 이름 → 일정 제목 앞부분 → 종류 순서로 고른다', () => {
    expect(todoItemName(row(1, { techstack: { name: 'AWS' } }), { item_name: 'Docker' })).toBe('AWS')
    expect(todoItemName(row(1), { item_name: 'Docker' })).toBe('Docker')
    expect(todoItemName(row(1, { calendar_event: [{ title: '정보처리기사: 1과목 정리 (1/2일차)' }] }), null)).toBe('정보처리기사')
    expect(todoItemName(row(1, { stage: '공통 과제', category: 'project' }), null)).toBe('공통 과제')
    expect(todoItemName(row(1, { category: 'certificate' }), null)).toBe('추천 자격증')
    expect(todoItemName(row(1), null)).toBe('학습')
  })
})

describe('stripDuration', () => {
  it('앞의 기간 표시만 뗀다', () => {
    expect(stripDuration('(2~3일) EC2 만들기')).toBe('EC2 만들기')
    expect(stripDuration('(1주) 기출 풀이')).toBe('기출 풀이')
    expect(stripDuration('S3 (정적 호스팅)')).toBe('S3 (정적 호스팅)')
  })
})

describe('buildCourses', () => {
  const plans = [
    { id: 10, goal: 'A사 · 백엔드 개발자', item_name: 'AWS', overview: '계획 설명', job_id: 5, job },
    { id: 11, goal: '데이터 분석가', item_name: null, overview: null, job_id: null, job: null },
  ]

  it('비교분석 계획·직무 준비 계획(항목별)·추천학습(기술별)을 각각 과목으로 묶고 차시 번호를 매긴다', () => {
    const todos = [
      row(3, { study_plan_id: 10, stage: '실습', calendar_event: [{ event_date: '2026-11-20' }, { event_date: '2026-11-18' }] }),
      row(1, { study_plan_id: 10 }),
      row(4, { study_plan_id: 11, techstack: { name: 'SQL' } }),
      row(5, { study_plan_id: 11, category: 'certificate', calendar_event: [{ title: 'ADsP: 1과목 (1/2일차)', event_date: '2026-11-30' }] }),
      row(6, { job_id: 5, job, techstack: { name: 'Docker' } }),
      row(7, { job_id: 5, job, techstack: { name: 'Docker' }, is_completed: true }),
    ]
    const courses = buildCourses(todos, plans)
    const byName = Object.fromEntries(courses.map((c) => [c.name, c]))

    expect(Object.keys(byName).sort()).toEqual(['ADsP', 'AWS', 'Docker', 'SQL'])
    const aws = byName.AWS
    expect(aws.group).toBe('📘 공부 계획 · A사 · 백엔드 개발자')
    expect(aws.overview).toBe('계획 설명')
    expect(aws.todos.map((t) => [t.id, t.no])).toEqual([
      [1, 1],
      [3, 2],
    ])
    expect(aws.stages.map((s) => s.stage)).toEqual(['학습', '실습'])
    expect(aws.todos[1]).toMatchObject({ title: '할 일 3', firstDate: '2026-11-18', lastDate: '2026-11-20', days: 2 })

    expect(byName.SQL.group).toBe('🧭 직무 준비 · 데이터 분석가')
    expect(byName.SQL.overview).toBe('') // 여러 항목 계획은 과목 설명 없음
    expect(byName.ADsP.kind).toBe('cert')
    expect(byName.Docker.group).toBe('🎯 추천학습 · A사 · 백엔드 개발자')
    expect(byName.Docker).toMatchObject({ total: 2, done: 1, complete: false })
  })

  it('안 끝난 과목 먼저, 그다음 다음 공부일이 빠른 순', () => {
    const todos = [
      row(1, { job_id: 5, job, techstack: { name: 'Done' }, is_completed: true }),
      row(2, { job_id: 5, job, techstack: { name: 'Later' }, calendar_event: [{ event_date: '2026-12-01' }] }),
      row(3, { job_id: 5, job, techstack: { name: 'Soon' }, calendar_event: [{ event_date: '2026-11-17' }] }),
      row(4, { job_id: 5, job, techstack: { name: 'NoDate' } }),
    ]
    expect(buildCourses(todos, []).map((c) => c.name)).toEqual(['Soon', 'Later', 'NoDate', 'Done'])
  })

  it('계획을 못 읽은 할 일·계획도 공고도 없는 할 일은 뺀다', () => {
    expect(buildCourses([row(1, { study_plan_id: 99 }), row(2)], plans)).toEqual([])
  })

  it('groupCourses·findCourseOfTodo', () => {
    const courses = buildCourses(
      [row(1, { job_id: 5, job, techstack: { name: 'Docker' } }), row(2, { study_plan_id: 10 })],
      plans
    )
    expect(groupCourses(courses).map((g) => g.courses.length)).toEqual([1, 1])
    expect(findCourseOfTodo(courses, 2).name).toBe('AWS')
    expect(findCourseOfTodo(courses, 404)).toBeNull()
  })
})

describe('삭제 — emptiedPlanIds·examEventTitles (2026-11-17)', () => {
  // 계획 10: 할 일 1·2(AWS), 계획 11: 할 일 3(SQLD)·4(Docker) — 챗봇 직무 준비처럼 한 계획에 여러 과목
  const rows = [
    row(1, { study_plan_id: 10 }),
    row(2, { study_plan_id: 10 }),
    row(3, { study_plan_id: 11, category: 'certificate', calendar_event: [{ title: 'SQLD: 1과목 정리' }] }),
    row(4, { study_plan_id: 11, techstack: { name: 'Docker' } }),
    row(5, { job_id: 5, job, techstack: { name: 'Kafka' } }), // 추천학습(계획 없음)
  ]
  const courses = buildCourses(rows, [
    { id: 10, goal: 'A사 · 백엔드 개발자', item_name: 'AWS', overview: '', job_id: 5, job },
    { id: 11, goal: '백엔드 개발자', item_name: null, overview: null, job_id: null, job: null },
  ])

  it('할 일이 하나도 안 남는 계획만 고른다', () => {
    expect(emptiedPlanIds(courses, [1])).toEqual([])
    expect(emptiedPlanIds(courses, [1, 2])).toEqual([10])
    expect(emptiedPlanIds(courses, [3])).toEqual([]) // 같은 계획에 Docker가 남음
    expect(emptiedPlanIds(courses, [3, 4, 1, 2]).sort()).toEqual([10, 11])
    expect(emptiedPlanIds(courses, [5])).toEqual([]) // 계획 없는 추천학습 할 일
  })

  it('과목에 계획 id와 종류가 붙는다(자격증 시험 일정 지우기에 씀)', () => {
    const sqld = courses.find((c) => c.name === 'SQLD')
    expect(sqld).toMatchObject({ planId: 11, kind: 'cert' })
    expect(sqld.todos[0].planId).toBe(11)
  })

  it('시험 일정 제목은 studySchedule.buildExamEvents와 같은 형식', async () => {
    const { buildExamEvents } = await import('./studySchedule.js')
    const made = buildExamEvents('SQLD', { regStart: '2026-12-01', regEnd: '2026-12-05', examDate: '2026-12-20', resultDate: '2027-01-10' }, 11)
    expect(made.map((e) => e.title).sort()).toEqual(examEventTitles('SQLD').sort())
  })
})
