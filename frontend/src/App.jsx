import { useState } from 'react'
import Login from './pages/Login.jsx'
import Dashboard from './pages/Dashboard.jsx'

export default function App() {
  const [loggedIn, setLoggedIn] = useState(false)

  if (!loggedIn) return <Login onSuccess={() => setLoggedIn(true)} />
  return <Dashboard />
}
