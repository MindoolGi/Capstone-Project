import { describe, expect, it, vi } from 'vitest'

// supabaseClient는 .env가 있어야 만들어져서, 순수 함수만 검사할 땐 가짜로 바꿔 끼운다
vi.mock('./supabaseClient', () => ({ supabase: {} }))

const { isMissingTaskTable, rowToTask, sortTasks, splitTasks } = await import('./calendarTasks.js')

const task = (id, date, { time = null, done = false } = {}) => ({ id, date, time, title: `할 일 ${id}`, details: '', done })

describe('rowToTask', () => {
  it('DB 행을 화면용으로 바꾸고 시간은 HH:MM만 남긴다', () => {
    expect(
      rowToTask({ id: 1, task_date: '2026-11-05', due_time: '09:30:00', title: '이력서', details: null, is_completed: true })
    ).toEqual({ id: 1, date: '2026-11-05', time: '09:30', title: '이력서', details: '', done: true })
  })

  it('시간이 없으면 null(하루 할 일)', () => {
    expect(rowToTask({ id: 2, task_date: '2026-11-05', due_time: null, title: 'x', is_completed: false }).time).toBeNull()
  })
})

describe('sortTasks', () => {
  it('안 한 것 먼저, 그 안에서 시간 없는 것 → 시간순 → 만든 순', () => {
    const list = [
      task(1, 'd', { done: true }),
      task(2, 'd', { time: '14:00' }),
      task(3, 'd'),
      task(4, 'd', { time: '09:00' }),
      task(5, 'd'),
    ]
    expect(sortTasks(list).map((t) => t.id)).toEqual([3, 5, 4, 2, 1])
  })

  it('원래 배열은 건드리지 않는다', () => {
    const list = [task(2, 'd'), task(1, 'd')]
    sortTasks(list)
    expect(list.map((t) => t.id)).toEqual([2, 1])
  })
})

describe('splitTasks', () => {
  const today = '2026-11-05'

  it('지난 날짜의 안 한 할 일은 overdue로, 이미 한 건 빼고 오래된 순', () => {
    const { overdue } = splitTasks(
      [task(1, '2026-11-03'), task(2, '2026-11-01'), task(3, '2026-11-04', { done: true })],
      today
    )
    expect(overdue.map((t) => t.id)).toEqual([2, 1])
  })

  it('오늘 것은 정렬해서 today로, 내일부터는 날짜별 upcoming으로', () => {
    const { today: todays, upcoming } = splitTasks(
      [task(1, today, { done: true }), task(2, today), task(3, '2026-11-07'), task(4, '2026-11-06'), task(5, '2026-11-06')],
      today
    )
    expect(todays.map((t) => t.id)).toEqual([2, 1])
    expect(upcoming.map((d) => [d.date, d.items.map((t) => t.id)])).toEqual([
      ['2026-11-06', [4, 5]],
      ['2026-11-07', [3]],
    ])
  })
})

describe('isMissingTaskTable', () => {
  it('28번 테이블이 없다는 PostgREST 에러만 구분한다', () => {
    expect(isMissingTaskTable({ message: "Could not find the table 'public.calendar_task' in the schema cache" })).toBe(true)
    expect(isMissingTaskTable({ message: 'JWT expired' })).toBe(false)
    expect(isMissingTaskTable(null)).toBe(false)
  })
})
