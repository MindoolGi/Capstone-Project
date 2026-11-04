import { getHoliday } from './data/koreanHolidays.js'
import { fromDateKey, parseDuration, toDateKey } from './learningSchedule.js'

// 챗봇 "직무 준비" 공부 계획 → 캘린더 일정 배치 (2026-11-04). 서버(chat.py)가 만든 할 일을 사용자가 고른 요일·시간에
// 차례로 넣는다. 자격증은 시험일 전에 끝나야 해서 시험이 빠른 항목부터 넣고, 공부일이 모자라면 기간을 줄여 시험 전날까지
// 꽉 채운다(그래도 모자라면 하루에 할 일 여러 개). 시험 접수·시험일·합격 발표도 일정으로 만든다.
// 화면과 분리한 순수 함수라 studySchedule.test.js로 검사한다.

export const WEEKDAY_LABELS = ['일', '월', '화', '수', '목', '금', '토']
const EXAM_TIME = '09:00' // 접수·시험 일정은 시각 정보가 없어서 아침에 표시만(정확한 시각은 시행 기관 공지)

function isAllowed(date, weekdays, skipHolidays) {
  return weekdays.includes(date.getDay()) && !(skipHolidays && getHoliday(toDateKey(date)))
}

// startKey부터 공부하는 날을 차례로 꺼내는 커서. peek로 미리 보고, take로 쓴다.
function dayCursor(startKey, weekdays, skipHolidays) {
  const buffer = []
  const date = fromDateKey(startKey)
  let pos = 0
  const at = (i) => {
    while (buffer.length <= i) {
      while (!isAllowed(date, weekdays, skipHolidays)) date.setDate(date.getDate() + 1)
      buffer.push(toDateKey(date))
      date.setDate(date.getDate() + 1)
    }
    return buffer[i]
  }
  return {
    // endKey(그날 제외) 전까지 남은 공부일 수
    countBefore(endKey) {
      let n = 0
      while (at(pos + n) < endKey) n++
      return n
    },
    take(n) {
      const days = Array.from({ length: n }, (_, i) => at(pos + i))
      pos += n
      return days
    },
  }
}

// 오늘(startKey)부터 endKey 전날까지 공부하는 날 수 — 서버가 "시험까지 공부할 수 있는 날"을 알고 계획 분량을 맞추게.
export function countStudyDays(startKey, endKey, { weekdays, skipHolidays }) {
  if (!weekdays?.length || !endKey || endKey <= startKey) return 0
  return dayCursor(startKey, weekdays, skipHolidays).countBefore(endKey)
}

// 할 일마다 며칠씩 쓸지 — 다 들어가면 원래 기간, 모자라면 비율대로 줄이되 최소 하루. 할 일이 공부일보다 많으면 null(하루에 여러 개).
export function fitDurations(spans, available) {
  const needed = spans.reduce((a, b) => a + b, 0)
  if (needed <= available) return spans
  if (available < spans.length) return null
  const scaled = spans.map((d) => Math.max(1, Math.floor((d * available) / needed)))
  let extra = available - scaled.reduce((a, b) => a + b, 0)
  const order = spans.map((d, i) => [d, i]).sort((a, b) => b[0] - a[0] || a[1] - b[1]).map(([, i]) => i)
  // "최소 하루" 때문에 넘치면 가장 긴 것부터 하루씩 뺀다 (예: [10,1,1]을 3일에 → 처음엔 2+1+1)
  while (extra < 0) {
    const i = order.find((j) => scaled[j] > 1)
    scaled[i] -= 1
    extra += 1
  }
  // 남는 날은 원래 길었던 할 일부터 하루씩 돌려준다
  for (let k = 0; extra > 0; k = (k + 1) % order.length) {
    if (scaled[order[k]] < spans[order[k]]) {
      scaled[order[k]] += 1
      extra -= 1
    }
  }
  return scaled
}

/**
 * items: [{ name, kind: 'tech'|'cert', deadline: 'YYYY-MM-DD'|null, todos: [{ id, content, stage }] }] — 고른 순서대로
 * 옵션: { startDate, weekdays: [0~6], skipHolidays, startTime, endTime, goal, planId, label }
 *   label: 일정 요약에 붙는 출처(기본 "직무 준비 · goal", 비교분석에서 세운 계획은 "비교분석 · 회사 · 공고")
 * 반환: { events: calendar_event 행들(user_id 제외), warnings: [{ name, type: 'compressed'|'late', needed, available }],
 *        studyDays: 공부하는 날 수, firstDate, lastDate }
 *   compressed = 시험 전까지 공부일이 모자라 기간을 줄였거나 하루에 여러 개를 넣음, late = 시험 전에 공부할 날이 아예 없음
 */
