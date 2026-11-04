// studySchedule.js 단위테스트 — 챗봇 "직무 준비" 공부 계획의 날짜 배치(시험 전에 끝나게)와 시험 일정 만들기.
// 2026-11-09는 월요일, 2026-12-25(성탄절)·2027-01-01(신정)은 공휴일(금요일).
import { describe, expect, it } from 'vitest'
import {
  buildExamEvents,
  buildStudySchedule,
  countStudyDays,
  examDateProblem,
  examDeadline,
  fitDurations,
  weekdaysLabel,
} from './studySchedule'

const MWF = { weekdays: [1, 3, 5], skipHolidays: true }
const OPTS = { ...MWF, startDate: '2026-11-09', startTime: '20:00', endTime: '22:00', goal: '백엔드 개발자', planId: 9 }
const todo = (id, content, stage = '학습') => ({ id, content, stage })

describe('countStudyDays', () => {
  it('고른 요일만, 끝나는 날은 빼고 센다', () => {
    expect(countStudyDays('2026-11-09', '2026-11-16', MWF)).toBe(3) // 월·수·금
  })
  it('공휴일 제외를 켜면 공휴일은 안 센다', () => {
    const fridays = { weekdays: [5] }
    expect(countStudyDays('2026-12-21', '2027-01-02', { ...fridays, skipHolidays: true })).toBe(0)
    expect(countStudyDays('2026-12-21', '2027-01-02', { ...fridays, skipHolidays: false })).toBe(2)
  })
  it('기한이 시작일보다 앞이거나 요일이 없으면 0', () => {
    expect(countStudyDays('2026-11-09', '2026-11-09', MWF)).toBe(0)
    expect(countStudyDays('2026-11-09', '2026-12-01', { weekdays: [], skipHolidays: true })).toBe(0)
  })
})

describe('fitDurations', () => {
  it('다 들어가면 원래 기간 그대로', () => {
    expect(fitDurations([3, 2], 10)).toEqual([3, 2])
  })
  it('모자라면 비율대로 줄이고 남는 날 없이 꽉 채운다', () => {
    expect(fitDurations([4, 4], 4)).toEqual([2, 2])
    expect(fitDurations([5, 1], 4)).toEqual([3, 1])
  })
  it('최소 하루 때문에 넘치면 긴 것부터 줄인다', () => {
    expect(fitDurations([10, 1, 1], 3)).toEqual([1, 1, 1])
  })
  it('할 일이 공부일보다 많으면 null(하루에 여러 개)', () => {
    expect(fitDurations([3, 3], 1)).toBeNull()
  })
})

describe('buildStudySchedule', () => {
  it('비교분석에서 세운 계획은 일정 요약에 출처(label)를 그대로 쓴다', () => {
    const items = [{ name: 'Docker', kind: 'tech', deadline: null, todos: [todo(1, '(1일) 컨테이너 실습')] }]
    const plan = buildStudySchedule(items, { ...OPTS, label: '비교분석 · 회사 · 백엔드' })
    expect(plan.events[0].summary).toBe('학습 · 비교분석 · 회사 · 백엔드')
  })

  it('시험이 빠른 자격증부터 넣고 기한 없는 기술은 그 뒤에', () => {
    const items = [
      { name: 'Docker', kind: 'tech', deadline: null, todos: [todo(1, '(2일) 컨테이너 실습'), todo(2, '(1일) 이미지 만들기')] },
      { name: 'SQLD', kind: 'cert', deadline: '2026-11-16', todos: [todo(3, '(1일) 개념 정리', '개념 정리'), todo(4, '(1일) 기출 풀이')] },
    ]
    const plan = buildStudySchedule(items, OPTS)
    expect(plan.events.map((e) => [e.learning_todo_id, e.event_date])).toEqual([
      [3, '2026-11-09'],
      [4, '2026-11-11'],
      [1, '2026-11-13'],
      [1, '2026-11-16'],
      [2, '2026-11-18'],
    ])
    expect(plan.events[2]).toMatchObject({
      title: 'Docker: 컨테이너 실습 (1/2일차)',
      study_plan_id: 9,
      start_time: '20:00',
      end_time: '22:00',
    })
    expect(plan.events[0].summary).toBe('개념 정리 · 직무 준비 · 백엔드 개발자 · 시험 11/16')
    expect(plan).toMatchObject({ warnings: [], studyDays: 5, firstDate: '2026-11-09', lastDate: '2026-11-18' })
  })

  it('시험 전까지 공부일이 모자라면 기간을 줄여 시험 전날까지 끝낸다', () => {
    const items = [{ name: 'SQLD', kind: 'cert', deadline: '2026-11-12', todos: [todo(1, '(3일) 개념'), todo(2, '(3일) 기출')] }]
    const plan = buildStudySchedule(items, OPTS)
    expect(plan.events.map((e) => e.event_date)).toEqual(['2026-11-09', '2026-11-11'])
    expect(plan.warnings).toEqual([{ name: 'SQLD', type: 'compressed', needed: 6, available: 2 }])
  })

  it('할 일이 공부일보다 많으면 하루에 여러 개를 넣는다', () => {
    const items = [
      { name: 'SQLD', kind: 'cert', deadline: '2026-11-10', todos: [todo(1, '(1일) a'), todo(2, '(1일) b'), todo(3, '(1일) c')] },
    ]
    const plan = buildStudySchedule(items, OPTS)
    expect(plan.events.map((e) => e.event_date)).toEqual(['2026-11-09', '2026-11-09', '2026-11-09'])
    expect(plan.studyDays).toBe(1)
  })

  it('시험 전에 공부할 날이 아예 없으면 경고하고 이어서 넣는다', () => {
    const items = [{ name: 'SQLD', kind: 'cert', deadline: '2026-11-09', todos: [todo(1, '(2일) 개념')] }]
    const plan = buildStudySchedule(items, OPTS)
    expect(plan.warnings).toEqual([{ name: 'SQLD', type: 'late', needed: 2, available: 0 }])
    expect(plan.events.map((e) => e.event_date)).toEqual(['2026-11-09', '2026-11-11'])
  })

  it('요일을 하나도 안 고르면 빈 계획', () => {
    expect(buildStudySchedule([{ name: 'A', todos: [todo(1, 'x')] }], { ...OPTS, weekdays: [] }).events).toEqual([])
  })
})

