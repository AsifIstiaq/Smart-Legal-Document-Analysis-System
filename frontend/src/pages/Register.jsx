import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { errMsg } from '../services/api'
import { useToast } from '../context/ToastContext'
import { Disclaimer } from '../components/ui'

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/

export default function Register() {
  const { register } = useAuth()
  const nav = useNavigate(), toast = useToast()
  const [f, setF] = useState({ name: '', email: '', password: '', confirm: '' })
  const [errs, setErrs] = useState({}), [err, setErr] = useState(''), [busy, setBusy] = useState(false)
  const validate = () => {
    const e = {}
    if (f.name.trim().length < 2) e.name = 'Enter your name (at least 2 characters).'
    if (!EMAIL.test(f.email.trim())) e.email = 'Enter a valid email address.'
    if (f.password.length < 8 || !/[A-Za-z]/.test(f.password) || !/\d/.test(f.password)) e.password = 'At least 8 characters with a letter and a digit.'
    if (f.confirm !== f.password) e.confirm = 'Passwords do not match.'
    return e
  }
  const submit = async (ev) => {
    ev.preventDefault(); setErr('')
    const e = validate(); setErrs(e); if (Object.keys(e).length) return
    setBusy(true)
    try { await register(f.name.trim(), f.email.trim(), f.password); toast.success('Account created. Welcome!'); nav('/', { replace: true }) }
    catch (x) { setErr(errMsg(x)) } finally { setBusy(false) }
  }
  const field = (k, label, type = 'text', ac) => (
    <label>{label}<input type={type} autoComplete={ac} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} className={errs[k] ? 'invalid' : ''} />
      {errs[k] && <span className="field-err">{errs[k]}</span>}</label>
  )
  return (
    <div className="auth-wrap">
      <form className="auth-card" onSubmit={submit} noValidate>
        <div className="auth-logo">⚖️</div><h1>Create your account</h1><p className="muted">Your account is stored in the local PostgreSQL database.</p>
        {err && <div className="alert alert-error" role="alert">{err}</div>}
        {field('name', 'Full name', 'text', 'name')}{field('email', 'Email', 'email', 'email')}
        {field('password', 'Password', 'password', 'new-password')}{field('confirm', 'Confirm password', 'password', 'new-password')}
        <button className="btn btn-primary btn-block" disabled={busy}>{busy ? 'Creating…' : 'Register'}</button>
        <p className="center muted">Already registered? <Link to="/login">Sign in</Link></p>
        <Disclaimer />
      </form>
    </div>
  )
}
