// learningAgenda.js 단위테스트 — "오늘 할 학습" 묶기(DB 호출 부분은 제외, 순수 함수 buildAgenda만).
import { describe, expect, it, vi } from 'vitest'

vi.mock('./supabaseClient', () => ({ supabase: {} }))
const { buildAgenda } = await import('./learningAgenda')

const row = (id, date, todoId, jobId, done = false, extra = {}) => ({
  id,
  event_date: date,
  start_time: '20:00:00',
  end_time: '22:00:00',
  title: `할 일 ${todoId}`,
  learning_todo_id: todoId,
  learning_todo: { is_completed: done, job_id: jobId, job: { title: `공고${jobId}`, company: { name: `회사${jobId}` } } },
  ...extra,
})

describe('buildAgenda', () => {
  const rows = [
    row(1, '2026-10-24', 10, 7, true),
    row(2, '2026-10-24', 11, 7),
    row(3, '2026-10-24', 20, 8),
    row(4, '2026-10-25', 11, 7),
    row(5, '2026-10-27', 12, 7),
    row(6, '2026-10-23', 9, 7), // 지난 날 — 오늘/다가오는 일정 어디에도 안 들어감
  ]

  it('오늘 일정을 목표기업별로 묶는다', () => {
    const { today } = buildAgenda(rows, '2026-10-24')
    expect(today.map((g) => [g.label, g.items.map((i) => i.todoId)])).toEqual([
      ['회사7 · 공고7', [10, 11]],
      ['회사8 · 공고8', [20]],
    ])
    expect(today[0].items[0]).toMatchObject({ eventId: 1, time: '20:00 ~ 22:00', done: true })
  })

  it('오늘 할 일 수와 완료 수를 센다', () => {
    const { todayTotal, todayDone } = buildAgenda(rows, '2026-10-24')
    expect([todayTotal, todayDone]).toEqual([3, 1])
  })

  it('같은 할 일이 오늘 두 번 있어도 한 번으로 센다', () => {
    const { todayTotal } = buildAgenda([...rows, row(7, '2026-10-24', 11, 7, false, { start_time: '07:00:00' })], '2026-10-24')
    expect(todayTotal).toBe(3)
  })

  it('내일부터의 일정은 날짜별로', () => {
    const { upcoming } = buildAgenda(rows, '2026-10-24')
    expect(upcoming.map((d) => [d.date, d.items.map((i) => i.todoId)])).toEqual([
      ['2026-10-25', [11]],
      ['2026-10-27', [12]],
    ])
  })

  it('일정이 없으면 빈 구조', () => {
    expect(buildAgenda([], '2026-10-24')).toEqual({ today: [], todayTotal: 0, todayDone: 0, upcoming: [] })
  })

  it('종료 시간이 없으면 시작 시간만', () => {
    const { today } = buildAgenda([row(1, '2026-10-24', 10, 7, false, { end_time: null })], '2026-10-24')
    expect(today[0].items[0].time).toBe('20:00')
  })

  it('목표기업을 주면 그 기업의 학습 일정만 (현재 목표기업)', () => {
    const { today, todayTotal, upcoming } = buildAgenda(rows, '2026-10-24', 8)
    expect(today.map((g) => g.jobId)).toEqual([8])
    expect(todayTotal).toBe(1)
    expect(upcoming).toEqual([])
  })
})
