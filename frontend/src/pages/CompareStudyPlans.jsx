import { useEffect, useRef, useState } from 'react'
import { StudySetup } from './ChatStudyWidgets.jsx'
import { shortDate, weekdaysLabel } from '../studySchedule.js'
import './CompareStudyPlans.css'

// 비교분석의 기술별 공부 계획(2026-11-04) 화면 조각 — 데이터는 jobStudyPlans.js.
//   StudyPlanSetupModal: 부족한 기술을 눌렀을 때 뜨는 "공부 계획 세우기" 창(챗봇 직무 준비와 같은 입력 칸)
//   JobStudyPlanList:    "공부계획" 버튼으로 여는 목록 — 계획 설명, 단계별 할 일 + 할 일 설명 + 캘린더 날짜, 체크/다시 세우기/삭제

const range = (first, last) => (first ? (last && last !== first ? `${shortDate(first)}~${shortDate(last)}` : shortDate(first)) : '')

export function StudyPlanSetupModal({ techName, replacing, busy, error, onSubmit, onClose }) {
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape' && !busy) onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [busy, onClose])

  return (
    <div className="study-plan-modal-backdrop" onClick={() => !busy && onClose()}>
      <div
        className="study-plan-modal"
        role="dialog"
        aria-modal="true"
        aria-label={`${techName} 공부 계획 세우기`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="study-plan-modal-head">
          <h3>📘 {techName} 공부 계획 세우기</h3>
          <button type="button" className="study-plan-modal-close" onClick={onClose} disabled={busy} aria-label="닫기">
            ×
          </button>
        </div>
        <p className="study-plan-modal-hint">
          공부할 요일·시간을 정하면 이 공고의 업무에 맞춰 단계별 할 일을 만들고 캘린더에 넣어요.
          {replacing && ' 이미 세운 계획이 있어서, 새로 만들면 예전 계획과 캘린더 일정은 교체돼요.'}
        </p>
        <StudySetup widget={{ items: [{ kind: 'tech', name: techName }] }} disabled={busy} onSubmit={onSubmit} />
        {error && <p className="study-plan-error">{error}</p>}
      </div>
    </div>
  )
}

// 안 끝난 할 일이 있는 첫 단계(전부 끝났으면 마지막 단계)
const firstOpenStage = (stages) => {
  const i = stages.findIndex((s) => s.todos.some((t) => !t.done))
  return i >= 0 ? i : stages.length - 1
}

// 단계 하나 — 제목을 누르면 접고 펼친다. 접혀 있어도 "2/5"처럼 진행은 보인다.
function StageSection({ title, done, total, initiallyOpen, children }) {
  const [open, setOpen] = useState(initiallyOpen)
  return (
    <section className="study-plan-stage">
      <button type="button" className="study-plan-stage-toggle" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
        <span>
          {open ? '▾' : '▸'} {title}
        </span>
        <span className="study-plan-stage-count">
          {done}/{total}
        </span>
      </button>
      {open && <ul>{children}</ul>}
    </section>
  )
}

export function JobStudyPlanList({ plans, error, focusName, onToggleTodo, onReplan, onDelete, onGoCalendar, onOpenLesson }) {
  const focusRef = useRef(null)
  useEffect(() => {
    focusRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [focusName, plans === null])

  if (error) return <p className="roadmap-error">{error}</p>
  if (plans === null) return <p className="roadmap-empty">불러오는 중...</p>
  if (plans.length === 0) {
    return (
      <p className="roadmap-empty">
        아직 세운 공부 계획이 없어요. 비교분석의 "이러한 학습을 추천해요"에서 기술 옆 "공부 계획 세우기"를 눌러보세요.
      </p>
    )
  }

  return (
    <div className="study-plan-list">
      {plans.map((plan) => {
        const pct = plan.total > 0 ? Math.round((plan.done / plan.total) * 100) : 0
        return (
          <article
            key={plan.id}
            className={`study-plan-card${plan.complete ? ' complete' : ''}`}
            ref={plan.name === focusName ? focusRef : undefined}
          >
            <header className="study-plan-card-head">
              <h3>{plan.name}</h3>
              <span className="study-plan-status">{plan.complete ? '✅ 학습 완료' : `${plan.done}/${plan.total} 완료`}</span>
            </header>
            <p className="study-plan-meta">
              {plan.firstDate
                ? `📅 ${range(plan.firstDate, plan.lastDate)} · ${weekdaysLabel(plan.weekdays)}${plan.time ? ` ${plan.time}` : ''}`
                : '캘린더에 들어간 일정이 없어요'}
            </p>
            <div className="roadmap-progress-track">
              <div className="roadmap-progress-fill" style={{ width: `${pct}%` }} />
            </div>
            {plan.overview && <p className="study-plan-overview">{plan.overview}</p>}

            {plan.stages.map((stage, i) => (
              <StageSection
                key={`${stage.stage}-${i}`}
                title={`${i + 1}단계 · ${stage.stage}`}
                done={stage.todos.filter((t) => t.done).length}
                total={stage.todos.length}
                // 처음엔 아직 안 끝난 첫 단계만 펼친다 — 할 일을 하루 분량으로 나누면서(2026-11-07) 20개 넘게 늘어나서
                initiallyOpen={i === firstOpenStage(plan.stages)}
              >
                  {stage.todos.map((todo) => (
                    <li key={todo.id} className={todo.done ? 'done' : undefined}>
                      <label>
                        <input type="checkbox" checked={todo.done} onChange={() => onToggleTodo(todo)} />
                        <span className="study-plan-todo">{todo.content}</span>
                        {todo.firstDate && <span className="study-plan-todo-date">{range(todo.firstDate, todo.lastDate)}</span>}
                      </label>
                      {todo.detail && <p className="study-plan-todo-detail">{todo.detail}</p>}
                      {onOpenLesson && (
                        <button type="button" className="lesson-open-link" onClick={() => onOpenLesson(todo.id)}>
                          📖 수업 노트 보기
                        </button>
                      )}
                    </li>
                  ))}
              </StageSection>
            ))}

            <div className="study-plan-actions">
              <button type="button" onClick={onGoCalendar}>
                📅 캘린더 보기
              </button>
              <button type="button" onClick={() => onReplan(plan.name)}>
                다시 세우기
              </button>
              <button type="button" className="roadmap-delete" onClick={() => onDelete(plan)}>
                계획 삭제
              </button>
            </div>
          </article>
        )
      })}
    </div>
  )
}
