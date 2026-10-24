// learningSchedule.js 단위테스트 — 추천학습 할 일을 캘린더 날짜에 배치하는 규칙.
import { describe, expect, it } from 'vitest'
import { buildSchedule, parseDuration } from './learningSchedule'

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
