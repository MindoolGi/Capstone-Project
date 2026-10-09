import './ChatbotButton.css'

// 어느 화면에 있든 오른쪽 아래에 떠 있는 AI 챗봇 호출 버튼.
// 아직 챗봇 창(패널)은 없어서 onClick은 부모가 넘겨줄 때만 동작한다.
export default function ChatbotButton({ onClick }) {
  return (
    <button type="button" className="chatbot-fab" onClick={onClick} aria-label="AI 챗봇 열기" title="AI 챗봇">
      <ChatIcon />
    </button>
  )
}

function ChatIcon() {
  return (
    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M20 12a8 8 0 0 1-11.6 7.1L4 20l1-4.1A8 8 0 1 1 20 12Z"
        stroke="currentColor"
        strokeWidth="1.9"
        strokeLinejoin="round"
      />
      <circle cx="8.5" cy="12" r="1.1" fill="currentColor" />
      <circle cx="12" cy="12" r="1.1" fill="currentColor" />
      <circle cx="15.5" cy="12" r="1.1" fill="currentColor" />
    </svg>
  )
}
