import { useEffect, useState } from 'react'
import { supabase } from '../supabaseClient'
import './Roadmap.css'
import './TargetManager.css'

// "취업 로드맵 → 목표기업관리" 화면.
// 비교분석(Compare.jsx)에서도 활성 목표기업 하나는 "삭제" 버튼으로 지울 수 있지만, 여러 개를
// 한눈에 보면서 정리하려면 매번 드롭다운으로 바꿔가며 들어가야 해서 불편했다 — 전부 리스트로
// 쭉 보여주고 그 자리에서 바로 삭제할 수 있는 화면을 따로 만들었다(사용자 요청).
export default function TargetManager({ profile, onOpenCompare, onBack }) {
  const [targets, setTargets] = useState(null) // null = 로딩 중, [] = 아직 없음
  const [error, setError] = useState('')

  const load = async () => {
    if (!profile?.id) return
    const { data, error: queryError } = await supabase
      .from('roadmap')
      .select('job_id, is_completed, job(title, company(name))')
      .eq('user_id', profile.id)
      .order('id', { ascending: false })

    if (queryError) {
      setError(queryError.message)
      return
    }
    const byJob = new Map()
    for (const row of data ?? []) {
      if (!byJob.has(row.job_id)) {
        byJob.set(row.job_id, {
          jobId: row.job_id,
          title: row.job?.title ?? '',
          companyName: row.job?.company?.name ?? '',
          total: 0,
          completed: 0,
        })
      }
      const entry = byJob.get(row.job_id)
      entry.total += 1
      if (row.is_completed) entry.completed += 1
    }
    setTargets([...byJob.values()])
  }

  useEffect(() => {
    load()
  }, [profile?.id])

  const handleDelete = async (jobId, label) => {
    if (!window.confirm(`"${label}" 목표기업을 삭제할까요? 로드맵/체크리스트도 같이 삭제돼요.`)) return
    const { error: deleteError } = await supabase.from('roadmap').delete().eq('user_id', profile.id).eq('job_id', jobId)
    if (deleteError) {
      setError(deleteError.message)
      return
    }
    setTargets((prev) => (prev ?? []).filter((t) => t.jobId !== jobId))
  }

  return (
    <section className="panel cream roadmap">
      <div className="roadmap-topbar">
        <h2 className="roadmap-title">목표기업 관리</h2>
        <div className="roadmap-topbar-controls">
          <button type="button" className="roadmap-back" onClick={onBack}>
            뒤로
          </button>
        </div>
      </div>

      {error && <p className="roadmap-error">{error}</p>}

      {targets === null ? (
        <p className="roadmap-empty">불러오는 중...</p>
      ) : targets.length === 0 ? (
        <p className="roadmap-empty">
          아직 설정한 목표 기업이 없어요. "비교분석"에서 공고를 검색해 추가해보세요.
        </p>
      ) : (
        <ul className="target-manager-list">
          {targets.map((t) => {
            const pct = t.total > 0 ? Math.round((t.completed / t.total) * 100) : null
            return (
              <li key={t.jobId} className="target-manager-row">
                <button type="button" className="target-manager-body" onClick={() => onOpenCompare(t.jobId)}>
                  <span className="target-manager-title">
                    {t.companyName} · {t.title}
                  </span>
                  <span className="target-manager-value">
                    {pct !== null ? `로드맵 완료율 ${pct}%` : '요구 기술 정보 없음'}
                  </span>
                </button>
                <button
                  type="button"
                  className="target-manager-delete"
                  onClick={() => handleDelete(t.jobId, `${t.companyName} · ${t.title}`)}
                  aria-label={`${t.companyName} · ${t.title} 삭제`}
                  title="삭제"
                >
                  ×
                </button>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
