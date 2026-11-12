import { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Disclaimer } from '../components/ui'

const NAV = [
  ['/', '📊', 'Dashboard', true], ['/documents', '📁', 'My Documents'], ['/documents/upload', '⬆️', 'Upload Document'],
  ['/compare', '🔀', 'Compare Documents'], ['/search', '🔍', 'Intelligent Search'], ['/history', '🕑', 'Analysis History'], ['/profile', '👤', 'Profile'],
]

export default function AppLayout() {
  const { user, logout } = useAuth()
  const nav = useNavigate()
  const [open, setOpen] = useState(false)
  return (
    <div className="shell">
      <aside className={`sidebar ${open ? 'open' : ''}`}>
        <div className="brand">⚖️ <span>Smart Legal<br />Analysis</span></div>
        <nav onClick={() => setOpen(false)}>
          {NAV.map(([to, ico, label, end]) => (
            <NavLink key={to} to={to} end={end || to === '/documents/upload'} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <span aria-hidden>{ico}</span> {label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot">
          <div className="who"><div className="avatar">{user.name[0].toUpperCase()}</div><div><strong>{user.name}</strong><div className="muted small">{user.email}</div></div></div>
          <button className="btn btn-block" onClick={async () => { await logout(); nav('/login') }}>Log out</button>
          <div className="offline-pill">● Offline processing — files stay on this machine</div>
        </div>
      </aside>
      <div className="main">
        <header className="topbar"><button className="burger" onClick={() => setOpen(!open)} aria-label="Toggle menu">☰</button><span className="topbar-title">Smart Legal Document Analysis System</span></header>
        <main className="content"><Outlet /></main>
        <footer className="footer"><Disclaimer /></footer>
      </div>
    </div>
  )
}
