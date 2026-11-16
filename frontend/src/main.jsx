import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'
import './accents.css' // 상단 일자 바 등 디자인 포인트(2026-11-12) — 되돌리려면 이 줄만 지우면 됨

// 저장된 테마를 첫 렌더 전에 적용 (로그인 화면부터 반영)
document.documentElement.dataset.theme = localStorage.getItem('theme') || 'light'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)
