// Gemini 사용량 한도(429)를 다 썼을 때의 공통 처리(2026-11-03). 서버(chat/roadmap/parse-pdf.py)가 응답에
// quota={kind: 'daily'|'minute', retryAt: ISO 시각}을 실어 보내면, 어느 화면에서 불렀든 이 이벤트로
// AiQuotaModal(Dashboard에 하나만 띄움)에 알려서 "언제 다시 쓸 수 있는지" 팝업을 띄운다.
export const AI_QUOTA_EXCEEDED = 'ai-quota-exceeded'

export function reportQuota(quota) {
  if (!quota?.kind || !quota?.retryAt || typeof window === 'undefined') return
  window.dispatchEvent(new CustomEvent(AI_QUOTA_EXCEEDED, { detail: quota }))
}

// 다시 쓸 수 있는 시각을 읽기 쉬운 말로 — 분당 한도면 "약 40초 뒤", 하루 한도면 "오늘 오후 5시"
export function retryText(quota, now = new Date()) {
  const at = new Date(quota.retryAt)
  if (quota.kind === 'minute') {
    const seconds = Math.max(1, Math.ceil((at - now) / 1000))
    return seconds < 60 ? `약 ${seconds}초 뒤` : `약 ${Math.ceil(seconds / 60)}분 뒤`
  }
  const tomorrow = new Date(now)
  tomorrow.setDate(now.getDate() + 1)
  const day =
    at.toDateString() === now.toDateString()
      ? '오늘'
      : at.toDateString() === tomorrow.toDateString()
        ? '내일'
        : `${at.getMonth() + 1}월 ${at.getDate()}일`
  const hour = at.getHours()
  const minutes = at.getMinutes() ? ` ${at.getMinutes()}분` : ''
  return `${day} ${hour < 12 ? '오전' : '오후'} ${hour % 12 || 12}시${minutes}`
}
