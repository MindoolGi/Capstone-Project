import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'

// 저장된 테마를 첫 렌더 전에 적용 (로그인 화면부터 반영)
document.documentElement.dataset.theme = localStorage.getItem('theme') || 'light'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)
