import { useState } from 'react'
import './CalendarTasks.css'

// 캘린더 "할 일"(calendar_task, 2026-11-04) 한 줄 + 빠른 추가 칸 — 캘린더(날짜 상세·하루 보기)와 체크리스트 화면이 같이 쓴다.

function shortDate(key) {
  const [, m, d] = key.split('-').map(Number)
  return `${m}/${d}`
}

export function TaskItem({ task, onToggle, onDelete, overdue = false }) {
  const [busy, setBusy] = useState(false)
  const remove = async () => {
    if (!window.confirm(`"${task.title}" 할 일을 삭제할까요?`)) return
    setBusy(true)
    try {
      await onDelete(task)
    } finally {
      setBusy(false)
    }
  }
  const meta = [overdue && `${shortDate(task.date)} · 지남`, task.time].filter(Boolean).join(' · ')

  return (
    <li className={`task-item${task.done ? ' done' : ''}${overdue ? ' overdue' : ''}`}>
      <input type="checkbox" checked={task.done} onChange={() => onToggle(task)} aria-label={`${task.title} 완료`} />
      <div className="task-item-body">
        <p className="task-item-title">{task.title}</p>
        {meta && <p className="task-item-meta">{meta}</p>}
        {task.details && <p className="task-item-details">{task.details}</p>}
      </div>
      {onDelete && (
        <button
          type="button"
          className="task-item-delete"
          onClick={remove}
          disabled={busy}
          aria-label={`${task.title} 할 일 삭제`}
          title="삭제"
        >
          ×
        </button>
      )}
    </li>
  )
}

// 제목만 적고 Enter — 시간·메모가 필요하면 하루 보기의 "+ 할 일"에서
export function TaskQuickAdd({ onAdd, placeholder = '할 일 추가 (Enter)' }) {
  const [title, setTitle] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    if (!title.trim() || saving) return
    setSaving(true)
    setError('')
    try {
      await onAdd(title)
      setTitle('')
    } catch (err) {
      setError(`저장 실패: ${err.message}`)
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="task-quick-add" onSubmit={submit}>
      <span className="task-quick-add-icon" aria-hidden="true">
        +
      </span>
      <input
        type="text"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        placeholder={placeholder}
        maxLength={60}
        disabled={saving}
        aria-label="새 할 일"
      />
      {title.trim() && (
        <button type="submit" disabled={saving}>
          {saving ? '...' : '추가'}
        </button>
      )}
      {error && <p className="task-quick-add-error">{error}</p>}
    </form>
  )
}
