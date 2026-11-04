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

  it('챗봇 직무 준비 계획은 목표 직무로 묶고, 목표기업을 골라도 보인다', () => {
    const planRow = {
      ...row(8, '2026-10-24', 30, null),
      learning_todo: { is_completed: false, job_id: null, job: null, study_plan_id: 5, study_plan: { goal: '백엔드 개발자' } },
    }
    const { today, todayTotal } = buildAgenda([...rows, planRow], '2026-10-24', 8)
    expect(today.map((g) => [g.key, g.label])).toEqual([
      [8, '회사8 · 공고8'],
      ['plan5', '🧭 직무 준비 · 백엔드 개발자'],
    ])
    expect(todayTotal).toBe(2)
  })

  it('비교분석에서 세운 공부 계획은 계획의 공고(study_plan.job_id)로 묶고, 다른 목표기업을 고르면 안 보인다', () => {
    const planRow = (id, jobId) => ({
      ...row(id, '2026-10-24', 40 + id, null),
      learning_todo: {
        is_completed: false,
        job_id: null,
        job: null,
        study_plan_id: 6,
        study_plan: { goal: `회사${jobId} · 공고${jobId}`, job_id: jobId },
      },
    })
    const mine = buildAgenda([...rows, planRow(20, 8)], '2026-10-24', 8)
    expect(mine.today.map((g) => [g.key, g.items.length])).toEqual([[8, 2]]) // 그 공고의 추천학습과 한 묶음
    expect(buildAgenda([planRow(20, 9)], '2026-10-24', 8).todayTotal).toBe(0)
    expect(buildAgenda([planRow(20, 9)], '2026-10-24').today[0]).toMatchObject({ key: 9, label: '회사9 · 공고9' })
  })
})