export function buildStudySchedule(items, { startDate, weekdays, skipHolidays, startTime, endTime, goal, planId, label }) {
  const source = label ?? `직무 준비 · ${goal}`
  if (!weekdays?.length) return { events: [], warnings: [], studyDays: 0, firstDate: null, lastDate: null }
  const cursor = dayCursor(startDate, weekdays, skipHolidays)
  // 시험이 빠른 항목부터(기한 없는 기술은 뒤로), 같으면 고른 순서
  const ordered = items
    .map((item, i) => ({ item, i }))
    .sort((a, b) => (a.item.deadline ?? '9999').localeCompare(b.item.deadline ?? '9999') || a.i - b.i)
    .map(({ item }) => item)

  const events = []
  const warnings = []
  for (const item of ordered) {
    const parsed = item.todos.map((t) => ({ todo: t, ...parseDuration(t.content) }))
    if (parsed.length === 0) continue
    const spans = parsed.map((p) => p.days)
    const needed = spans.reduce((a, b) => a + b, 0)
    let dayLists // 할 일마다 공부하는 날짜 목록

    const available = item.deadline ? cursor.countBefore(item.deadline) : Infinity
    if (available === 0) {
      warnings.push({ name: item.name, type: 'late', needed, available: 0 })
      dayLists = spans.map((d) => cursor.take(d))
    } else if (needed <= available) {
      dayLists = spans.map((d) => cursor.take(d))
    } else {
      warnings.push({ name: item.name, type: 'compressed', needed, available })
      const fitted = fitDurations(spans, available)
      if (fitted) dayLists = fitted.map((d) => cursor.take(d))
      else {
        // 할 일이 공부일보다 많음 — 공부일에 고르게 나눠 담는다
        const days = cursor.take(available)
        dayLists = parsed.map((_, j) => [days[Math.floor((j * available) / parsed.length)]])
      }
    }

    parsed.forEach((p, j) => {
      const days = dayLists[j]
      days.forEach((date, k) => {
        events.push({
          learning_todo_id: p.todo.id,
          study_plan_id: planId ?? null,
          event_date: date,
          start_time: startTime,
          end_time: endTime || null,
          title: `${item.name}: ${p.text}${days.length > 1 ? ` (${k + 1}/${days.length}일차)` : ''}`.slice(0, 120),
          summary: [p.todo.stage, source, item.deadline ? `시험 ${shortDate(item.deadline)}` : null]
            .filter(Boolean)
            .join(' · '),
        })
      })
    })
  }

  const dates = [...new Set(events.map((e) => e.event_date))].sort()
  return { events, warnings, studyDays: dates.length, firstDate: dates[0] ?? null, lastDate: dates.at(-1) ?? null }
}

export function shortDate(key) {
  const d = fromDateKey(key)
  return `${d.getMonth() + 1}/${d.getDate()}`
}

function range(start, end) {
  return end && end !== start ? `${shortDate(start)}~${shortDate(end)}` : shortDate(start)
}

// 사용자가 시행 기관 공지를 보고 입력하는 자격증 시험 일정(2026-11-04 사용자 결정) — 전부 선택, 'YYYY-MM-DD' 또는 ''
export const EMPTY_EXAM = { regStart: '', regEnd: '', examDate: '', resultDate: '' }

/**
 * 자격증 시험 관련 일정 — 입력한 원서접수 시작/마감, 시험, 합격 발표.
 * 반환: calendar_event 행들(user_id 제외, learning_todo_id 없음 — 할 일이 아니라 체크박스 없이 표시)
 */
export function buildExamEvents(certName, exam, planId) {
  const event = (date, title, summary) => ({
    study_plan_id: planId ?? null,
    event_date: date,
    start_time: EXAM_TIME,
    end_time: null,
    title: title.slice(0, 120),
    summary,
  })
  const { regStart, regEnd, examDate, resultDate } = { ...EMPTY_EXAM, ...exam }
  const note = '직접 입력한 일정 · 시각은 시행 기관 공지에서 확인'
  const reg = regStart || regEnd ? `접수 ${range(regStart || regEnd, regEnd)} · ` : ''
  const events = []
  if (regStart) events.push(event(regStart, `📝 ${certName} 원서접수 시작`, reg + note))
  if (regEnd && regEnd !== regStart) events.push(event(regEnd, `📝 ${certName} 원서접수 마감`, reg + note))
  if (examDate) events.push(event(examDate, `✏️ ${certName} 시험`, note))
  if (resultDate) events.push(event(resultDate, `📢 ${certName} 합격 발표`, note))
  return events
}

// 자격증 하나의 "공부를 끝내야 하는 날" = 입력한 시험일(없으면 기한 없이 공부만)
export function examDeadline(exam) {
  return exam?.examDate || null
}

// 입력한 시험 일정의 순서 확인 — 문제가 있으면 안내 문구, 없으면 null
export function examDateProblem(certName, exam, startDate) {
  const { regStart, regEnd, examDate, resultDate } = { ...EMPTY_EXAM, ...exam }
  if (regStart && regEnd && regEnd < regStart) return `${certName} 원서접수 마감일이 시작일보다 앞이에요.`
  if (examDate && examDate <= startDate) return `${certName} 시험일이 공부 시작일보다 앞이에요. 시작일을 앞당기거나 시험일을 확인해 주세요.`
  if (examDate && (regStart || regEnd) && (regEnd || regStart) > examDate) return `${certName} 원서접수가 시험일보다 늦어요.`
  if (examDate && resultDate && resultDate < examDate) return `${certName} 합격 발표일이 시험일보다 앞이에요.`
  if (!examDate && resultDate) return `${certName} 합격 발표일을 넣으려면 시험일도 입력해 주세요.`
  return null
}

export function weekdaysLabel(weekdays) {
  const set = new Set(weekdays)
  if ([1, 2, 3, 4, 5].every((d) => set.has(d)) && set.size === 5) return '평일'
  if (set.size === 7) return '매일'
  return [1, 2, 3, 4, 5, 6, 0].filter((d) => set.has(d)).map((d) => WEEKDAY_LABELS[d]).join('·')
}
