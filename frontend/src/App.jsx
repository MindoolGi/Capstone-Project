import { useEffect, useState } from 'react'
import { supabase } from './supabaseClient'
import Login from './pages/Login.jsx'
import Signup from './pages/Signup.jsx'
import FindPassword from './pages/FindPassword.jsx'
import Dashboard from './pages/Dashboard.jsx'

// 이 두 화면은 진행 중에 verifyOtp가 임시 세션을 만드는데, 폼이 끝나기 전에
// 대시보드로 보내면 안 되니 세션 유무와 상관없이 그대로 붙잡아둔다.
const AUTH_FLOW_VIEWS = ['signup', 'find-password']

export default function App() {
  // undefined = 세션 확인 중, null = 로그아웃 상태, 객체 = 로그인 상태
  const [session, setSession] = useState(undefined)
  const [view, setView] = useState('login') // 'login' | 'signup' | 'find-password'
  // find-password에 로그인 전(Login)에서 왔는지, 로그인 후(MyPage)에서 왔는지 구분.
  // 코드 인증 순간 임시 세션이 생기는데, 이걸 구분 안 하면 로그인 전에 들어와서
  // 코드만 확인하고 뒤로가기를 눌러도 세션이 생겨버려서 대시보드로 새버리는 문제가 있다.
  const [findPasswordFrom, setFindPasswordFrom] = useState('login')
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

  if (session === undefined) return null // 세션 확인 중엔 깜빡임 방지용으로 아무것도 안 그린다

  if (AUTH_FLOW_VIEWS.includes(view)) {
    if (view === 'signup') {
      return <Signup onDone={() => setView('login')} />
    }
    return (
      <FindPassword
        onBack={async () => {
          if (findPasswordFrom === 'login') {
            // 로그인 전에 들어온 흐름이면, 중간에 임시 세션이 생겼더라도 확실히 지우고
            // 로그인 화면으로 보낸다.
            await supabase.auth.signOut()
          }
          // 마이페이지에서 온 흐름이면 로그아웃 없이 그대로 두고, 기존 세션이 살아있으니
          // 아래 라우팅 규칙에 따라 자연스럽게 대시보드로 돌아간다.
          setView('login')
        }}
        onDone={() => setView('login')}
      />
    )
  }

  if (session) {
    return (
      <Dashboard
        view={dashboardView}
        onViewChange={setDashboardView}
        onChangePassword={() => {
          // 비밀번호 변경 화면을 따로 안 만들고, 로그인 상태여도 우리가 이미 만든
          // "비밀번호 찾기"(이메일 인증 후 재설정) 흐름을 그대로 재사용한다.
          // 로그아웃은 여기서 미리 하지 않는다 — FindPassword가 실제로 비밀번호를
          // 바꾸는 데 성공했을 때만 자체적으로 로그아웃한다. 그래야 중간에 뒤로가기를
          // 눌러도 로그인 화면이 아니라 원래 대시보드로 돌아간다.
          setFindPasswordFrom('mypage')
          setView('find-password')
        }}
      />
    )
  }
  return (
    <Login
      onSignupClick={() => setView('signup')}
      onFindPasswordClick={() => {
        setFindPasswordFrom('login')
        setView('find-password')
      }}
    />
  )
}
