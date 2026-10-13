import { useEffect, useRef, useState } from 'react'
import { supabase } from '../supabaseClient'
import { normalizeTechName, TECH_ALIASES } from '../techAliases.js'
import './SpecPool.css'

// 기술명 입력칸에 이미 techstack 사전에 있는 이름을 자동완성으로 띄워준다 — 같은 기술을
// "React"/"React.js"처럼 다르게 타이핑해서 사전이 쪼개지는 걸 줄이려는 목적. 사전에 없는
// 새 이름을 쓰는 것도 그대로 허용한다(목록은 "제안"일 뿐 강제 선택이 아님).
function TechAutocompleteInput({ value, onChange, techNames, placeholder, autoFocus }) {
  const [open, setOpen] = useState(false)
  const wrapRef = useRef(null)

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target)) setOpen(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  // 띄어쓰기 차이(예: 스페이스를 두 번 입력했거나, 사전엔 "Spring Boot"처럼 공백이 있는데
  // 붙여서 "springboot"라고 입력한 경우 등)로 분명히 있는 이름인데도 목록에 안 뜨던 문제가
  // 있었다 — 매칭할 땐 공백을 아예 무시(전부 제거)한다. 다만 "이미 정확히 그 이름을 입력했는지"
  // 판단은 공백을 무시하지 않은 원문으로 한다 — 안 그러면 "react  native"(공백 두 번)처럼
  // 캐노니컬 표기와 다르게 입력했을 때도 "이미 똑같다"고 보고 제안을 숨겨버려서, 원래
  // 고치려던 "다르게 입력해서 사전이 쪼개지는" 문제가 그대로 재발한다.
  const normalize = (s) => s.toLowerCase().replace(/\s+/g, '')
  const normalizedValue = normalize(value)
  const rawValue = value.trim().toLowerCase()
  const dictSuggestions = normalizedValue
    ? techNames.filter((n) => normalize(n).includes(normalizedValue) && n.toLowerCase() !== rawValue)
    : []

  // techAliases.js의 별칭(자바→Java 등)도 같이 검사 — "자바"를 타이핑해도 실제로 저장될
  // 영문 이름을 미리 보여준다(고르면 바로 그 영문 이름이 채워진다). 사전에 이미 있는
  // 이름과 겹치면 중복으로 안 보여준다.
  const dictValues = new Set(dictSuggestions)
  const aliasSuggestions = normalizedValue
    ? Object.entries(TECH_ALIASES)
        .filter(
          ([alias, canonical]) =>
            normalize(alias).includes(normalizedValue) && !dictValues.has(canonical) && canonical.toLowerCase() !== rawValue
        )
        .map(([alias, canonical]) => ({ label: `${canonical} (${alias})`, value: canonical }))
    : []

  const suggestions = [
    ...dictSuggestions.map((n) => ({ label: n, value: n })),
    ...aliasSuggestions,
  ].slice(0, 8)

  return (
    <div className="tech-autocomplete" ref={wrapRef}>
      <input
        type="text"
        className="resume-input"
        value={value}
        onChange={(e) => {
          onChange(e.target.value)
          setOpen(true)
        }}
        onFocus={() => setOpen(true)}
        onKeyDown={(e) => {
          if (e.key === 'Escape') setOpen(false)
        }}
        placeholder={placeholder}
        autoFocus={autoFocus}
        autoComplete="off"
      />
      {open && suggestions.length > 0 && (
        <ul className="tech-autocomplete-list">
          {suggestions.map((s) => (
            <li key={s.label}>
              <button
                type="button"
                className="tech-autocomplete-option"
                onClick={() => {
                  onChange(s.value)
                  setOpen(false)
                }}
              >
                {s.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

// techstack/certificate는 이름 기준 공유 어휘라 authenticated는 select/insert만 되고
// update 권한이 없다 — 그래서 "있으면 재사용/없으면 생성"만 하고 절대 update는 안 한다.
// techstack은 "자바"/"Java"처럼 한글로 입력해도 공고 쪽(영문) 행과 같은 걸 찾도록
// normalizeTechName으로 먼저 정규화한다 — 안 그러면 같은 기술인데 매칭(비교분석 등)에서
// 서로 다른 행 취급돼서 안 겹친다(사용자 실사용 중 발견).
async function getOrCreateId(table, name) {
  const trimmed = table === 'techstack' ? normalizeTechName(name) : name.trim()
  const { data: existing, error: selectError } = await supabase
    .from(table)
    .select('id')
    .eq('name', trimmed)
    .maybeSingle()
  if (selectError) throw selectError
  if (existing) return existing.id

  const { data: inserted, error: insertError } = await supabase
    .from(table)
    .insert({ name: trimmed })
    .select('id')
    .single()
  if (insertError) throw insertError
  return inserted.id
}

const EMPTY_PROJECT = { title: '', description: '', startDate: '', endDate: '' }
const EMPTY_CERT = { name: '', acquiredDate: '', issuer: '', grade: '' }
const EMPTY_SKILL = { name: '', level: '' }

// "경력 수정" 화면 — 마스터 풀(전체 프로젝트/자격증/기술) 관리 전용.
// Resume.jsx(이력서 편집)는 "이 이력서에 뭘 포함할지" 고르는 곳이고, 여기는 "내가 가진 걸
// 완전히 삭제/수정"하는 곳으로 역할을 나눴다. 필드(취득일/발급기관/등급, 시작일/종료일,
// 수준/설명)는 이력서 화면과 똑같이 맞춰서 어느 화면에서 고쳐도 같은 내용을 본다.
export default function SpecPool({ profile, onBack }) {
  const [projects, setProjects] = useState(null)
  const [certs, setCerts] = useState(null)
  const [skills, setSkills] = useState(null)
  const [techNames, setTechNames] = useState([]) // 자동완성용 — techstack 사전 전체 이름 목록
  const [error, setError] = useState('')

  // { type: 'project'|'skill'|'cert', id, ...draft } | null
  const [editing, setEditing] = useState(null)
  const [saving, setSaving] = useState(false)

  const [addingProject, setAddingProject] = useState(false)
  const [newProject, setNewProject] = useState(EMPTY_PROJECT)
  const [addingCert, setAddingCert] = useState(false)
  const [newCert, setNewCert] = useState(EMPTY_CERT)
  const [addingSkill, setAddingSkill] = useState(false)
  const [newSkill, setNewSkill] = useState(EMPTY_SKILL)

  const load = async () => {
    if (!profile?.id) return
    const uid = profile.id

    const [projectRes, certRes, skillRes, techstackRes] = await Promise.all([
      supabase.from('project').select('id, title, description, start_date, end_date').eq('user_id', uid).order('id'),
      supabase
        .from('usercertificate')
        .select('certificate_id, acquired_date, issuer, grade, certificate(name)')
        .eq('user_id', uid),
      supabase.from('usertech').select('techstack_id, level, techstack(name)').eq('user_id', uid),
      supabase.from('techstack').select('name').order('name'),
    ])

    if (projectRes.error || certRes.error || skillRes.error) {
      setError((projectRes.error || certRes.error || skillRes.error).message)
      return
    }
    setProjects(projectRes.data)
    setCerts(certRes.data)
    setSkills(skillRes.data)
    // 자동완성 사전은 실패해도 화면을 막을 정도는 아니라 에러여도 그냥 빈 목록으로 둔다.
    if (!techstackRes.error) setTechNames((techstackRes.data ?? []).map((t) => t.name))
  }

  useEffect(() => {
    load()
  }, [profile?.id])

  const deleteProject = async (id, title) => {
    if (!window.confirm(`"${title}" 프로젝트를 완전히 삭제할까요? 이 프로젝트를 포함한 모든 이력서에서도 사라져요.`)) return
    const { error: deleteError } = await supabase.from('project').delete().eq('id', id)
    if (deleteError) {
      setError(deleteError.message)
      return
    }
    setProjects((prev) => prev.filter((p) => p.id !== id))
  }

  const deleteSkill = async (techstackId, name) => {
    if (!window.confirm(`"${name}" 기술을 완전히 삭제할까요? 이 기술을 포함한 모든 이력서에서도 사라져요.`)) return
    const uid = profile.id
    const { error: err1 } = await supabase.from('usertech').delete().eq('user_id', uid).eq('techstack_id', techstackId)
    const { error: err2 } = await supabase
      .from('resume_usertech')
      .delete()
      .eq('user_id', uid)
      .eq('techstack_id', techstackId)
    if (err1 || err2) {
      setError((err1 || err2).message)
      return
    }
    setSkills((prev) => prev.filter((s) => s.techstack_id !== techstackId))
  }

  const deleteCert = async (certificateId, name) => {
    if (!window.confirm(`"${name}" 자격증을 완전히 삭제할까요? 이 자격증을 포함한 모든 이력서에서도 사라져요.`)) return
    const uid = profile.id
    const { error: err1 } = await supabase
      .from('usercertificate')
      .delete()
      .eq('user_id', uid)
      .eq('certificate_id', certificateId)
    const { error: err2 } = await supabase
      .from('resume_usercertificate')
      .delete()
      .eq('user_id', uid)
      .eq('certificate_id', certificateId)
    if (err1 || err2) {
      setError((err1 || err2).message)
      return
    }
    setCerts((prev) => prev.filter((c) => c.certificate_id !== certificateId))
  }

  const cancelEdit = () => setEditing(null)

  const saveEditProject = async () => {
    const { id, title, description, startDate, endDate } = editing
    const trimmed = title.trim()
    if (!trimmed) return

    setSaving(true)
    const { error: updateError } = await supabase
      .from('project')
      .update({ title: trimmed, description, start_date: startDate, end_date: endDate })
      .eq('id', id)
    setSaving(false)
    if (updateError) {
      setError(updateError.message)
      return
    }
    setProjects((prev) =>
      prev.map((p) => (p.id === id ? { ...p, title: trimmed, description, start_date: startDate, end_date: endDate } : p))
    )
    setEditing(null)
  }

  // 기술/자격증 이름 수정 — techstack/certificate는 공유 어휘라 이름을 바꾸는 게 아니라
  // (있으면 재사용/없으면 생성)한 항목으로 내 연결을 옮기는 것. usertech/usercertificate는
  // 내 소유 행이라 상세정보(수준, 취득일 등)까지 upsert(DO UPDATE)로 같이 저장한다.
  // 이 항목을 포함하던 이력서들의 연결도 같이 옮겨서 안 끊기게 한다.
  const saveEditLink = async (vocabTable, poolTable, resumeLinkTable, idColumn, poolDetail) => {
    const uid = profile.id
    const { id: oldId, name } = editing
    const trimmed = name.trim()
    if (!trimmed) return

    setSaving(true)
    try {
      const newId = await getOrCreateId(vocabTable, trimmed)

      if (newId !== oldId) {
        const { data: affectedResumes, error: selectError } = await supabase
          .from(resumeLinkTable)
          .select('resume_id')
          .eq('user_id', uid)
          .eq(idColumn, oldId)
        if (selectError) throw selectError

        for (const row of affectedResumes ?? []) {
          const { error: linkUpsertError } = await supabase
            .from(resumeLinkTable)
            .upsert(
              { resume_id: row.resume_id, [idColumn]: newId, user_id: uid },
              { onConflict: `resume_id,${idColumn}`, ignoreDuplicates: true }
            )
          if (linkUpsertError) throw linkUpsertError
        }

        const { error: linkDeleteError } = await supabase
          .from(resumeLinkTable)
          .delete()
          .eq('user_id', uid)
          .eq(idColumn, oldId)
        if (linkDeleteError) throw linkDeleteError
      }

      const { error: poolUpsertError } = await supabase
        .from(poolTable)
        .upsert({ user_id: uid, [idColumn]: newId, ...poolDetail }, { onConflict: `user_id,${idColumn}` })
      if (poolUpsertError) throw poolUpsertError

      if (newId !== oldId) {
        const { error: poolDeleteError } = await supabase.from(poolTable).delete().eq('user_id', uid).eq(idColumn, oldId)
        if (poolDeleteError) throw poolDeleteError
      }

      return newId
    } finally {
      setSaving(false)
    }
  }

  const saveEditSkill = async () => {
    const oldId = editing.id
    const trimmed = editing.name.trim()
    if (!trimmed) return
    try {
      const newId = await saveEditLink('techstack', 'usertech', 'resume_usertech', 'techstack_id', {
        level: editing.level || null,
      })
      // 이름을 기존 다른 기술명으로 바꿔서(merge) oldId/newId가 같은 행이 돼도 중복 없이
      // 하나만 남도록, 둘 다 지우고 최신 값으로 다시 하나만 넣는다. 화면에 보여줄 이름은
      // DB에 실제로 저장된 정규화된 이름으로(getOrCreateId가 "자바"→"Java"처럼 바꿔서
      // 저장하므로, 원본 trimmed를 그대로 보여주면 새로고침 전까지 실제 값과 달라 보인다).
      const row = { techstack_id: newId, level: editing.level, techstack: { name: normalizeTechName(trimmed) } }
      setSkills((prev) => [...prev.filter((s) => s.techstack_id !== oldId && s.techstack_id !== newId), row])
      setEditing(null)
    } catch (e) {
      setError(e.message)
    }
  }

  const saveEditCert = async () => {
    const oldId = editing.id
    const trimmed = editing.name.trim()
    if (!trimmed) return
    try {
      const newId = await saveEditLink('certificate', 'usercertificate', 'resume_usercertificate', 'certificate_id', {
        acquired_date: editing.acquiredDate || null,
        issuer: editing.issuer || null,
        grade: editing.grade || null,
      })
      // 이름을 기존 다른 자격증명으로 바꿔서(merge) oldId/newId가 같은 행이 돼도 중복 없이
      // 하나만 남도록, 둘 다 지우고 최신 값으로 다시 하나만 넣는다.
      const row = {
        certificate_id: newId,
        acquired_date: editing.acquiredDate,
        issuer: editing.issuer,
        grade: editing.grade,
        certificate: { name: trimmed },
      }
      setCerts((prev) => [...prev.filter((c) => c.certificate_id !== oldId && c.certificate_id !== newId), row])
      setEditing(null)
    } catch (e) {
      setError(e.message)
    }
  }

  const createProject = async () => {
    const title = newProject.title.trim()
    if (!title) return
    setSaving(true)
    // project는 (user_id, title) unique라 upsert하면 이름 겹쳐도 에러 없이 기존 걸 갱신함
    const { data, error: upsertError } = await supabase
      .from('project')
      .upsert(
        {
          user_id: profile.id,
          title,
          description: newProject.description,
          start_date: newProject.startDate,
          end_date: newProject.endDate,
        },
        { onConflict: 'user_id,title' }
      )
      .select('id, title, description, start_date, end_date')
      .single()
    setSaving(false)
    if (upsertError) {
      setError(upsertError.message)
      return
    }
    setProjects((prev) => (prev.some((p) => p.id === data.id) ? prev.map((p) => (p.id === data.id ? data : p)) : [...prev, data]))
    setNewProject(EMPTY_PROJECT)
    setAddingProject(false)
  }

  const createCert = async () => {
    const trimmed = newCert.name.trim()
    if (!trimmed) return
    setSaving(true)
    try {
      const id = await getOrCreateId('certificate', trimmed)
      const detail = { acquired_date: newCert.acquiredDate || null, issuer: newCert.issuer || null, grade: newCert.grade || null }
      const { error } = await supabase
        .from('usercertificate')
        .upsert({ user_id: profile.id, certificate_id: id, ...detail }, { onConflict: 'user_id,certificate_id' })
      if (error) throw error

      setCerts((prev) => {
        const row = { certificate_id: id, ...detail, certificate: { name: trimmed } }
        return prev.some((c) => c.certificate_id === id) ? prev.map((c) => (c.certificate_id === id ? row : c)) : [...prev, row]
      })
      setNewCert(EMPTY_CERT)
      setAddingCert(false)
    } catch (e) {
      setError(e.message)
    } finally {
      setSaving(false)
    }
  }

  const createSkill = async () => {
    const trimmed = newSkill.name.trim()
    if (!trimmed) return
    setSaving(true)
    try {
      const id = await getOrCreateId('techstack', trimmed)
      const level = newSkill.level || null
      const { error } = await supabase
        .from('usertech')
        .upsert({ user_id: profile.id, techstack_id: id, level }, { onConflict: 'user_id,techstack_id' })
      if (error) throw error

      setSkills((prev) => {
        // getOrCreateId가 "자바"→"Java"처럼 정규화해서 저장하므로, 화면에도 그 정규화된
        // 이름을 보여준다(원본 trimmed를 보여주면 새로고침 전까지 실제 저장된 값과 달라 보임).
        const row = { techstack_id: id, level, techstack: { name: normalizeTechName(trimmed) } }
        return prev.some((s) => s.techstack_id === id) ? prev.map((s) => (s.techstack_id === id ? row : s)) : [...prev, row]
      })
      setNewSkill(EMPTY_SKILL)
      setAddingSkill(false)
    } catch (e) {
      setError(e.message)
    } finally {
      setSaving(false)
    }
  }

  const loading = projects === null || certs === null || skills === null

  return (
    <section className="panel cream mypage">
      <h2 className="mypage-title">MYPAGE</h2>
      <div className="spec-pool">
        <div className="spec-pool-head">
          <h3 className="spec-pool-title">경력 수정</h3>
          <button type="button" className="spec-pool-back-button" onClick={onBack}>
            뒤로
          </button>
        </div>
        {error && <p className="spec-pool-error">{error}</p>}

        {loading ? (
          <p className="spec-pool-loading">불러오는 중...</p>
        ) : (
          <>
            <div className="spec-pool-section">
            <h3>프로젝트</h3>
            {projects.length === 0 ? (
              <p className="spec-pool-empty">아직 없어요. 아래에서 추가해보세요.</p>
            ) : (
              <ul className="spec-pool-list">
                {projects.map((p) =>
                  editing?.type === 'project' && editing.id === p.id ? (
                    <li key={p.id} className="spec-pool-item-editing">
                      <div className="spec-pool-field-row">
                        <input
                          type="text"
                          className="resume-input"
                          value={editing.startDate}
                          onChange={(e) => setEditing({ ...editing, startDate: e.target.value })}
                          placeholder="시작일"
                          autoFocus
                        />
                        <input
                          type="text"
                          className="resume-input"
                          value={editing.endDate}
                          onChange={(e) => setEditing({ ...editing, endDate: e.target.value })}
                          placeholder="종료일"
                        />
                      </div>
                      <input
                        type="text"
                        className="resume-input"
                        value={editing.title}
                        onChange={(e) => setEditing({ ...editing, title: e.target.value })}
                        placeholder="프로젝트명"
                      />
                      <textarea
                        className="spec-pool-textarea"
                        value={editing.description}
                        onChange={(e) => setEditing({ ...editing, description: e.target.value })}
                        placeholder="주요 역할 / 사용 기술"
                        rows={2}
                      />
                      <div className="spec-pool-edit-actions">
                        <button type="button" onClick={cancelEdit} disabled={saving}>
                          취소
                        </button>
                        <button type="button" className="primary" onClick={saveEditProject} disabled={saving}>
                          {saving ? '저장 중...' : '저장'}
                        </button>
                      </div>
                    </li>
                  ) : (
                    <li key={p.id}>
                      <button
                        type="button"
                        className="spec-pool-item-body spec-pool-item-button"
                        onClick={() =>
                          setEditing({
                            type: 'project',
                            id: p.id,
                            title: p.title,
                            description: p.description ?? '',
                            startDate: p.start_date ?? '',
                            endDate: p.end_date ?? '',
                          })
                        }
                      >
                        <span className="spec-pool-item-title">{p.title}</span>
                      </button>
                      <button
                        type="button"
                        className="spec-pool-delete-button"
                        onClick={() => deleteProject(p.id, p.title)}
                        aria-label={`${p.title} 삭제`}
                      >
                        ×
                      </button>
                    </li>
                  )
                )}
              </ul>
            )}

            {addingProject ? (
              <div className="spec-pool-item-editing spec-pool-new-item">
                <div className="spec-pool-field-row">
                  <input
                    type="text"
                    className="resume-input"
                    value={newProject.startDate}
                    onChange={(e) => setNewProject({ ...newProject, startDate: e.target.value })}
                    placeholder="시작일"
                    autoFocus
                  />
                  <input
                    type="text"
                    className="resume-input"
                    value={newProject.endDate}
                    onChange={(e) => setNewProject({ ...newProject, endDate: e.target.value })}
                    placeholder="종료일"
                  />
                </div>
                <input
                  type="text"
                  className="resume-input"
                  value={newProject.title}
                  onChange={(e) => setNewProject({ ...newProject, title: e.target.value })}
                  placeholder="프로젝트명"
                />
                <textarea
                  className="spec-pool-textarea"
                  value={newProject.description}
                  onChange={(e) => setNewProject({ ...newProject, description: e.target.value })}
                  placeholder="주요 역할 / 사용 기술"
                  rows={2}
                />
                <div className="spec-pool-edit-actions">
                  <button type="button" onClick={() => setAddingProject(false)} disabled={saving}>
                    취소
                  </button>
                  <button type="button" className="primary" onClick={createProject} disabled={saving || !newProject.title.trim()}>
                    {saving ? '저장 중...' : '추가'}
                  </button>
                </div>
              </div>
            ) : (
              <button type="button" className="spec-pool-add-button" onClick={() => setAddingProject(true)}>
                + 프로젝트 추가
              </button>
            )}
          </div>

          <div className="spec-pool-section">
            <h3>자격증</h3>
            {certs.length === 0 ? (
              <p className="spec-pool-empty">아직 없어요. 아래에서 추가해보세요.</p>
            ) : (
              <ul className="spec-pool-list">
                {certs.map((c) =>
                  editing?.type === 'cert' && editing.id === c.certificate_id ? (
                    <li key={c.certificate_id} className="spec-pool-item-editing">
                      <div className="spec-pool-field-row">
                        <input
                          type="text"
                          className="resume-input"
                          value={editing.acquiredDate}
                          onChange={(e) => setEditing({ ...editing, acquiredDate: e.target.value })}
                          placeholder="취득일"
                          autoFocus
                        />
                        <input
                          type="text"
                          className="resume-input"
                          value={editing.issuer}
                          onChange={(e) => setEditing({ ...editing, issuer: e.target.value })}
                          placeholder="발급기관"
                        />
                      </div>
                      <input
                        type="text"
                        className="resume-input"
                        value={editing.name}
                        onChange={(e) => setEditing({ ...editing, name: e.target.value })}
                        placeholder="자격증명"
                      />
                      <input
                        type="text"
                        className="resume-input"
                        value={editing.grade}
                        onChange={(e) => setEditing({ ...editing, grade: e.target.value })}
                        placeholder="등급 / 점수"
                      />
                      <div className="spec-pool-edit-actions">
                        <button type="button" onClick={cancelEdit} disabled={saving}>
                          취소
                        </button>
                        <button type="button" className="primary" onClick={saveEditCert} disabled={saving}>
                          {saving ? '저장 중...' : '저장'}
                        </button>
                      </div>
                    </li>
                  ) : (
                    <li key={c.certificate_id}>
                      <button
                        type="button"
                        className="spec-pool-item-body spec-pool-item-button"
                        onClick={() =>
                          setEditing({
                            type: 'cert',
                            id: c.certificate_id,
                            name: c.certificate?.name ?? '',
                            acquiredDate: c.acquired_date ?? '',
                            issuer: c.issuer ?? '',
                            grade: c.grade ?? '',
                          })
                        }
                      >
                        <span className="spec-pool-item-title">{c.certificate?.name}</span>
                      </button>
                      <button
                        type="button"
                        className="spec-pool-delete-button"
                        onClick={() => deleteCert(c.certificate_id, c.certificate?.name)}
                        aria-label={`${c.certificate?.name} 삭제`}
                      >
                        ×
                      </button>
                    </li>
                  )
                )}
              </ul>
            )}

            {addingCert ? (
              <div className="spec-pool-item-editing spec-pool-new-item">
                <div className="spec-pool-field-row">
                  <input
                    type="text"
                    className="resume-input"
                    value={newCert.acquiredDate}
                    onChange={(e) => setNewCert({ ...newCert, acquiredDate: e.target.value })}
                    placeholder="취득일"
                    autoFocus
                  />
                  <input
                    type="text"
                    className="resume-input"
                    value={newCert.issuer}
                    onChange={(e) => setNewCert({ ...newCert, issuer: e.target.value })}
                    placeholder="발급기관"
                  />
                </div>
                <input
                  type="text"
                  className="resume-input"
                  value={newCert.name}
                  onChange={(e) => setNewCert({ ...newCert, name: e.target.value })}
                  placeholder="자격증명"
                />
                <input
                  type="text"
                  className="resume-input"
                  value={newCert.grade}
                  onChange={(e) => setNewCert({ ...newCert, grade: e.target.value })}
                  placeholder="등급 / 점수"
                />
                <div className="spec-pool-edit-actions">
                  <button type="button" onClick={() => setAddingCert(false)} disabled={saving}>
                    취소
                  </button>
                  <button type="button" className="primary" onClick={createCert} disabled={saving || !newCert.name.trim()}>
                    {saving ? '저장 중...' : '추가'}
                  </button>
                </div>
              </div>
            ) : (
              <button type="button" className="spec-pool-add-button" onClick={() => setAddingCert(true)}>
                + 자격증 추가
              </button>
            )}
          </div>

          <div className="spec-pool-section">
            <h3>보유 기술</h3>
            {skills.length === 0 ? (
              <p className="spec-pool-empty">아직 없어요. 아래에서 추가해보세요.</p>
            ) : (
              <ul className="spec-pool-list">
                {skills.map((s) =>
                  editing?.type === 'skill' && editing.id === s.techstack_id ? (
                    <li key={s.techstack_id} className="spec-pool-item-editing">
                      <TechAutocompleteInput
                        value={editing.name}
                        onChange={(name) => setEditing({ ...editing, name })}
                        techNames={techNames}
                        placeholder="기술명"
                        autoFocus
                      />
                      <input
                        type="text"
                        className="resume-input"
                        value={editing.level}
                        onChange={(e) => setEditing({ ...editing, level: e.target.value })}
                        placeholder="수준 / 설명"
                      />
                      <div className="spec-pool-edit-actions">
                        <button type="button" onClick={cancelEdit} disabled={saving}>
                          취소
                        </button>
                        <button type="button" className="primary" onClick={saveEditSkill} disabled={saving}>
                          {saving ? '저장 중...' : '저장'}
                        </button>
                      </div>
                    </li>
                  ) : (
                    <li key={s.techstack_id}>
                      <button
                        type="button"
                        className="spec-pool-item-body spec-pool-item-button"
                        onClick={() =>
                          setEditing({ type: 'skill', id: s.techstack_id, name: s.techstack?.name ?? '', level: s.level ?? '' })
                        }
                      >
                        <span className="spec-pool-item-title">{s.techstack?.name}</span>
                      </button>
                      <button
                        type="button"
                        className="spec-pool-delete-button"
                        onClick={() => deleteSkill(s.techstack_id, s.techstack?.name)}
                        aria-label={`${s.techstack?.name} 삭제`}
                      >
                        ×
                      </button>
                    </li>
                  )
                )}
              </ul>
            )}

            {addingSkill ? (
              <div className="spec-pool-item-editing spec-pool-new-item">
                <TechAutocompleteInput
                  value={newSkill.name}
                  onChange={(name) => setNewSkill({ ...newSkill, name })}
                  techNames={techNames}
                  placeholder="기술명"
                  autoFocus
                />
                <input
                  type="text"
                  className="resume-input"
                  value={newSkill.level}
                  onChange={(e) => setNewSkill({ ...newSkill, level: e.target.value })}
                  placeholder="수준 / 설명"
                />
                <div className="spec-pool-edit-actions">
                  <button type="button" onClick={() => setAddingSkill(false)} disabled={saving}>
                    취소
                  </button>
                  <button type="button" className="primary" onClick={createSkill} disabled={saving || !newSkill.name.trim()}>
                    {saving ? '저장 중...' : '추가'}
                  </button>
                </div>
              </div>
            ) : (
              <button type="button" className="spec-pool-add-button" onClick={() => setAddingSkill(true)}>
                + 기술 추가
              </button>
            )}
          </div>
          </>
        )}
      </div>
    </section>
  )
}
