import { useState } from 'react'
import mainBackground from '../assets/main.png'
import './Start.css'

// 시작 화면과 로그인 화면이 같이 쓰는 배경. App.jsx가 두 화면 바깥(같은 자리)에 한 번만
// 그려서 화면이 바뀌어도 이 요소는 그대로 유지된다 — 화면마다 배경을 따로 그리면 전환 순간
// 배경이 다시 그려지면서 깜빡인다.
export function IntroBackdrop() {
  return <div className="intro-backdrop" style={{ backgroundImage: `url(${mainBackground})` }} />
}

// 로그인 전 첫 화면. "지금 시작하기"를 누르면 내용이 페이드아웃된 뒤 로그인 화면으로 넘어간다.
export default function Start({ onStart }) {
  const [leaving, setLeaving] = useState(false)

  return (
    <div className="start-page">
      <div
        className={`start-content${leaving ? ' leaving' : ''}`}
        onAnimationEnd={(e) => {
          // 제목 등장 애니메이션의 animationend도 여기로 올라오므로 퇴장 애니메이션만 본다
          if (e.animationName === 'start-leave') onStart()
        }}
      >
        <div className="start-heading">
          <h1 className="start-title">Future Drive</h1>
          <p className="start-subtitle">당신의 가치를 한 단계 더 올려드립니다.</p>
        </div>
        <button type="button" className="start-button" onClick={() => setLeaving(true)} disabled={leaving}>
          지금 시작하기
        </button>
      </div>
    </div>
  )
}
