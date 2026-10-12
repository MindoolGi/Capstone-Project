import { Fragment, useEffect, useRef, useState } from 'react'
import { supabase } from '../supabaseClient'
import { normalizeTechName } from '../techAliases.js'
import './Resume.css'

const PERSONAL_FIELDS = [
  { label: '이름' },
  { label: '생년월일', type: 'date' },
  { label: '연락처' },
  { label: '주소' },
]

const SECTIONS = [
  { key: 'personal', ko: '기본정보', en: 'Personal Information', simple: true, fixed: true, placeholders: { title: '내용' } },
  {
    key: 'education',
    ko: '학력사항',
    en: 'Education',
    placeholders: { period: '입학년도', periodSub: '졸업년도', title: '학교 / 전공', note: '평균 학점' },
    rangeDisplay: true, // period~periodSub를 "입학~졸업" 한 줄로
    noteSuffix: '학점',
  },
  {
    key: 'license',
    ko: '자격증',
    en: 'License',
    placeholders: { period: '취득일', periodSub: '발급기관', title: '자격증명', note: '등급 / 점수' },
    // periodSub가 기간 짝이 아니라 발급기관(별개 정보)이라 range 표기 안 함
  },
  {
    key: 'career',
    ko: '경력사항',
    en: 'Career',
    placeholders: { period: '입사년월', periodSub: '퇴사년월', title: '회사 / 직무', note: '담당 업무' },
    rangeDisplay: true,
  },
  {
    key: 'project',
    ko: '프로젝트',
    en: 'Project',
    placeholders: { period: '시작일', periodSub: '종료일', title: '프로젝트명', note: '주요 역할 / 사용 기술' },
    rangeDisplay: true,
  },
  {
    key: 'skills',
    ko: '보유 기술',
    en: 'Skills Possessed',
    simple: true,
    // simple 섹션은 periodSub/note 입력칸이 안 뜨고 period+title만 쓴다 — 그래서
    // "기술명"이 period 자리, "수준/설명"이 title 자리에 들어간다 (fixed 안 걸린 simple
    // 섹션은 이 두 칸만 쓰는 구조).
    placeholders: { period: '기술', title: '수준 / 설명' },
  },
]

const DEFAULT_PLACEHOLDERS = { period: '기간', periodSub: '기간 상세', title: '내용', note: '상세 설명' }
const ph = (section, field) => section.placeholders?.[field] ?? DEFAULT_PLACEHOLDERS[field]

const EMPTY_ENTRY = { period: '', periodSub: '', title: '', note: '' }

function emptyPersonal(profile) {
  return PERSONAL_FIELDS.map((field, i) => ({
    ...EMPTY_ENTRY,
    period: field.label,
    type: field.type ?? 'text',
    title:
      i === 0 ? profile?.name ?? '' : i === 1 ? profile?.birth ?? '' : i === 2 ? profile?.phone ?? '' : profile?.address ?? '',
  }))
}

function emptyResume(profile) {
  return {
    ...Object.fromEntries(SECTIONS.map((section) => [section.key, []])),
    personal: emptyPersonal(profile),
  }
}

// techstack/certificate는 이름 기준으로 없으면 만들고 있으면 그 id를 그대로 쓴다.
// upsert(ON CONFLICT DO UPDATE)로 하면 이미 있는 이름일 때 update 권한까지 필요해져서
// (RLS: "new row violates row-level security policy... for table certificate") 대신
// 조회 후 없는 것만 insert하는 방식으로 처리 — select/insert 권한만 있으면 된다.
// techstack은 PDF 이력서에서 "자바"처럼 한글로 뽑혀도 SpecPool.jsx의 getOrCreateId와 같은
// normalizeTechName으로 정규화해서 공고 쪽(영문) 행과 겹치게 한다.
async function getOrCreateIds(table, names) {
  const normalize = table === 'techstack' ? normalizeTechName : (n) => n.trim()
  const uniqueNames = [...new Set(names.map(normalize).filter(Boolean))]
  if (uniqueNames.length === 0) return new Map()

  const { data: existing, error: selectError } = await supabase
    .from(table)
    .select('id, name')
    .in('name', uniqueNames)
  if (selectError) throw selectError

  const idByName = new Map(existing.map((row) => [row.name, row.id]))
  const missing = uniqueNames.filter((name) => !idByName.has(name))

  if (missing.length > 0) {
    const { data: inserted, error: insertError } = await supabase
      .from(table)
      .insert(missing.map((name) => ({ name })))
      .select('id, name')
    if (insertError) throw insertError
    inserted.forEach((row) => idByName.set(row.name, row.id))
  }

  return idByName
}

