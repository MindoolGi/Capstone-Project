import { useCallback, useEffect, useState } from 'react'
import { supabase } from '../supabaseClient'
import { CALENDAR_CHANGED } from '../learningAgenda.js'
import { deleteLearningTodos, findCourseOfTodo, groupCourses, loadCourses, requestLesson } from '../learningCourses.js'
import { shortDate } from '../studySchedule.js'
import { useNavLayer } from '../navHistory.js'
import './LearningDetail.css'

// 학습 상세보기(2026-11-16) — 과목 목록 → 강의 계획표(차시 목록) → 차시 수업 노트, 3단계 화면 전환(비교분석·추천학습과 같은 패턴).
// 캘린더·오늘 할 일에서 "📖 수업 노트"를 누르면 openTodoId로 그 차시를 바로 연다(Dashboard가 넘기고 여기서 소비).

const range = (first, last) => (first ? (last && last !== first ? `${shortDate(first)}~${shortDate(last)}` : shortDate(first)) : '')

const formatMinutes = (m) => {
  if (!m) return ''
  const h = Math.floor(m / 60)
  const rest = m % 60
  return [h ? `${h}시간` : '', rest ? `${rest}분` : ''].filter(Boolean).join(' ')
}

export default function LearningDetail({ profile, openTodoId, onOpenTodoConsumed, onBack, onGoCalendar }) {
  const [courses, setCourses] = useState(null) // null = 불러오는 중
  const [loadError, setLoadError] = useState('')
  const [courseKey, setCourseKey] = useState(null)
  const [todoId, setTodoId] = useState(null)
  const [lessons, setLessons] = useState({}) // todoId → { guide, loading, error, saved }
  const [actionError, setActionError] = useState('')

  const reload = useCallback(async () => {
    if (!profile?.id) return
    try {
      setCourses(await loadCourses(profile.id))
      setLoadError('')
    } catch (error) {
      setLoadError(`학습 계획을 불러오지 못했어요: ${error.message}`)
      setCourses((prev) => prev ?? [])
    }
  }, [profile?.id])

  useEffect(() => {
    reload()
    // 캘린더·체크리스트·추천학습에서 체크하거나 계획을 바꾸면 다시 읽는다
    window.addEventListener(CALENDAR_CHANGED, reload)
    return () => window.removeEventListener(CALENDAR_CHANGED, reload)
  }, [reload])

  useNavLayer('v.lessons', courseKey, (key) => {
    setCourseKey(key)
    setTodoId(null)
  }, { ready: courses !== null })
  useNavLayer('v.lessons.t', todoId, setTodoId, { ready: courses !== null })

  // 다른 화면에서 차시 하나를 바로 열어 달라고 한 경우
  useEffect(() => {
    if (openTodoId == null || courses === null) return
    const course = findCourseOfTodo(courses, openTodoId)
    if (course) {
      setCourseKey(course.key)
      setTodoId(openTodoId)
    } else {
      setActionError('그 할 일을 학습 계획에서 찾지 못했어요. 계획이 다시 만들어졌을 수 있어요.')
    }
    onOpenTodoConsumed?.()
  }, [openTodoId, courses])

  const course = courses?.find((c) => c.key === courseKey) ?? null
  const todo = course?.todos.find((t) => t.id === todoId) ?? null

  const fetchLesson = useCallback(async (id, force = false) => {
    setLessons((prev) => ({ ...prev, [id]: { ...prev[id], loading: true, error: '' } }))
    try {
      const result = await requestLesson(id, force)
      setLessons((prev) => ({ ...prev, [id]: { guide: result.guide, saved: result.saved, loading: false, error: '' } }))
    } catch (error) {
      setLessons((prev) => ({ ...prev, [id]: { ...prev[id], loading: false, error: error.message } }))
    }
  }, [])

  // 차시를 열면 수업 노트를 불러온다(처음이면 서버가 만든다). 이미 받아 둔 건 다시 안 부른다.
  useEffect(() => {
    if (todo && !lessons[todo.id]) fetchLesson(todo.id)
  }, [todo?.id])

  const toggleDone = async (target) => {
    const next = !target.done
    setActionError('')
    const flip = (value) =>
      setCourses((prev) =>
        prev?.map((c) => {
          if (!c.todos.some((t) => t.id === target.id)) return c
          const todos = c.todos.map((t) => (t.id === target.id ? { ...t, done: value } : t))
          const done = todos.filter((t) => t.done).length
          return {
            ...c,
            todos,
            stages: c.stages.map((s) => ({ ...s, todos: s.todos.map((t) => (t.id === target.id ? { ...t, done: value } : t)) })),
            done,
            complete: todos.length > 0 && done === todos.length,
          }
        })
      )
    flip(next)
    const { error } = await supabase.from('learning_todo').update({ is_completed: next }).eq('id', target.id)
    if (error) {
      flip(!next)
      setActionError(error.message)
      return
    }
    window.dispatchEvent(new Event(CALENDAR_CHANGED))
  }

  // 삭제(2026-11-17, 사용자 "학습 상세보기에서 공부항목들을 임의로 삭제, 캘린더·체크리스트에서도 빠지게") — 캘린더 학습 일정은
  // DB가 같이 지우고(cascade), 할 일이 다 빠진 공부 계획은 계획째 지운다(learningCourses.js deleteLearningTodos).
  const [deleting, setDeleting] = useState(false)

  const removeTodos = async (ids, message, wholeCourse = null) => {
    if (deleting || !window.confirm(message)) return false
    setDeleting(true)
    setActionError('')
    try {
      await deleteLearningTodos(profile.id, courses, ids, wholeCourse)
      const gone = new Set(ids)
      // 다시 읽기 전에 화면에서 먼저 뺀다(삭제 이벤트로 reload도 따로 돈다)
      setCourses((prev) =>
        prev
          ?.map((c) => {
            if (!c.todos.some((t) => gone.has(t.id))) return c
            const todos = c.todos.filter((t) => !gone.has(t.id)).map((t, i) => ({ ...t, no: i + 1 }))
            const done = todos.filter((t) => t.done).length
            return {
              ...c,
              todos,
              stages: c.stages
                .map((s) => ({ ...s, todos: s.todos.filter((t) => !gone.has(t.id)).map((t) => todos.find((x) => x.id === t.id)) }))
                .filter((s) => s.todos.length > 0),
              total: todos.length,
              done,
              complete: todos.length > 0 && done === todos.length,
            }
          })
          .filter((c) => c.todos.length > 0)
      )
      return true
    } catch (error) {
      setActionError(`삭제하지 못했어요: ${error.message}`)
      return false
    } finally {
      setDeleting(false)
    }
  }

  const deleteTodo = async (target) => {
    const last = course?.todos.length === 1
    const ok = await removeTodos(
      [target.id],
      `"${target.no}차시 ${target.title}"을(를) 삭제할까요?\n캘린더·오늘 할 일의 이 차시 학습 일정과 수업 노트도 같이 지워져요.` +
        (last ? '\n이 과목의 마지막 차시라 과목도 목록에서 사라져요.' : ''),
      last ? course : null
    )
    if (!ok) return
    if (todoId === target.id) setTodoId(null)
    if (last) setCourseKey(null)
  }

  const deleteCourse = async (target) => {
    const ok = await removeTodos(
      target.todos.map((t) => t.id),
      `"${target.name}" 과목을 통째로 삭제할까요?\n차시 ${target.total}개와 캘린더·오늘 할 일의 학습 일정이 모두 지워져요` +
        (target.kind === 'cert' ? '(직접 넣은 이 자격증의 시험 일정도 함께)' : '') +
        '.\n되돌릴 수 없어요 — 다시 공부하려면 계획을 새로 만들어야 해요.',
      target
    )
    if (!ok) return
    if (courseKey === target.key) {
      setTodoId(null)
      setCourseKey(null)
    }
  }

  const openCourse = (key) => {
    setActionError('')
    setCourseKey(key)
    setTodoId(null)
  }

  // ---------------------------------------------------------------- 3단계: 차시 수업 노트
  if (course && todo) {
    const index = course.todos.findIndex((t) => t.id === todo.id)
    const prev = course.todos[index - 1]
    const next = course.todos[index + 1]
    const lesson = lessons[todo.id]
    return (
      <section className="panel cream roadmap lesson-page">
        <div className="roadmap-topbar">
          <h2 className="roadmap-title">학습 상세보기</h2>
          <div className="roadmap-topbar-controls">
            <button type="button" className="roadmap-back" onClick={() => setTodoId(null)}>
              ← 강의 계획표
            </button>
          </div>
        </div>

        <header className="lesson-head">
          <p className="lesson-crumb">
            {course.group} · {course.name}
          </p>
          <h3 className="lesson-title">
            <span className="lesson-no">{todo.no}차시</span> {todo.title}
          </h3>
          <p className="lesson-meta">
            {todo.stage}
            {todo.firstDate && ` · 📅 ${range(todo.firstDate, todo.lastDate)}${todo.days > 1 ? ` (${todo.days}일)` : ''}`}
            {lesson?.guide?.minutes ? ` · 약 ${formatMinutes(lesson.guide.minutes)}` : ''}
          </p>
          <div className="lesson-head-actions">
            <label className={`lesson-done${todo.done ? ' checked' : ''}`}>
              <input type="checkbox" checked={todo.done} onChange={() => toggleDone(todo)} />
              {todo.done ? '이 차시를 끝냈어요' : '다 했으면 체크하세요'}
            </label>
            <button type="button" className="lesson-delete-button" onClick={() => deleteTodo(todo)} disabled={deleting}>
              🗑 이 차시 삭제
            </button>
          </div>
        </header>
        {actionError && <p className="roadmap-error">{actionError}</p>}
        {todo.detail && <PlanMemo text={todo.detail} />}

        {lesson?.loading && !lesson.guide ? (
          <p className="roadmap-empty roadmap-loading lesson-loading">
            교수님이 이번 차시 수업 노트를 준비하고 있어요… (처음 한 번만 10초 정도 걸려요)
          </p>
        ) : lesson?.error && !lesson.guide ? (
          <div className="lesson-error">
            <p className="roadmap-error">{lesson.error}</p>
            <button type="button" className="roadmap-plan-button" onClick={() => fetchLesson(todo.id)}>
              다시 시도
            </button>
          </div>
        ) : lesson?.guide ? (
          <LessonNote guide={lesson.guide} />
        ) : null}

        {lesson?.guide && (
          <div className="lesson-regenerate">
            {lesson.error && <p className="roadmap-error">{lesson.error}</p>}
            {lesson.saved === false && (
              <p className="lesson-hint">
                수업 노트를 저장할 칸이 DB에 없어서 다음에 열면 새로 만들어요(docs/supabase_schema.sql 31번).
              </p>
            )}
            <button type="button" onClick={() => fetchLesson(todo.id, true)} disabled={lesson.loading}>
              {lesson.loading ? '다시 만드는 중…' : '↻ 수업 노트 다시 만들기'}
            </button>
          </div>
        )}

        <nav className="lesson-nav">
          <button type="button" disabled={!prev} onClick={() => prev && setTodoId(prev.id)}>
            {prev ? `← ${prev.no}차시` : '첫 차시'}
          </button>
          <button type="button" onClick={onGoCalendar}>
            📅 캘린더
          </button>
          <button type="button" disabled={!next} onClick={() => next && setTodoId(next.id)}>
            {next ? `${next.no}차시 →` : '마지막 차시'}
          </button>
        </nav>
      </section>
    )
  }

  // ---------------------------------------------------------------- 2단계: 강의 계획표
  if (course) {
    const pct = course.total > 0 ? Math.round((course.done / course.total) * 100) : 0
    return (
      <section className="panel cream roadmap lesson-page">
        <div className="roadmap-topbar">
          <h2 className="roadmap-title">학습 상세보기</h2>
          <div className="roadmap-topbar-controls">
            <button type="button" className="lesson-delete-button" onClick={() => deleteCourse(course)} disabled={deleting}>
              🗑 과목 삭제
            </button>
            <button type="button" className="roadmap-back" onClick={() => setCourseKey(null)}>
              ← 과목 목록
            </button>
          </div>
        </div>
        <header className="lesson-head">
          <p className="lesson-crumb">{course.group}</p>
          <h3 className="lesson-title">{course.name} 강의 계획표</h3>
          <p className="lesson-meta">
            전체 {course.total}차시 · {course.done}차시 완료
            {course.nextDate && ` · 다음 공부 ${shortDate(course.nextDate)}`}
          </p>
          <div className="roadmap-progress-track">
            <div className="roadmap-progress-fill" style={{ width: `${pct}%` }} />
          </div>
        </header>
        {actionError && <p className="roadmap-error">{actionError}</p>}
        {course.overview && <PlanMemo text={course.overview} title="이 계획에 대해" />}
        <p className="lesson-hint">차시를 누르면 학습 목표·따라 하기·핵심 개념·스스로 점검이 담긴 수업 노트가 열려요.</p>

        {course.stages.map((stage, i) => (
          <section key={`${stage.stage}-${i}`} className="lesson-stage">
            <h4 className="lesson-stage-title">
              {i + 1}단계 · {stage.stage}
              <span>
                {stage.todos.filter((t) => t.done).length}/{stage.todos.length}
              </span>
            </h4>
            <ol className="lesson-syllabus">
              {stage.todos.map((t) => (
                <li key={t.id} className={t.done ? 'done' : undefined}>
                  <input
                    type="checkbox"
                    checked={t.done}
                    onChange={() => toggleDone(t)}
                    aria-label={`${t.no}차시 완료`}
                  />
                  <button type="button" className="lesson-syllabus-open" onClick={() => setTodoId(t.id)}>
                    <span className="lesson-no">{t.no}차시</span>
                    <span className="lesson-syllabus-title">{t.title}</span>
                    {t.firstDate && <span className="lesson-syllabus-date">{range(t.firstDate, t.lastDate)}</span>}
                    <span className="lesson-syllabus-go" aria-hidden="true">
                      📖
                    </span>
                  </button>
                  <button
                    type="button"
                    className="lesson-syllabus-delete"
                    onClick={() => deleteTodo(t)}
                    disabled={deleting}
                    aria-label={`${t.no}차시 삭제`}
                    title="이 차시 삭제"
                  >
                    ×
                  </button>
                </li>
              ))}
            </ol>
          </section>
        ))}
      </section>
    )
  }

  // ---------------------------------------------------------------- 1단계: 과목 목록
  const groups = groupCourses(courses)
  return (
    <section className="panel cream roadmap lesson-page">
      <div className="roadmap-topbar">
        <h2 className="roadmap-title">학습 상세보기</h2>
        <div className="roadmap-topbar-controls">
          <button type="button" className="roadmap-back" onClick={onBack}>
            ← 뒤로
          </button>
        </div>
      </div>
      {loadError && <p className="roadmap-error">{loadError}</p>}
      {actionError && <p className="roadmap-error">{actionError}</p>}
      {courses === null ? (
        <p className="roadmap-empty">불러오는 중...</p>
      ) : courses.length === 0 ? (
        <p className="roadmap-empty">
          아직 세운 학습 계획이 없어요. 챗봇에 "백엔드 개발자가 되려면 뭘 준비해야 해?"처럼 물어보거나, 비교분석에서 부족한 기술의 "공부 계획
          세우기", 추천학습에서 학습 계획을 만들면 여기에 과목별로 모여요.
        </p>
      ) : (
        <>
          <p className="lesson-hint">
            과목을 고르면 강의 계획표가, 차시를 고르면 그날 무엇을 어떻게 할지 담긴 수업 노트가 열려요. 필요 없는 과목·차시는 ×로 지울 수
            있고, 캘린더·오늘 할 일에서도 같이 빠져요.
          </p>
          {groups.map((group) => (
            <div key={group.label} className="roadmap-target-list-section">
              <h3 className="roadmap-section-title">{group.label}</h3>
              <ul className="roadmap-target-list">
                {group.courses.map((c) => (
                  <li key={c.key} className="roadmap-target-row">
                    <button type="button" className="roadmap-target-body" onClick={() => openCourse(c.key)}>
                      <span className="roadmap-target-title">
                        {c.kind === 'cert' ? '🎓 ' : ''}
                        {c.name}
                      </span>
                      <span className="roadmap-target-value">
                        {c.complete
                          ? `✅ 전체 ${c.total}차시 완료`
                          : `${c.done}/${c.total}차시 완료${c.nextDate ? ` · 다음 ${shortDate(c.nextDate)}` : ''}`}
                      </span>
                    </button>
                    <button
                      type="button"
                      className="roadmap-target-delete"
                      onClick={() => deleteCourse(c)}
                      disabled={deleting}
                      aria-label={`${c.name} 과목 삭제`}
                      title="과목 삭제"
                    >
                      ×
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </>
      )}
    </section>
  )
}

// 계획 만들 때 적힌 설명(할 일 detail·계획 overview) — 줄 단위, "자료: URL"은 링크로(roadmap.py가 검증된 목록에서만 붙임)
function PlanMemo({ text, title = '계획에 적힌 설명' }) {
  return (
    <div className="lesson-memo">
      <p className="lesson-memo-title">{title}</p>
      {text.split('\n').map((line, i) => {
        const url = line.startsWith('자료: ') ? line.slice(4).trim() : ''
        return (
          <p key={i}>
            {url.startsWith('https://') ? (
              <>
                자료:{' '}
                <a href={url} target="_blank" rel="noreferrer">
                  {url}
                </a>
              </>
            ) : (
              line
            )}
          </p>
        )
      })}
    </div>
  )
}

function Section({ icon, title, children }) {
  return (
    <section className="lesson-section">
      <h4 className="lesson-section-title">
        <span aria-hidden="true">{icon}</span> {title}
      </h4>
      {children}
    </section>
  )
}

// 수업 노트 한 장 — roadmap.py _clean_lesson이 만든 형식. 빈 칸은 그 구역째 숨긴다.
export function LessonNote({ guide }) {
  const g = guide ?? {}
  const project = g.project
  return (
    <article className="lesson-note">
      {g.summary && <p className="lesson-summary">{g.summary}</p>}

      {g.objectives?.length > 0 && (
        <Section icon="🎯" title="학습 목표 — 이 차시가 끝나면">
          <ul className="lesson-list">
            {g.objectives.map((o, i) => (
              <li key={i}>{o}</li>
            ))}
          </ul>
        </Section>
      )}

      {g.connection && (
        <Section icon="🔗" title="왜 배우나요">
          <p>{g.connection}</p>
        </Section>
      )}

      {g.timeline?.length > 0 && (
        <Section icon="⏱" title="수업 진행표">
          <ol className="lesson-timeline">
            {g.timeline.map((t, i) => (
              <li key={i}>
                <span className="lesson-timeline-min">{formatMinutes(t.minutes)}</span>
                <span className="lesson-timeline-text">{t.activity}</span>
              </li>
            ))}
          </ol>
        </Section>
      )}

      {g.steps?.length > 0 && (
        <Section icon="🧭" title="따라 하기">
          <ol className="lesson-steps">
            {g.steps.map((s, i) => (
              <li key={i}>
                <p className="lesson-step-title">
                  <span className="lesson-step-no">{i + 1}</span>
                  {s.title || `${i + 1}단계`}
                </p>
                <p>{s.how}</p>
                {s.example && <pre className="lesson-code">{s.example}</pre>}
                {s.verify && <p className="lesson-verify">✔ 확인: {s.verify}</p>}
              </li>
            ))}
          </ol>
        </Section>
      )}

      {g.concepts?.length > 0 && (
        <Section icon="💡" title="핵심 개념">
          <dl className="lesson-concepts">
            {g.concepts.map((c, i) => (
              <div key={i}>
                <dt>{c.term}</dt>
                <dd>{c.explain}</dd>
              </div>
            ))}
          </dl>
        </Section>
      )}

      {project && (
        <Section icon="🚀" title={`프로젝트 설계 — ${project.title}`}>
          {project.goal && <p>{project.goal}</p>}
          {project.features?.length > 0 && (
            <>
              <p className="lesson-sub">꼭 넣을 기능</p>
              <ul className="lesson-list">
                {project.features.map((f, i) => (
                  <li key={i}>{f}</li>
                ))}
              </ul>
            </>
          )}
          {project.architecture && (
            <>
              <p className="lesson-sub">구성</p>
              <p>{project.architecture}</p>
            </>
          )}
          {project.structure && (
            <>
              <p className="lesson-sub">폴더 구성 예시</p>
              <pre className="lesson-code">{project.structure}</pre>
            </>
          )}
          {project.milestones?.length > 0 && (
            <>
              <p className="lesson-sub">전체 진행 순서</p>
              <ol className="lesson-list">
                {project.milestones.map((m, i) => (
                  <li key={i}>{m}</li>
                ))}
              </ol>
            </>
          )}
          {project.readme?.length > 0 && (
            <>
              <p className="lesson-sub">README에 꼭 쓸 것</p>
              <ul className="lesson-list">
                {project.readme.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </>
          )}
          {project.pitch && <p className="lesson-pitch">💬 이력서·면접에서는: “{project.pitch}”</p>}
        </Section>
      )}

      {(g.deliverable || g.doneWhen?.length > 0) && (
        <Section icon="✅" title="결과물과 완료 기준">
          {g.deliverable && (
            <p>
              <b>남길 결과물:</b> {g.deliverable}
            </p>
          )}
          {g.doneWhen?.length > 0 && (
            <ul className="lesson-checklist">
              {g.doneWhen.map((d, i) => (
                <li key={i}>{d}</li>
              ))}
            </ul>
          )}
        </Section>
      )}

      {g.selfCheck?.length > 0 && (
        <Section icon="🤔" title="스스로 점검 (면접 대비)">
          <ul className="lesson-quiz">
            {g.selfCheck.map((q, i) => (
              <li key={i}>
                <details>
                  <summary>
                    Q{i + 1}. {q.question}
                  </summary>
                  {q.hint && <p>힌트: {q.hint}</p>}
                </details>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {g.pitfalls?.length > 0 && (
        <Section icon="⚠️" title="자주 막히는 점">
          <ul className="lesson-pitfalls">
            {g.pitfalls.map((p, i) => (
              <li key={i}>
                <b>{p.problem}</b>
                {p.fix && <span> → {p.fix}</span>}
              </li>
            ))}
          </ul>
        </Section>
      )}

      {(g.extension || g.next) && (
        <Section icon="➡️" title="더 해보기 · 다음 차시">
          {g.extension && <p>➕ {g.extension}</p>}
          {g.next && <p>📌 {g.next}</p>}
        </Section>
      )}

      {(g.keywords?.length > 0 || g.resource) && (
        <Section icon="🔎" title="찾아볼 곳">
          {g.resource && (
            <p>
              공식 문서:{' '}
              <a href={g.resource} target="_blank" rel="noreferrer">
                {g.resource}
              </a>
            </p>
          )}
          {g.keywords?.length > 0 && (
            <p className="lesson-keywords">
              {g.keywords.map((k) => (
                <span key={k}>{k}</span>
              ))}
            </p>
          )}
        </Section>
      )}
      <p className="lesson-footnote">AI가 만든 수업 노트예요. 명령어·설정은 공식 문서와 함께 확인하세요.</p>
    </article>
  )
}
