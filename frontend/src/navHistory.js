import { useEffect, useRef } from 'react'

// 브라우저 뒤로가기 지원(2026-11-08) — 방문 기록(history)은 스택이다.
//
// 예전엔 화면 전환을 React state로만 해서 스택에 우리 사이트가 한 칸뿐이었고, 뒤로가기를 누르면 그 칸이 빠지며
// 사이트 밖으로 나갔다. 여기서는 화면 state는 그대로 두고:
//   ① 화면이 "앞으로" 바뀌면 history.pushState로 지금 화면 정보(스냅샷)를 한 칸 쌓고(push)
//   ② 뒤로가기(popstate, pop)가 오면 꺼낸 칸의 스냅샷으로 각 화면 state를 되돌린다(restore)
//   ③ 앱 안 "뒤로" 버튼처럼 바로 아래 칸과 같은 화면으로 가는 경우는 push 대신 history.back() — 스택을 하나만 쓴다
//
// 스냅샷 = { i: 스택 위치, owner: 사용자 id, 'a': 로그인 전 화면, 'v': 대시보드 화면, 'v.compare': 비교분석 공고 id, ... }
// 키 이름의 점(.)은 부모-자식 관계다 — 부모('v')가 바뀌면 자식('v.compare' 등)은 지운다(다른 화면으로 가면 그 안의 위치는 의미 없음).
// 'v'로 시작하는 키는 로그인한 사용자 것이라 owner가 지금 사용자와 다른 칸은 건너뛴다(로그아웃 뒤 이전 계정 화면이 보이지 않게).
// 새로고침해도 지금 칸의 스냅샷은 브라우저가 기억해서, 각 화면이 처음 그려질 때 그 위치로 돌아간다.

const layers = new Set() // 지금 화면에 있는 층들 { key, def, value(), restore(v), guard() }
let owner = null
let pendingBack = false // history.back()을 불렀고 popstate를 기다리는 중
let lastFd = null // 마지막으로 보여준 칸(뒤로가기 취소 때 다시 쌓는 용도)
const ENTRIES_KEY = 'fd-nav-entries' // 탭 안에서 본 스냅샷들(위치 i → 스냅샷) — "바로 아래 칸" 비교용

let entries = []
try {
  entries = JSON.parse(sessionStorage.getItem(ENTRIES_KEY) || '[]')
} catch {
  entries = []
}

const isUserKey = (k) => k === 'v' || k.startsWith('v.')
const isDescendant = (k, key) => k.startsWith(key + '.')
const valueOf = (fd, key, def) => (fd && Object.prototype.hasOwnProperty.call(fd, key) ? fd[key] : def)

function current() {
  return window.history.state?.fd ?? null
}

function remember(fd) {
  entries[fd.i] = fd
  try {
    sessionStorage.setItem(ENTRIES_KEY, JSON.stringify(entries.slice(0, fd.i + 1)))
  } catch {
    // 저장 공간이 막혀 있으면 "바로 아래 칸" 비교만 못 함 — 뒤로가기 자체는 동작
  }
}

function write(fd, mode) {
  const state = { ...(window.history.state || {}), fd }
  if (mode === 'push') {
    window.history.pushState(state, '')
    entries.length = fd.i // 앞으로가기 기록은 버려진다
  } else {
    window.history.replaceState(state, '')
  }
  remember(fd)
  lastFd = fd
}

if (current()) lastFd = current()
else write({ i: 0 }, 'replace')

// 화면 위치만 비교(i는 빼고) — 같은 화면이면 같은 문자열
function screenKey(fd) {
  const rest = Object.keys(fd)
    .filter((k) => k !== 'i')
    .sort()
    .map((k) => [k, fd[k]])
  return JSON.stringify(rest)
}

function hasUserKeys(fd) {
  return Object.keys(fd).some(isUserKey)
}

function ownedByOther(fd) {
  return hasUserKeys(fd) && fd.owner !== owner
}

function withValue(fd, key, value, def) {
  const next = {}
  for (const [k, v] of Object.entries(fd)) {
    if (k === 'i' || k === 'owner' || k === key || isDescendant(k, key)) continue
    next[k] = v
  }
  if (value !== def) next[key] = value
  if (hasUserKeys(next)) next.owner = owner
  return next
}

