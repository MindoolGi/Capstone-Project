import { useEffect, useState } from 'react'
import { supabase } from '../supabaseClient'
import { ResumeIcon } from '../components/icons.jsx'
import './ResumeList.css'

export default function ResumeList({ profile, onOpen, onBack }) {
  const [resumes, setResumes] = useState(null) // null = 로딩 중
  const [creating, setCreating] = useState(false)
  const [newTitle, setNewTitle] = useState('')
  const [error, setError] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [editTitle, setEditTitle] = useState('')
  const [renaming, setRenaming] = useState(false)

  const load = async () => {
    const { data, error: queryError } = await supabase
      .from('resume')
      .select('id, title')
      .eq('user_id', profile.id)
      .order('id', { ascending: true })

    if (queryError) {
      setError(queryError.message)
      return
    }
    setResumes(data ?? [])
  }

  useEffect(() => {
    if (profile?.id) load()
  }, [profile?.id])

  const handleCreate = async () => {
    const title = newTitle.trim()
    if (!title) return

    const { data, error: insertError } = await supabase
      .from('resume')
      .insert({ user_id: profile.id, title })
      .select('id')
      .single()

    if (insertError) {
      setError(`생성 실패: ${insertError.message}`)
      return
    }

    setNewTitle('')
    setCreating(false)
    onOpen(data.id) // 만들자마자 바로 편집 화면으로
  }

  const startRename = (r) => {
    setEditingId(r.id)
    setEditTitle(r.title)
    setError('')
  }

  const cancelRename = () => {
    setEditingId(null)
    setEditTitle('')
  }

  const saveRename = async (id) => {
    const title = editTitle.trim()
    if (!title) return

    setRenaming(true)
    const { error: updateError } = await supabase.from('resume').update({ title }).eq('id', id)
    setRenaming(false)

    if (updateError) {
      setError(`이름 변경 실패: ${updateError.message}`)
      return
    }

    setResumes((prev) => prev.map((r) => (r.id === id ? { ...r, title } : r)))
    setEditingId(null)
    setEditTitle('')
  }

  const handleDelete = async (id, title) => {
    if (!window.confirm(`"${title}" 이력서를 삭제할까요? (프로젝트/기술/자격증 자체는 안 지워지고, 이 이력서에서만 빠져요)`)) return

    const { error: deleteError } = await supabase.from('resume').delete().eq('id', id)
    if (deleteError) {
      setError(`삭제 실패: ${deleteError.message}`)
      return
    }
    setResumes((prev) => prev.filter((r) => r.id !== id))
  }

  if (resumes === null) {
    return (
      <div className="resume-list">
        <p className="resume-list-loading">불러오는 중...</p>
      </div>
    )
  }

  return (
    <div className="resume-list">
      <div className="resume-list-head">
        <h3 className="resume-list-title">이력서 목록</h3>
        <button type="button" className="resume-button" onClick={onBack}>
          뒤로
        </button>
      </div>
      <p className="resume-list-subtitle">
        여러 개 만들어서 회사마다 다르게 관리할 수 있어요. 프로젝트/기술/자격증은 전체 스펙 풀에서
        공유되고, 이력서마다 어떤 걸 포함할지만 고르는 방식이에요.
      </p>

      {error && <p className="resume-list-error">{error}</p>}

      {resumes.length === 0 && !creating && (
        <p className="resume-list-empty">아직 이력서가 없어요. 새로 만들어보세요.</p>
      )}

      <ul className="resume-list-items">
        {resumes.map((r) => (
          <li key={r.id} className="resume-list-row">
            <ResumeIcon />
            {editingId === r.id ? (
              <div className="resume-list-edit">
                <input
                  type="text"
                  className="resume-input"
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  autoFocus
                />
                <button type="button" className="resume-button" onClick={cancelRename} disabled={renaming}>
                  취소
                </button>
                <button
                  type="button"
                  className="resume-button primary"
                  onClick={() => saveRename(r.id)}
                  disabled={!editTitle.trim() || renaming}
                >
                  저장
                </button>
              </div>
            ) : (
              <>
                <button type="button" className="resume-list-body" onClick={() => onOpen(r.id)}>
                  <span className="resume-list-label">{r.title}</span>
                  <span className="resume-list-value">수정하기 →</span>
                </button>
                <button
                  type="button"
                  className="resume-list-rename"
                  onClick={() => startRename(r)}
                  aria-label={`${r.title} 이름 변경`}
                >
                  이름변경
                </button>
                <button
                  type="button"
                  className="resume-list-delete"
                  onClick={() => handleDelete(r.id, r.title)}
                  aria-label={`${r.title} 삭제`}
                >
                  ×
                </button>
              </>
            )}
          </li>
        ))}
      </ul>

      {creating ? (
        <div className="resume-list-new">
          <input
            type="text"
            className="resume-input"
            placeholder="이력서 이름 (예: 카카오 지원용)"
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            autoFocus
          />
          <button type="button" className="resume-button" onClick={() => setCreating(false)}>
            취소
          </button>
          <button type="button" className="resume-button primary" onClick={handleCreate} disabled={!newTitle.trim()}>
            만들기
          </button>
        </div>
      ) : (
        <button type="button" className="resume-add-button" onClick={() => setCreating(true)}>
          + 새 이력서 만들기
        </button>
      )}
    </div>
  )
}
