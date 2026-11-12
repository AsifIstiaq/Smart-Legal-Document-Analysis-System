import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { errMsg } from '../services/api'
import { Disclaimer } from '../components/ui'

export default function Login() {
  const { user, login } = useAuth()
  const nav = useNavigate(), loc = useLocation()
  const [f, setF] = useState({ email: '', password: '' })
  const [err, setErr] = useState(''), [busy, setBusy] = useState(false)
  if (user) { nav(loc.state?.from || '/', { replace: true }); return null }
  const submit = async (e) => {
    e.preventDefault(); setErr('')
    if (!f.email.trim() || !f.password) return setErr('Enter your email and password.')
    setBusy(true)
    try { await login(f.email.trim(), f.password); nav(loc.state?.from || '/', { replace: true }) }
    catch (x) { setErr(errMsg(x)) } finally { setBusy(false) }
  }
  return (
    <div className="auth-wrap">
      <form className="auth-card" onSubmit={submit} noValidate>
        <div className="auth-logo">⚖️</div><h1>Welcome back</h1><p className="muted">Sign in to the Smart Legal Document Analysis System</p>
        {err && <div className="alert alert-error" role="alert">{err}</div>}
        <label>Email<input type="email" autoComplete="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} autoFocus /></label>
        <label>Password<input type="password" autoComplete="current-password" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></label>
        <button className="btn btn-primary btn-block" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
        <p className="center muted">No account? <Link to="/register">Create one</Link></p>
        <Disclaimer />
      </form>
    </div>
  )
}
