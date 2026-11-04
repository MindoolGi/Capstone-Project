// jobStudyPlans.js 단위테스트 — 비교분석의 기술별 공부 계획(2026-11-04): 화면용 정리, 기술 이름 맞추기, 로드맵 완료 맞추기.
import { describe, expect, it, vi } from 'vitest'

vi.mock('./supabaseClient', () => ({ supabase: {} }))
const { completionUpdates, isMissingPlanColumns, planKey, plansByTech, summarizePlan } = await import('./jobStudyPlans.js')

const todo = (id, stage, done, dates = [], extra = {}) => ({
  id,
  stage,
  content: `(1일) 할 일 ${id}`,
  detail: `설명 ${id}`,
  step_order: id,
  is_completed: done,
  calendar_event: dates.map((d) => ({ event_date: d, start_time: '20:00:00', end_time: '22:00:00' })),
  ...extra,
})

const dbPlan = (overrides = {}) => ({
  id: 1,
  goal: '회사 · 백엔드',
  item_name: 'Docker',
  overview: '배포 업무에 필요해요.',
  weekdays: [1, 3],
  learning_todo: [todo(2, '실습', false, ['2026-11-12']), todo(1, '학습', true, ['2026-11-10', '2026-11-11'])],
  ...overrides,
})

describe('summarizePlan', () => {
  it('할 일을 순서대로 단계별로 묶고, 진행·날짜·시간을 정리한다', () => {
    const plan = summarizePlan(dbPlan())
    expect(plan).toMatchObject({
      id: 1,
      name: 'Docker',
      overview: '배포 업무에 필요해요.',
      total: 2,
      done: 1,
      complete: false,
      firstDate: '2026-11-10',
      lastDate: '2026-11-12',
      time: '20:00~22:00',
    })
    expect(plan.stages.map((s) => [s.stage, s.todos.map((t) => t.id)])).toEqual([
      ['학습', [1]],
      ['실습', [2]],
    ])
    expect(plan.stages[0].todos[0]).toMatchObject({ detail: '설명 1', firstDate: '2026-11-10', lastDate: '2026-11-11', days: 2 })
  })

  it('다 끝내면 complete, 캘린더에 없으면 날짜 없음, 단계가 비면 "할 일"', () => {
    const plan = summarizePlan(dbPlan({ learning_todo: [todo(1, null, true)] }))
    expect(plan).toMatchObject({ complete: true, firstDate: null, time: '' })
    expect(plan.stages[0].stage).toBe('할 일')
  })

  it('할 일이 하나도 없으면 완료로 보지 않는다', () => {
    expect(summarizePlan(dbPlan({ learning_todo: [] })).complete).toBe(false)
  })
})

describe('planKey / plansByTech', () => {
  it('대소문자·공백·점·하이픈을 무시해서 같은 기술로 본다', () => {
    expect(planKey('Node.js')).toBe(planKey('nodejs'))
    expect(planKey('Spring Boot')).toBe(planKey('spring-boot'))
    expect(plansByTech([{ name: 'Node.js', id: 1 }]).get(planKey('NODEJS')).id).toBe(1)
  })
})

describe('completionUpdates', () => {
  const step = (id, name, done) => ({ id, is_completed: done, techstack: { name } })

  it('계획을 다 끝낸 기술은 완료로, 덜 끝낸 기술은 미완료로 맞춘다', () => {
    const plans = [
      { name: 'Docker', complete: true },
      { name: 'AWS', complete: false },
    ]
    expect(completionUpdates([step(1, 'docker', false), step(2, 'AWS', true)], plans)).toEqual([
      { id: 1, completed: true },
      { id: 2, completed: false },
    ])
  })

  it('계획이 없는 기술과 이미 맞는 기술은 건드리지 않는다', () => {
    expect(completionUpdates([step(1, 'Kafka', true), step(2, 'Docker', true)], [{ name: 'Docker', complete: true }])).toEqual([])
  })
})

describe('isMissingPlanColumns', () => {
  it('29번 칸이 없다는 에러만 구분한다', () => {
    expect(isMissingPlanColumns({ message: 'column study_plan.item_name does not exist' })).toBe(true)
    expect(isMissingPlanColumns({ message: 'JWT expired' })).toBe(false)
  })
})
