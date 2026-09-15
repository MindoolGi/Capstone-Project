import { useState } from 'react'
import Login from './pages/Login.jsx'
import Signup from './pages/Signup.jsx'
import Dashboard from './pages/Dashboard.jsx'

export default function App() {
  const [screen, setScreen] = useState('login') // 'login' | 'signup' | 'dashboard'

  if (screen === 'dashboard') return <Dashboard />

  if (screen === 'signup') {
    return (
      <Signup
        onSuccess={() => setScreen('dashboard')}
        onBackToLogin={() => setScreen('login')}
      />
    )
  }

  return (
    <Login
      onSuccess={() => setScreen('dashboard')}
      onGoToSignup={() => setScreen('signup')}
    />
  )
}
