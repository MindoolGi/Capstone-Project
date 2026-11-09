import { useState } from 'react'
import { supabase } from '../supabaseClient'
import { springFetch } from '../springApi.js'
import './MyPage.css' // 창 모양(.avatar-modal-*)은 마이페이지 창들과 같이 쓴다

// 회원 탈퇴 확인 창(2026-11-08) — 사이드바 로그아웃 아래 "회원 탈퇴"에서 연다.
// 비밀번호를 다시 받아 서버(core.py DELETE /api/core/user/me)가 확인한 뒤 계정째 지운다(개인 데이터는 FK cascade).
export default function WithdrawModal({ onClose }) {
  const [password, setPassword] = useState('')
  const [agree, setAgree] = useState(false)
  const [withdrawing, setWithdrawing] = useState(false)
  const [error, setError] = useState('')

  const close = () => {
    if (!withdrawing) onClose()
  }

  const handleWithdraw = async () => {
    setWithdrawing(true)
    setError('')
    try {
      await springFetch('/user/me', { method: 'DELETE', body: { password } })
    } catch (e) {
      setError(e.message)
      setWithdrawing(false)
      return
    }
    // 계정이 지워져 서버 세션도 이미 무효 — 브라우저에 남은 로그인만 지우면 App.jsx가 첫 화면으로 보낸다
    await supabase.auth.signOut({ scope: 'local' })
  }

  return (
    <div className="avatar-modal-backdrop" onClick={close}>
      <div className="avatar-modal" onClick={(e) => e.stopPropagation()}>
        <h3 className="avatar-modal-title">회원 탈퇴</h3>
        <p className="withdraw-warning">
          탈퇴하면 프로필·이력서·경력·목표기업 분석·추천학습·공부 계획·캘린더·채팅 기록이 모두 지워지고 되돌릴 수 없어요.
        </p>
        <div className="name-modal-fields">
          <label className="name-field">
            <span>비밀번호</span>
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              disabled={withdrawing}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
        </div>
        <label className="withdraw-agree">
          <input type="checkbox" checked={agree} disabled={withdrawing} onChange={(e) => setAgree(e.target.checked)} />
          모든 데이터가 지워지는 것을 확인했어요
        </label>
        {error && <p className="field-error">{error}</p>}

        <div className="avatar-modal-actions">
          <button type="button" onClick={close} disabled={withdrawing}>
            취소
          </button>
          <button
            type="button"
            className="primary withdraw-confirm"
            onClick={handleWithdraw}
            disabled={!password || !agree || withdrawing}
          >
            {withdrawing ? '탈퇴 처리 중...' : '탈퇴하기'}
          </button>
        </div>
      </div>
    </div>
  )
}