// 이력서마다 있는 project/license/skills 항목을 이 공통 shape(period/periodSub/title/note)로
// 맞춰서, 이력서 폼과 "경력 수정"(마스터 풀)을 같은 형태로 다룰 수 있게 한다.
function toProjectEntry(row) {
  return { period: row.start_date ?? '', periodSub: row.end_date ?? '', title: row.title ?? '', note: row.description ?? '' }
}
function toLicenseEntry(row) {
  return { period: row.acquired_date ?? '', periodSub: row.issuer ?? '', title: row.certificate?.name ?? '', note: row.grade ?? '' }
}
function toSkillEntry(row) {
  // skills는 simple 섹션이라 기술명이 period 자리, "수준/설명"이 title 자리에 들어간다.
  return { period: row.techstack?.name ?? '', periodSub: '', title: row.level ?? '', note: '' }
}

export default function Resume({ profile, resumeId, initialUploadFile, onInitialUploadConsumed, onBack }) {
  const [resumeTitle, setResumeTitle] = useState('')
  const [resume, setResume] = useState(() => emptyResume(profile))
  const [draft, setDraft] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState('')

  // "경력 수정"에 저장된 마스터 풀 전체 — 이력서 편집 중에 "기존 항목에서 가져오기"용.
  const [pool, setPool] = useState({ project: [], license: [], skills: [] })

  const editing = draft !== null
  const data = draft ?? resume

  useEffect(() => {
    if (!profile?.id) return
    let cancelled = false

    async function loadPool() {
      const uid = profile.id
      const [projectRes, certRes, techRes] = await Promise.all([
        supabase.from('project').select('title, description, start_date, end_date').eq('user_id', uid).order('id'),
        supabase.from('usercertificate').select('acquired_date, issuer, grade, certificate(name)').eq('user_id', uid),
        supabase.from('usertech').select('level, techstack(name)').eq('user_id', uid),
      ])
      if (cancelled) return
      if (projectRes.error || certRes.error || techRes.error) {
        console.error('스펙 풀 조회 실패:', projectRes.error || certRes.error || techRes.error)
        return
      }
      setPool({
        project: (projectRes.data ?? []).map(toProjectEntry),
        license: (certRes.data ?? []).map(toLicenseEntry),
        skills: (techRes.data ?? []).map(toSkillEntry),
      })
    }

    loadPool()
    return () => {
      cancelled = true
    }
  }, [profile?.id])

  useEffect(() => {
    if (!profile?.id || !resumeId) return
    let cancelled = false

    async function load() {
      setLoading(true)
      const uid = profile.id

      // 학력/경력/기본정보는 여전히 parsed_data(이력서별 자유 입력) 스냅샷에서 온다.
      // 프로젝트/자격증/기술은 마스터 풀 + 이 이력서의 연결(resume_project 등)에서 실시간으로
      // 읽는다 — parsed_data에 저장해두고 마스터 풀에서 지워도 안 사라지는 문제를 원천적으로
      // 없애기 위해서(2026-09).
      const [
        { data: row, error: resumeError },
        { data: projectLinks, error: projectError },
        { data: certLinks, error: certError },
        { data: techLinks, error: techError },
      ] = await Promise.all([
        supabase.from('resume').select('title, parsed_data').eq('id', resumeId).maybeSingle(),
        supabase.from('resume_project').select('project(title, description, start_date, end_date)').eq('resume_id', resumeId),
        supabase.from('resume_usercertificate').select('certificate_id, certificate(name)').eq('resume_id', resumeId),
        supabase.from('resume_usertech').select('techstack_id, techstack(name)').eq('resume_id', resumeId),
      ])

      if (cancelled) return
      const loadError = resumeError || projectError || certError || techError
      if (loadError) {
        console.error('이력서 조회 실패:', loadError)
        setLoading(false)
        return
      }

      setResumeTitle(row?.title ?? '')

      const certIds = (certLinks ?? []).map((c) => c.certificate_id)
      const techIds = (techLinks ?? []).map((t) => t.techstack_id)

      const [certDetailsRes, techDetailsRes] = await Promise.all([
        certIds.length > 0
          ? supabase.from('usercertificate').select('certificate_id, acquired_date, issuer, grade').eq('user_id', uid).in('certificate_id', certIds)
          : Promise.resolve({ data: [] }),
        techIds.length > 0
          ? supabase.from('usertech').select('techstack_id, level').eq('user_id', uid).in('techstack_id', techIds)
          : Promise.resolve({ data: [] }),
      ])
      if (cancelled) return

      const certDetailById = new Map((certDetailsRes.data ?? []).map((d) => [d.certificate_id, d]))
      const techDetailById = new Map((techDetailsRes.data ?? []).map((d) => [d.techstack_id, d]))

      const projectEntries = (projectLinks ?? []).map((r) => toProjectEntry(r.project ?? {}))

      const licenseEntries = (certLinks ?? []).map((r) =>
        toLicenseEntry({ ...(certDetailById.get(r.certificate_id) ?? {}), certificate: r.certificate })
      )

      const skillEntries = (techLinks ?? []).map((r) =>
        toSkillEntry({ ...(techDetailById.get(r.techstack_id) ?? {}), techstack: r.techstack })
      )

      setResume({
        personal: row?.parsed_data?.personal ?? emptyPersonal(profile),
        education: row?.parsed_data?.education ?? [],
        career: row?.parsed_data?.career ?? [],
        license: licenseEntries,
        project: projectEntries,
        skills: skillEntries,
      })
      setLoading(false)
    }

    load()
    return () => {
      cancelled = true
    }
  }, [profile?.id, resumeId])

  const handleSave = async () => {
    if (!profile?.id || !resumeId) return
    setSaving(true)
    setSaveError('')

    try {
      const uid = profile.id

      // "가져오기"로 같은 항목을 두 번 담거나 같은 이름을 직접 두 번 입력하면, 아래 upsert가
      // 같은 충돌 키(title/이름)를 가진 행을 한 번에 두 개 건드리게 돼서 Postgres가 통째로
      // 에러를 낸다("ON CONFLICT DO UPDATE command cannot affect row a second time") — 그러면
      // 앞서 이미 성공한 저장(프로젝트 등)만 반영되고 뒤는 안 되는 반쪽짜리 저장이 생긴다.
      // 그래서 저장하기 전에 이름 기준으로 먼저 하나만 남긴다(첫 번째 것 유지).
      const dedupeByKey = (items, keyFn) => {
        const seen = new Set()
        return items.filter((item) => {
          const key = keyFn(item)
          if (!key || seen.has(key)) return false
          seen.add(key)
          return true
        })
      }
      const projectEntries = dedupeByKey(draft.project, (e) => e.title.trim())
      const licenseEntries = dedupeByKey(draft.license, (e) => e.title.trim())
      // 기술명은 techstack처럼 별칭 정규화를 거쳐 같은 id로 합쳐지므로("자바"="Java") 중복
      // 판정도 정규화된 이름 기준으로 해야 한다 — 안 그러면 "자바"+"Java"를 둘 다 담았을 때
      // resume_usertech에 같은 (resume_id, techstack_id) 쌍을 두 번 넣으려다 에러가 난다.
      const skillEntries = dedupeByKey(draft.skills, (e) => normalizeTechName(e.period))

      // 기본정보(이름/생년월일/연락처/주소)는 이 이력서만의 값이라 user 테이블(계정 공용)은
      // 건드리지 않고, 이 이력서의 parsed_data 스냅샷에만 저장한다 — 이력서마다 다르게 쓸 수 있다.
      // 프로젝트/자격증/기술은 마스터 풀 테이블이 진짜 소스라 여기 안 넣는다(중복 저장 방지).
      const { error: resumeError } = await supabase
        .from('resume')
        .update({ parsed_data: { personal: draft.personal, education: draft.education, career: draft.career } })
        .eq('id', resumeId)
      if (resumeError) throw resumeError

      // 3) 프로젝트 — project 테이블 자체가 "마스터 풀"이다. (user_id, title) 기준으로
      //    upsert(본인 소유 행이라 update 권한 있음 — DO UPDATE 써도 RLS 문제 없음).
      //    이 이력서에 포함시킬 항목(resume_project)만 교체하고, project 자체는 지우지
      //    않는다 — 다른 이력서가 같은 프로젝트를 쓰고 있을 수 있어서.
      const projectRows = projectEntries
        .filter((e) => e.title.trim())
        .map((e) => ({
          user_id: uid,
          title: e.title.trim(),
          description: e.note,
          start_date: e.period,
          end_date: e.periodSub,
        }))

      let projectIdByTitle = new Map()
      if (projectRows.length > 0) {
        const { data: upserted, error } = await supabase
          .from('project')
          .upsert(projectRows, { onConflict: 'user_id,title' })
          .select('id, title')
        if (error) throw error
        projectIdByTitle = new Map(upserted.map((row) => [row.title, row.id]))
      }

      const { error: deleteResumeProjectError } = await supabase
        .from('resume_project')
        .delete()
        .eq('resume_id', resumeId)
      if (deleteResumeProjectError) throw deleteResumeProjectError

      const resumeProjectLinks = [...projectIdByTitle.values()].map((project_id) => ({
        resume_id: resumeId,
        project_id,
        user_id: uid,
      }))
      if (resumeProjectLinks.length > 0) {
        const { error } = await supabase.from('resume_project').insert(resumeProjectLinks)
        if (error) throw error
      }

      // 4) 자격증 — certificate(공유 어휘)는 get-or-create. usercertificate(마스터 풀)에는
      //    취득일/발급기관/등급까지 같이 저장(DO UPDATE — 본인 소유 행이라 권한 문제 없음).
      //    이 이력서에 포함시킬 항목(resume_usercertificate)만 별도로 교체.
      const licenseNames = licenseEntries.map((e) => e.title)
      const certIds = await getOrCreateIds('certificate', licenseNames)

      const certDetailRows = licenseEntries
        .filter((e) => e.title.trim() && certIds.has(e.title.trim()))
        .map((e) => ({
          user_id: uid,
          certificate_id: certIds.get(e.title.trim()),
          acquired_date: e.period || null,
          issuer: e.periodSub || null,
          grade: e.note || null,
        }))
      if (certDetailRows.length > 0) {
        const { error } = await supabase
          .from('usercertificate')
          .upsert(certDetailRows, { onConflict: 'user_id,certificate_id' })
        if (error) throw error
      }

      const { error: deleteResumeCertError } = await supabase
        .from('resume_usercertificate')
        .delete()
        .eq('resume_id', resumeId)
      if (deleteResumeCertError) throw deleteResumeCertError

      const resumeCertLinks = licenseEntries
        .filter((e) => e.title.trim() && certIds.has(e.title.trim()))
        .map((e) => ({ resume_id: resumeId, certificate_id: certIds.get(e.title.trim()), user_id: uid }))
      if (resumeCertLinks.length > 0) {
        const { error } = await supabase.from('resume_usercertificate').insert(resumeCertLinks)
        if (error) throw error
      }

      // 5) 보유 기술 — techstack(공유 어휘) get-or-create, usertech(마스터 풀)에 수준/설명까지
      //    저장(DO UPDATE). skills는 simple 섹션이라 기술명이 title이 아니라 period 자리에 들어간다.
      // getOrCreateIds가 techstack 이름을 normalizeTechName으로 정규화해서 키로 쓰기 때문에
      // (예: "자바" → "Java"), 여기서 다시 찾을 때도 같은 정규화를 거쳐야 한다 — 원본 그대로
      // (e.period.trim())로 찾으면 별칭표에 걸리는 이름(자바 등)은 맵에 없어서 조용히 걸러져
      // "가져오기"가 아니라 직접 새로 입력한 기술이 저장 안 되는 버그가 있었다(사용자 보고).
      const skillNames = skillEntries.map((e) => e.period)
      const techIds = await getOrCreateIds('techstack', skillNames)

      const techDetailRows = skillEntries
        .filter((e) => e.period.trim() && techIds.has(normalizeTechName(e.period)))
        .map((e) => ({
          user_id: uid,
          techstack_id: techIds.get(normalizeTechName(e.period)),
          level: e.title || null,
        }))
      if (techDetailRows.length > 0) {
        const { error } = await supabase.from('usertech').upsert(techDetailRows, { onConflict: 'user_id,techstack_id' })
        if (error) throw error
      }

      const { error: deleteResumeTechError } = await supabase
        .from('resume_usertech')
        .delete()
        .eq('resume_id', resumeId)
      if (deleteResumeTechError) throw deleteResumeTechError

      const resumeTechLinks = skillEntries
        .filter((e) => e.period.trim() && techIds.has(normalizeTechName(e.period)))
        .map((e) => ({ resume_id: resumeId, techstack_id: techIds.get(normalizeTechName(e.period)), user_id: uid }))
      if (resumeTechLinks.length > 0) {
        const { error } = await supabase.from('resume_usertech').insert(resumeTechLinks)
        if (error) throw error
      }

      setResume(draft)
      setDraft(null)
    } catch (e) {
      console.error('이력서 저장 실패:', e)
      setSaveError(`저장 실패: ${e.message}`)
    } finally {
      setSaving(false)
    }
  }

  // PDF를 frontend/api/parse-pdf.py(FastAPI + PyMuPDF + Gemini)로 보내서 구조화된 내용을
  // 받아 편집 중인 내용 위에 덮어/이어 붙인다. 저장(handleSave)까지 자동으로 하지 않는다 —
  // 파싱 결과를 사용자가 확인/수정하고 "저장" 버튼을 직접 눌러야 실제로 반영된다.
  const processUploadedFile = async (file) => {
    if (!file) return
    setUploading(true)
    setUploadError('')
    try {
      const { data: sessionData } = await supabase.auth.getSession()
      const res = await fetch('/api/parse-pdf', {
        method: 'POST',
        headers: {
          'Content-Type': file.type || 'application/pdf',
          Authorization: `Bearer ${sessionData.session?.access_token ?? ''}`,
        },
        body: file,
      })
      const body = await res.json().catch(() => null)
      if (!res.ok) {
        throw new Error(
          typeof body?.detail === 'string'
            ? body.detail
            : `이력서 분석에 실패했어요. (HTTP ${res.status})`
        )
      }

      setDraft((prev) => {
        const base = prev ?? resume
        const next = { ...base }

        if (body.personal) {
          const values = [body.personal.name, body.personal.birth, body.personal.phone, body.personal.address]
          next.personal = base.personal.map((entry, i) => (values[i]?.trim() ? { ...entry, title: values[i] } : entry))
        }
        for (const key of ['education', 'career', 'project', 'license', 'skills']) {
          const parsedEntries = (body[key] ?? []).filter((e) => (e.period || e.title || '').trim())
          if (parsedEntries.length > 0) {
            next[key] = [...base[key], ...parsedEntries.map((e) => ({ ...EMPTY_ENTRY, ...e }))]
          }
        }
        return next
      })
    } catch (e) {
      console.error('이력서 PDF 분석 실패:', e)
      setUploadError(e.message)
    } finally {
      setUploading(false)
    }
  }

  const initialUploadHandledRef = useRef(false)
  useEffect(() => {
    if (!initialUploadFile || initialUploadHandledRef.current) return
    initialUploadHandledRef.current = true
    processUploadedFile(initialUploadFile).finally(() => onInitialUploadConsumed?.())
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialUploadFile])

  const handleUploadChange = (e) => {
    const file = e.target.files[0]
    e.target.value = '' // 같은 파일을 다시 골라도 onChange가 또 뜨게
    processUploadedFile(file)
  }

  const addEntry = (key) =>
    setDraft((prev) => ({ ...prev, [key]: [...prev[key], EMPTY_ENTRY] }))

  // "경력 수정"에 이미 저장된 항목을 그대로 가져와서 이 이력서에 추가 — 재입력할 필요 없이
  // 고르기만 하면 된다.
  const addFromPool = (key, poolIndex) => {
    const item = pool[key]?.[poolIndex]
    if (!item) return
    setDraft((prev) => ({ ...prev, [key]: [...prev[key], item] }))
  }

  // 같은 항목을 "가져오기"로 두 번 담을 수 없도록, 이미 이 이력서에 들어가 있는 이름은
  // 드롭다운 목록에서 아예 빼버린다(저장할 때 뒤늦게 에러나는 것보다 처음부터 막는 게 낫다).
  const availablePoolItems = (section) => {
    const items = pool[section.key] ?? []
    const addedKeys = new Set(
      data[section.key].map((e) => (section.simple ? e.period.trim() : e.title.trim()))
    )
    return items
      .map((item, poolIndex) => ({ item, poolIndex }))
      .filter(({ item }) => {
        const key = section.simple ? item.period.trim() : item.title.trim()
        return key && !addedKeys.has(key)
      })
  }

  const removeEntry = (key, index) =>
    setDraft((prev) => ({ ...prev, [key]: prev[key].filter((_, i) => i !== index) }))

  const updateEntry = (key, index, field, value) =>
    setDraft((prev) => ({
      ...prev,
      [key]: prev[key].map((entry, i) => (i === index ? { ...entry, [field]: value } : entry)),
    }))

  if (loading) {
    return (
      <div className="resume">
        <p className="resume-loading">이력서 불러오는 중...</p>
      </div>
    )
  }

  return (
    <div className="resume">
      <div className="resume-head">
        <ResumeIcon />
        <h3 className="resume-head-title">
          이력서 수정 및 제출
          {resumeTitle && <span className="resume-head-subtitle"> · {resumeTitle}</span>}
        </h3>
        <label className="upload-button">
          {uploading ? '분석 중...' : 'UPLOAD FILE (PDF ONLY)'}
          <input type="file" accept="application/pdf" onChange={handleUploadChange} disabled={uploading} />
        </label>
        {editing ? (
          <>
            <button type="button" className="resume-button" onClick={() => setDraft(null)} disabled={saving}>
              취소
            </button>
            <button type="button" className="resume-button primary" onClick={handleSave} disabled={saving}>
              {saving ? '저장 중...' : '저장'}
            </button>
          </>
        ) : (
          <>
            <button type="button" className="resume-button" onClick={onBack}>
              뒤로
            </button>
            <button type="button" className="resume-button" onClick={() => setDraft(resume)}>
              편집
            </button>
          </>
        )}
      </div>

      {saveError && <p className="resume-error">{saveError}</p>}
      {uploadError && <p className="resume-error">{uploadError}</p>}

      {SECTIONS.map((section) => (
        <div className="resume-section" key={section.key}>
          <div
            className="resume-cell resume-label-cell"
            style={{
              gridRow: `span ${
                Math.max(data[section.key].length, 1) + (editing && !section.fixed ? 1 : 0)
              }`,
            }}
          >
            <span>{section.ko}</span>
            <span className="resume-section-en">{section.en}</span>
          </div>

          {data[section.key].map((entry, i) => (
            <Fragment key={i}>
              <div className="resume-cell">
                {section.fixed ? (
                  entry.period
                ) : editing ? (
                  <>
                    <input
                      type="text"
                      className="resume-input"
                      placeholder={ph(section, 'period')}
                      value={entry.period}
                      onChange={(e) => updateEntry(section.key, i, 'period', e.target.value)}
                    />
                    {!section.simple && (
                      <input
                        type="text"
                        className="resume-input"
                        placeholder={ph(section, 'periodSub')}
                        value={entry.periodSub}
                        onChange={(e) => updateEntry(section.key, i, 'periodSub', e.target.value)}
                      />
                    )}
                  </>
                ) : section.rangeDisplay ? (
                  // 입학~졸업 / 입사~퇴사 / 시작~종료처럼 기간 한 쌍은 한 줄로 이어서 표기
                  <>{entry.periodSub ? `${entry.period}~${entry.periodSub}` : entry.period}</>
                ) : (
                  <>
                    {entry.period}
                    {entry.periodSub && <span className="resume-period-sub">{entry.periodSub}</span>}
                  </>
                )}
              </div>

              <div className="resume-cell">
                {editing ? (
                  <>
                    <input
                      type={entry.type ?? 'text'}
                      className="resume-input"
                      placeholder={ph(section, 'title')}
                      value={entry.title}
                      onChange={(e) => updateEntry(section.key, i, 'title', e.target.value)}
                    />
                    {!section.simple && (
                      <input
                        type="text"
                        className="resume-input"
                        placeholder={ph(section, 'note')}
                        value={entry.note}
                        onChange={(e) => updateEntry(section.key, i, 'note', e.target.value)}
                      />
                    )}
                  </>
                ) : (
                  <>
                    {entry.title}
                    {entry.note && (
                      <span className="resume-note">
                        {entry.note}
                        {section.noteSuffix ?? ''}
                      </span>
                    )}
                  </>
                )}
              </div>

              <div className="resume-cell resume-action-cell">
                {editing && !section.fixed && (
                  <button
                    type="button"
                    className="resume-remove-button"
                    onClick={() => removeEntry(section.key, i)}
                    aria-label="이 항목 삭제"
                  >
                    ×
                  </button>
                )}
              </div>
            </Fragment>
          ))}

          {!editing && data[section.key].length === 0 && (
            <div className="resume-cell resume-add-cell resume-empty-cell" />
          )}

          {editing && !section.fixed && (
            <div
              className={
                data[section.key].length === 0
                  ? 'resume-cell resume-add-cell resume-empty-cell'
                  : 'resume-cell resume-add-cell'
              }
            >
              <button
                type="button"
                className="resume-add-button"
                onClick={() => addEntry(section.key)}
              >
                + 추가
              </button>
              {availablePoolItems(section).length > 0 && (
                <select
                  className="resume-pool-select"
                  value=""
                  onChange={(e) => {
                    if (e.target.value === '') return
                    addFromPool(section.key, Number(e.target.value))
                    e.target.value = ''
                  }}
                >
                  <option value="">가져오기...</option>
                  {availablePoolItems(section).map(({ item, poolIndex }) => (
                    <option key={poolIndex} value={poolIndex}>
                      {section.simple ? item.period || item.title : item.title || item.period}
                    </option>
                  ))}
                </select>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  )
}

function ResumeIcon() {
  return (
    <svg
      width="54"
      height="54"
      viewBox="0 0 48 48"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="resume-head-icon"
      aria-hidden="true"
    >
      <path d="M9 6h20l10 10v18" />
      <path d="M39 40v2H9V6" />
      <path d="M28 6v11h11" />
      <circle cx="19" cy="21" r="4" />
      <path d="M13 31c1.4-2.8 3.5-4.2 6-4.2s4.6 1.4 6 4.2" />
      <path d="m32 28 8 8-2.5 6-6-2.5-8-8" />
    </svg>
  )
}
