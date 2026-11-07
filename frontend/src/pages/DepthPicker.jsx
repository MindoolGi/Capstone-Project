import './ChatStudyWidgets.css'

// 학습 계획의 목표 깊이(2026-11-07) — 서버(chat.py·roadmap.py의 LEARNING_DEPTHS)와 같은 값.
// 계획이 어디까지 가는지(입문·과제·실무)를 밝히지 않아 "이걸로 다 배운다"처럼 보였던 문제(사람 채점 피드백) 때문에 고르게 한다.
export const DEPTH_OPTIONS = [
  { value: 'basic', label: '맛보기', note: '핵심 개념과 작은 실습까지 — 면접에서 설명할 수 있는 정도' },
  { value: 'project', label: '과제 완성', note: '공고를 본뜬 작은 과제 하나를 직접 완성' },
  { value: 'job', label: '실무 대비', note: '과제 뒤에 테스트·오류 처리·성능·배포까지 — 기간이 길어져요' },
]
export const DEFAULT_DEPTH = 'project'

export default function DepthPicker({ value, onChange, disabled, label = '목표 깊이' }) {
  const current = DEPTH_OPTIONS.find((o) => o.value === value) ?? DEPTH_OPTIONS[1]
  return (
    <div className="study-field depth-picker">
      <span className="study-option-label">{label}</span>
      <div className="study-chips">
        {DEPTH_OPTIONS.map((o) => (
          <button
            key={o.value}
            type="button"
            className={o.value === current.value ? 'study-chip on' : 'study-chip'}
            aria-pressed={o.value === current.value}
            disabled={disabled}
            onClick={() => onChange(o.value)}
          >
            {o.label}
          </button>
        ))}
      </div>
      <p className="study-widget-note">{current.note}</p>
    </div>
  )
}