// 화면 하나가 key 값을 value로 바꿨을 때 — 스택에 쌓거나, 바로 아래 칸과 같으면 그 칸으로 돌아간다.
function navigate(key, value, def) {
  if (pendingBack) return // 돌아가는 중 — popstate가 오면 스냅샷대로 맞춘다
  const fd = current() ?? { i: 0 }
  if (valueOf(fd, key, def) === value) return
  const next = withValue(fd, key, value, def)
  const below = entries[fd.i - 1]
  if (below && screenKey(below) === screenKey(next)) {
    pendingBack = true
    window.history.back()
    return
  }
  write({ ...next, i: fd.i + 1 }, 'push')
}

window.addEventListener('popstate', (event) => {
  pendingBack = false
  const fd = event.state?.fd
  if (!fd) return // 우리 앱이 쌓은 칸이 아님(해시 링크 등)
  if (ownedByOther(fd)) {
    // 다른 계정(또는 로그아웃 전) 화면 기록 — 보여주지 않고 한 칸 더 뒤로
    window.history.back()
    return
  }
  const ordered = [...layers].sort((a, b) => a.key.split('.').length - b.key.split('.').length)
  const changed = ordered.filter((l) => valueOf(fd, l.key, l.def) !== l.value())
  // 저장 안 한 편집이 있는 화면은 먼저 묻는다(가장 안쪽 화면부터) — 취소하면 꺼낸 칸을 다시 쌓아 제자리
  for (const l of [...changed].reverse()) {
    if (l.guard && !l.guard()) {
      write(lastFd, 'push')
      return
    }
  }
  remember(fd)
  lastFd = fd
  for (const l of changed) l.restore(valueOf(fd, l.key, l.def))
})

/** 로그인한 사용자 id — App이 그릴 때마다 넘긴다. 로그아웃하면 지금 칸에서 사용자 화면 정보를 지운다. */
export function setNavOwner(id) {
  const next = id ?? null
  if (next === owner) return
  const wasLoggedIn = owner !== null
  owner = next
  const fd = current()
  if (wasLoggedIn && fd && hasUserKeys(fd)) {
    const kept = Object.fromEntries(Object.entries(fd).filter(([k]) => !isUserKey(k) && k !== 'owner'))
    write({ ...kept, i: fd.i }, 'replace')
  }
}

/**
 * 화면 하나의 위치(state 값)를 방문 기록 스택과 맞춘다.
 *   key     — 'v', 'v.compare'처럼 점으로 부모-자식을 나타내는 이름
 *   value   — 지금 state 값(바뀌면 스택에 쌓음)
 *   restore — 뒤로가기/새로고침으로 다른 값이 와야 할 때 화면을 그 값으로 되돌리는 함수
 *   def     — 기본 화면 값(스냅샷에 없으면 이 값)
 *   guard   — 이 화면을 떠나도 되는지 묻는 함수(false면 뒤로가기 취소)
 *   ready   — 처음 위치 복원을 미룰 조건(데이터가 준비돼야 열 수 있는 화면)
 */
export function useNavLayer(key, value, restore, { def = null, guard, ready = true } = {}) {
  const live = useRef({})
  live.current = { key, def, value: () => live.current.v, restore, guard, v: value }

  useEffect(() => {
    const layer = {
      key,
      def,
      value: () => live.current.v,
      restore: (v) => live.current.restore(v),
      guard: () => (live.current.guard ? live.current.guard() : true),
    }
    layers.add(layer)
    return () => layers.delete(layer)
  }, [key, def])

  // 처음 그려질 때 — 지금 칸(새로고침, 또는 뒤로가기로 이 화면이 다시 생긴 경우)의 위치로 맞춘다
  const restored = useRef(false)
  useEffect(() => {
    if (restored.current || !ready) return
    restored.current = true
    const fd = current()
    if (!fd || ownedByOther(fd)) return
    const target = valueOf(fd, key, def)
    if (target !== live.current.v) live.current.restore(target)
  }, [ready])

  // 값이 바뀌면 스택과 맞춘다(처음 그릴 땐 안 함 — 위 복원과 겹치지 않게)
  const prev = useRef(value)
  useEffect(() => {
    if (prev.current === value) return
    prev.current = value
    navigate(key, value, def)
  }, [value])
}
