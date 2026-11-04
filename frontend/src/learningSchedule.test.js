// learningSchedule.js 단위테스트 — 추천학습 할 일을 캘린더 날짜에 배치하는 규칙.
import { describe, expect, it } from 'vitest'
import { buildSchedule, calendarChips, parseDuration, planCatchUp } from './learningSchedule'

const opts = { startTime: '20:00', endTime: '22:00', includeWeekends: true, label: 'A사 · 백엔드' }

describe('parseDuration', () => {
  it('할 일 앞의 기간을 일 수로 읽고 문구에서 뗀다', () => {
    expect(parseDuration('(2일) 공식 문서 읽기')).toEqual({ days: 2, text: '공식 문서 읽기' })
  })
  it('범위면 넉넉하게 큰 쪽, 주는 7일로', () => {
    expect(parseDuration('(2~3일) 실습').days).toBe(3)
    expect(parseDuration('(1주) 미니 프로젝트').days).toBe(7)
  })
  it('기간이 없으면 1일', () => {
    expect(parseDuration('공식 문서 읽기')).toEqual({ days: 1, text: '공식 문서 읽기' })
    expect(parseDuration(null).days).toBe(1)
  })
})

describe('buildSchedule', () => {
  const todos = [
    { id: 1, content: '(2일) 개념 익히기', stage: '학습', techName: 'Docker' },
    { id: 2, content: '(1일) 컨테이너 띄우기', stage: '실습', techName: 'Docker' },
  ]

  it('할 일마다 기간만큼 연속된 날에 매일 일정을 만든다', () => {
    const { events, totalDays, firstDate, lastDate } = buildSchedule(todos, { ...opts, startDate: '2026-10-26' })
    expect(events.map((e) => [e.learning_todo_id, e.event_date])).toEqual([
      [1, '2026-10-26'],
      [1, '2026-10-27'],
      [2, '2026-10-28'],
    ])
    expect([totalDays, firstDate, lastDate]).toEqual([3, '2026-10-26', '2026-10-28'])
  })

  it('여러 날짜인 할 일은 N일차 표시, 하루짜리는 표시 없음', () => {
    const { events } = buildSchedule(todos, { ...opts, startDate: '2026-10-26' })
    expect(events[0].title).toBe('Docker: 개념 익히기 (1/2일차)')
    expect(events[2].title).toBe('Docker: 컨테이너 띄우기')
    expect(events[0]).toMatchObject({ start_time: '20:00', end_time: '22:00', summary: '학습 · 추천학습 · A사 · 백엔드' })
  })

  it('주말·공휴일 제외면 건너뛴다', () => {
    // 2026-10-30(금) 다음은 31(토)·11/1(일)을 건너뛰고 11/2(월)
    const { events } = buildSchedule(todos, { ...opts, includeWeekends: false, startDate: '2026-10-30' })
    expect(events.map((e) => e.event_date)).toEqual(['2026-10-30', '2026-11-02', '2026-11-03'])
  })

  it('공휴일(한글날 10/9)도 쉬는 날로 본다', () => {
    const { events } = buildSchedule([todos[1]], { ...opts, includeWeekends: false, startDate: '2026-10-09' })
    expect(events[0].event_date).toBe('2026-10-12')
  })

  it('종료 시간이 없으면 null', () => {
    const { events } = buildSchedule([todos[1]], { ...opts, endTime: '', startDate: '2026-10-26' })
    expect(events[0].end_time).toBeNull()
  })

  it('할 일이 없으면 빈 일정', () => {
    expect(buildSchedule([], { ...opts, startDate: '2026-10-26' })).toEqual({
      events: [],
      totalDays: 0,
      firstDate: null,
      lastDate: null,
    })
  })
})