describe('buildExamEvents — 사용자가 입력한 시험 일정', () => {
  const exam = { regStart: '2027-01-12', regEnd: '2027-01-15', examDate: '2027-02-06', resultDate: '2027-03-11' }

  it('입력한 원서접수 시작/마감, 시험, 합격 발표를 일정으로', () => {
    const events = buildExamEvents('정보처리기사', exam, 9)
    expect(events.map((e) => [e.event_date, e.title])).toEqual([
      ['2027-01-12', '📝 정보처리기사 원서접수 시작'],
      ['2027-01-15', '📝 정보처리기사 원서접수 마감'],
      ['2027-02-06', '✏️ 정보처리기사 시험'],
      ['2027-03-11', '📢 정보처리기사 합격 발표'],
    ])
    expect(events[0].summary).toBe('접수 1/12~1/15 · 직접 입력한 일정 · 시각은 시행 기관 공지에서 확인')
    expect(events.every((e) => e.study_plan_id === 9 && !('learning_todo_id' in e) && e.start_time === '09:00')).toBe(true)
  })

  it('비운 칸은 일정을 안 만들고, 접수 하루짜리는 한 번만', () => {
    expect(buildExamEvents('SQLD', { examDate: '2027-03-01' }, 9).map((e) => e.title)).toEqual(['✏️ SQLD 시험'])
    expect(buildExamEvents('SQLD', { regStart: '2027-01-05', regEnd: '2027-01-05' }, 9).map((e) => e.title)).toEqual([
      '📝 SQLD 원서접수 시작',
    ])
    expect(buildExamEvents('TOEIC', {}, 9)).toEqual([])
  })

  it('공부를 끝내야 하는 날 = 입력한 시험일', () => {
    expect(examDeadline(exam)).toBe('2027-02-06')
    expect(examDeadline({ regStart: '2027-01-12' })).toBeNull()
    expect(examDeadline(undefined)).toBeNull()
  })
})

describe('examDateProblem — 입력한 날짜 순서 확인', () => {
  const start = '2026-11-09'
  it('순서가 맞거나 다 비우면 문제없음', () => {
    expect(examDateProblem('A', { regStart: '2026-11-01', regEnd: '2026-11-05', examDate: '2026-12-01', resultDate: '2026-12-20' }, start)).toBeNull()
    expect(examDateProblem('A', {}, start)).toBeNull()
  })
  it('잘못된 순서를 알려준다', () => {
    expect(examDateProblem('A', { regStart: '2026-11-05', regEnd: '2026-11-01' }, start)).toContain('마감일이 시작일보다 앞')
    expect(examDateProblem('A', { examDate: '2026-11-09' }, start)).toContain('시험일이 공부 시작일보다 앞')
    expect(examDateProblem('A', { regEnd: '2026-12-05', examDate: '2026-12-01' }, start)).toContain('원서접수가 시험일보다 늦어요')
    expect(examDateProblem('A', { examDate: '2026-12-01', resultDate: '2026-11-30' }, start)).toContain('합격 발표일이 시험일보다 앞')
    expect(examDateProblem('A', { resultDate: '2026-12-20' }, start)).toContain('시험일도 입력')
  })
})

describe('weekdaysLabel', () => {
  it('요일 표시', () => {
    expect(weekdaysLabel([1, 2, 3, 4, 5])).toBe('평일')
    expect(weekdaysLabel([0, 1, 2, 3, 4, 5, 6])).toBe('매일')
    expect(weekdaysLabel([0, 3, 1])).toBe('월·수·일')
  })
})
