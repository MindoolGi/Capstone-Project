import { useEffect, useState } from 'react'
import { AI_QUOTA_EXCEEDED, retryText } from '../aiQuota.js'
import './AiQuotaModal.css'

// Gemini 사용량 한도를 다 쓰면 뜨는 팝업(2026-11-03). 챗봇·비교분석·추천학습·PDF 분석 어디서 걸려도
// aiQuota.js의 이벤트로 여기 하나에 모인다. 무료 키는 서비스 전체가 같이 써서 한 사람이 다 쓰면 모두에게 뜬다.
export default function AiQuotaModal() {
  const [quota, setQuota] = useState(null)
  const [now, setNow] = useState(() => new Date())

  useEffect(() => {
    const open = (e) => {
      setQuota(e.detail)
      setNow(new Date())
    }
    window.addEventListener(AI_QUOTA_EXCEEDED, open)
    return () => window.removeEventListener(AI_QUOTA_EXCEEDED, open)
  }, [])

  // 분당 한도는 1분 안팎이라 남은 시간을 1초마다 줄여서 보여준다
  useEffect(() => {
    if (quota?.kind !== 'minute') return
    const timer = setInterval(() => setNow(new Date()), 1000)
    return () => clearInterval(timer)
  }, [quota])

  if (!quota) return null
  const daily = quota.kind === 'daily'
  const ready = !daily && new Date(quota.retryAt) <= now
  const close = () => setQuota(null)

  return (
    <div className="ai-quota-backdrop" onClick={close}>
      <div
        className="ai-quota-modal"
        role="alertdialog"
        aria-modal="true"
        aria-label="AI 사용량 한도"
        onClick={(e) => e.stopPropagation()}
      >
        <h3>⏳ {daily ? '오늘 AI 사용량을 다 썼어요' : 'AI 요청이 몰려서 잠깐 쉬어야 해요'}</h3>
        <p className="ai-quota-when">
          {ready ? '이제 다시 시도할 수 있어요.' : `${retryText(quota, now)}${daily ? ' 이후에' : '에'} 다시 시도해 주세요.`}
        </p>
        {daily && (
          <p className="ai-quota-note">이력서·경력 수정, 캘린더, 체크리스트처럼 AI를 쓰지 않는 기능은 그대로 쓸 수 있어요.</p>
        )}
        <div className="ai-quota-actions">
          <button type="button" onClick={close}>
            확인
          </button>
        </div>
      </div>
    </div>
  )
}
