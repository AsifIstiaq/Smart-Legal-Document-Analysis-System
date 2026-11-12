import { useState } from 'react'
import { AuthAPI, errMsg } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { PageHeader } from '../components/ui'
import { fmtDate } from '../utils/format'

export default function Profile() {
  const { user, setUser } = useAuth(), toast = useToast()
  const [p, setP] = useState({ name: user.name, email: user.email }), [pw, setPw] = useState({ current: '', next: '', confirm: '' })
  const [busy, setBusy] = useState(false), [e1, setE1] = useState(''), [e2, setE2] = useState('')
  const saveProfile = async (ev) => {
    ev.preventDefault(); setE1('')
    if (p.name.trim().length < 2) return setE1('Name must be at least 2 characters.')
    setBusy(true)
    try { const d = await AuthAPI.updateProfile({ name: p.name.trim(), email: p.email.trim() }); setUser(d.user); toast.success('Profile updated') } catch (x) { setE1(errMsg(x)) } finally { setBusy(false) }
  }
  const savePw = async (ev) => {
    ev.preventDefault(); setE2('')
    if (pw.next.length < 8 || !/[A-Za-z]/.test(pw.next) || !/\d/.test(pw.next)) return setE2('New password needs 8+ characters with a letter and a digit.')
    if (pw.next !== pw.confirm) return setE2('New passwords do not match.')
    setBusy(true)
    try { await AuthAPI.updateProfile({ current_password: pw.current, new_password: pw.next }); toast.success('Password changed'); setPw({ current: '', next: '', confirm: '' }) } catch (x) { setE2(errMsg(x)) } finally { setBusy(false) }
  }
  return (
    <>
      <PageHeader title="User Profile" subtitle={`Member since ${fmtDate(user.created_at)}`} />
      <div className="grid-2">
        <form className="card" onSubmit={saveProfile}><h2>Profile details</h2>{e1 && <div className="alert alert-error">{e1}</div>}
          <label>Name<input value={p.name} onChange={(e) => setP({ ...p, name: e.target.value })} /></label>
          <label>Email<input type="email" value={p.email} onChange={(e) => setP({ ...p, email: e.target.value })} /></label>
          <button className="btn btn-primary" disabled={busy}>Save changes</button></form>
        <form className="card" onSubmit={savePw}><h2>Change password</h2>{e2 && <div className="alert alert-error">{e2}</div>}
          <label>Current password<input type="password" autoComplete="current-password" value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} /></label>
          <label>New password<input type="password" autoComplete="new-password" value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} /></label>
          <label>Confirm new password<input type="password" autoComplete="new-password" value={pw.confirm} onChange={(e) => setPw({ ...pw, confirm: e.target.value })} /></label>
          <button className="btn btn-primary" disabled={busy}>Update password</button></form>
      </div>
    </>
  )
}