describe('planCatchUp — 밀린 학습 자동 미루기', () => {
  // 2026-10-26(월) ~ : 할 일 1(2일짜리) → 할 일 2(1일) → 할 일 3(1일), 주말 제외로 넣은 계획
  const plan = (overrides = {}) =>
    [
      { id: 11, date: '2026-10-26', todoId: 1 },
      { id: 12, date: '2026-10-27', todoId: 1 },
      { id: 13, date: '2026-10-28', todoId: 2 },
      { id: 14, date: '2026-10-29', todoId: 3 },
    ].map((e) => ({ jobId: 7, done: false, ...e, ...(overrides[e.todoId] ?? {}) }))

  it('여러 날짜짜리 할 일의 중간 날이 지난 건 밀린 게 아니다', () => {
    // 오늘 10/27 — 할 일 1의 마지막 날이 오늘이라 정상 진행 중
    expect(planCatchUp(plan(), '2026-10-27')).toEqual({ updates: [], overdueTodos: 0 })
  })

  it('마지막 날이 지났는데 미완료면 그날부터 뒤 일정을 오늘부터 다시 이어 배치한다', () => {
    // 오늘 10/28 — 할 일 1(마지막 날 10/27)을 못 끝냄 → 10/27·10/28·10/29 일정이 하루씩 밀림
    const { updates, overdueTodos } = planCatchUp(plan(), '2026-10-28')
    expect(overdueTodos).toBe(1)
    expect(updates).toEqual([
      { id: 12, date: '2026-10-28' },
      { id: 13, date: '2026-10-29' },
      { id: 14, date: '2026-10-30' },
    ])
  })

  it('주말 제외 계획이면 미룰 때도 주말을 건너뛴다', () => {
    // 오늘 10/30(금) — 10/27부터 밀림: 10/30(금), 11/2(월), 11/3(화)
    const { updates } = planCatchUp(plan(), '2026-10-30')
    expect(updates.map((u) => u.date)).toEqual(['2026-10-30', '2026-11-02', '2026-11-03'])
  })

  it('주말에 잡힌 일정이 있던 계획이면 주말도 공부일로 본다', () => {
    const weekendPlan = [
      { id: 1, date: '2026-10-30', todoId: 1, jobId: 7, done: false },
      { id: 2, date: '2026-10-31', todoId: 2, jobId: 7, done: false }, // 토요일
    ]
    expect(planCatchUp(weekendPlan, '2026-10-31').updates).toEqual([
      { id: 1, date: '2026-10-31' },
      { id: 2, date: '2026-11-01' },
    ])
  })

  it('완료한 할 일의 일정은 그대로 둔다', () => {
    // 할 일 1 완료, 할 일 2(10/28)를 못 함 → 오늘 10/29: 할 일 2·3만 밀림
    const { updates } = planCatchUp(plan({ 1: { done: true } }), '2026-10-29')
    expect(updates).toEqual([
      { id: 13, date: '2026-10-29' },
      { id: 14, date: '2026-10-30' },
    ])
  })

  it('목표기업(학습 계획)마다 따로 계산한다', () => {
    const other = [{ id: 99, date: '2026-11-05', todoId: 50, jobId: 8, done: false }]
    const { updates } = planCatchUp([...plan(), ...other], '2026-10-28')
    expect(updates.find((u) => u.id === 99)).toBeUndefined()
  })

  it('챗봇 직무 준비 계획은 계획마다 묶고, 고른 요일로만 다시 배치한다', () => {
    // 월·수만 공부하는 계획(목표기업 없음). 10/26(월) 할 일을 못 끝냄 → 오늘 10/27(화): 10/28(수), 11/2(월)로
    const studyPlan = [
      { id: 1, date: '2026-10-26', todoId: 1 },
      { id: 2, date: '2026-10-28', todoId: 2 },
    ].map((e) => ({ ...e, jobId: null, planKey: 'plan5', weekdays: [1, 3], skipHolidays: true, done: false }))
    const otherPlan = [{ id: 3, date: '2026-10-30', todoId: 9, jobId: null, planKey: 'plan6', weekdays: [5], done: false }]
    expect(planCatchUp([...studyPlan, ...otherPlan], '2026-10-27').updates).toEqual([
      { id: 1, date: '2026-10-28' },
      { id: 2, date: '2026-11-02' },
    ])
  })
})

describe('calendarChips', () => {
  const ev = (id, title, todoId, done = false) => ({ id, title, todoId, done })

  it('학습 일정은 대제목만, 같은 과목은 하나로 합친다', () => {
    const chips = calendarChips([
      ev(1, 'AWS: RDS 데이터베이스를 생성하고 연결하기 (1/2일차)', 10, true),
      ev(2, 'AWS: S3와 CloudFront 연동하기', 11),
      ev(3, 'Git: Branch 생성 및 Merge', 12, true),
    ])
    expect(chips.map((c) => [c.label, c.done, c.titles.length])).toEqual([
      ['AWS', false, 2],
      ['Git', true, 1],
    ])
  })

  it('직접 넣은 일반 일정은 제목 그대로', () => {
    const chips = calendarChips([ev(1, '면접: 카카오', null), ev(2, '면접: 네이버', null)])
    expect(chips.map((c) => [c.label, c.learning])).toEqual([
      ['면접: 카카오', false],
      ['면접: 네이버', false],
    ])
  })
})
