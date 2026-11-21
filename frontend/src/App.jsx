import { useEffect, useState } from 'react'
import { supabase } from './supabaseClient'
import Start, { IntroBackdrop } from './pages/Start.jsx'
import Login from './pages/Login.jsx'
import Signup from './pages/Signup.jsx'
import FindPassword from './pages/FindPassword.jsx'
import Dashboard from './pages/Dashboard.jsx'
import { setNavOwner, useNavLayer } from './navHistory.js'

// 이 두 화면은 진행 중에 verifyOtp가 임시 세션을 만드는데, 폼이 끝나기 전에
// 대시보드로 보내면 안 되니 세션 유무와 상관없이 그대로 붙잡아둔다.
const AUTH_FLOW_VIEWS = ['signup', 'find-password']

export default function App() {
  // undefined = 세션 확인 중, null = 로그아웃 상태, 객체 = 로그인 상태
  const [session, setSession] = useState(undefined)
  // 'start'(로그인 전 첫 화면) | 'login' | 'signup' | 'find-password'
  // 이미 로그인된 세션이 있으면 view와 상관없이 바로 Dashboard로 간다(아래 라우팅 참고).
  const [view, setView] = useState('start')
  // find-password에 로그인 전(Login)에서 왔는지, 로그인 후(MyPage)에서 왔는지 구분.
  // 코드 인증 순간 임시 세션이 생기는데, 이걸 구분 안 하면 로그인 전에 들어와서
  // 코드만 확인하고 뒤로가기를 눌러도 세션이 생겨버려서 대시보드로 새버리는 문제가 있다.
  const [findPasswordFrom, setFindPasswordFrom] = useState('login')
  // 로그인 상태(마이페이지)에서 비밀번호 변경으로 들어왔을 때, FindPassword의 이메일 칸을
  // 본인 계정으로 고정하기 위한 값 — 안 그러면 실수로 다른 이메일을 입력해서 세션이
  // 엉뚱한 계정으로 바뀌어버릴 수 있다.
  const [changePasswordEmail, setChangePasswordEmail] = useState('')
  // 대시보드 내부 화면('home' | 'mypage'). Dashboard가 아니라 여기 두는 이유는,
  // 비밀번호 변경 갔다 오는 동안 Dashboard가 통째로 언마운트됐다 다시 마운트되는데,
  // Dashboard 안에 두면 그때 'home'으로 초기화돼서 마이페이지로 못 돌아온다.
  const [dashboardView, setDashboardView] = useState('home')

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session))

    const { data: subscription } = supabase.auth.onAuthStateChange((_event, newSession) => {
      setSession(newSession)
    })
    return () => subscription.subscription.unsubscribe()
  }, [])

  // 로그아웃하면 다음 로그인(다른 계정일 수 있음)이 이전 계정의 화면 위치를 이어받지
  // 않도록 초기화한다 — 안 그러면 A가 "경력 수정"을 보다 로그아웃했을 때, 뒤이어
  // 로그인한 B가 곧바로 그 화면에 떨어지는 계정 간 상태 누수가 생긴다.
  useEffect(() => {
    if (session === null) setDashboardView('home')
  }, [session])

  // 브라우저 뒤로가기(2026-11-08, navHistory.js) — 로그인 전 화면 이동도 방문 기록 스택에 쌓는다.
  // 사용자 id는 그릴 때마다 넘겨서(자식 화면의 복원보다 먼저) 다른 계정의 화면 기록을 건너뛰게 한다.
  setNavOwner(session?.user?.id ?? null)
  useNavLayer('a', view, setView, { def: 'start' })

  if (session === undefined) return null // 세션 확인 중엔 깜빡임 방지용으로 아무것도 안 그린다

  if (AUTH_FLOW_VIEWS.includes(view)) {
    if (view === 'signup') {
      // 로그인 화면과 같은 배경(2026-11-17) — 아래 맨 끝 return과 같은 모양(Fragment 안 첫 번째가 IntroBackdrop)이라
      // React가 배경 요소를 그대로 재사용해서 로그인 ↔ 회원가입을 오갈 때 배경이 바뀌거나 깜빡이지 않고 카드만 새로 열린다.
      return (
        <>
          <IntroBackdrop />
          <Signup onDone={() => setView('login')} />
        </>
      )
    }
    return (
      <FindPassword
        // FindPassword는 인증번호 확인~비밀번호 변경을 ephemeralAuthClient(메인 로그인 세션과
        // 분리된 임시 클라이언트)로 처리해서, 취소해도 여기서 따로 signOut할 메인 세션이 없다.
        // 로그인 전에 들어왔으면 세션이 null이라 아래 라우팅 규칙대로 Login으로, 마이페이지에서
        // 들어왔으면 기존 세션이 그대로 살아있어 Dashboard로 자연스럽게 돌아간다.
        onBack={() => setView('login')}
        onDone={() => setView('login')}
        lockedEmail={findPasswordFrom === 'mypage' ? changePasswordEmail : undefined}
      />
    )
  }

  if (session) {
    return (
      <Dashboard
        view={dashboardView}
        onViewChange={setDashboardView}
        onChangePassword={(email) => {
          // 비밀번호 변경 화면을 따로 안 만들고, 로그인 상태여도 우리가 이미 만든
          // "비밀번호 찾기"(이메일 인증 후 재설정) 흐름을 그대로 재사용한다.
          // 로그아웃은 여기서 미리 하지 않는다 — FindPassword가 실제로 비밀번호를
          // 바꾸는 데 성공했을 때만 자체적으로 로그아웃한다. 그래야 중간에 뒤로가기를
          // 눌러도 로그인 화면이 아니라 원래 대시보드로 돌아간다.
          setFindPasswordFrom('mypage')
          setChangePasswordEmail(email ?? '')
          setView('find-password')
        }}
      />
    )
  }
  // 시작 화면 ↔ 로그인 화면은 배경(IntroBackdrop)을 같은 자리에 두고 안쪽 화면만 바꾼다 —
  // React가 배경 요소를 그대로 재사용해서 전환할 때 배경이 다시 그려지며 깜빡이지 않는다.
  return (
    <>
      <IntroBackdrop />
      {view === 'start' ? (
        <Start onStart={() => setView('login')} />
      ) : (
        <Login
          onSignupClick={() => setView('signup')}
          onFindPasswordClick={() => {
            setFindPasswordFrom('login')
            setView('find-password')
          }}
        />
      )}
    </>
  )
}
