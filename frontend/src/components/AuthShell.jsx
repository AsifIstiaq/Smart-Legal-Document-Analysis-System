import { Lock, ShieldCheck, FileText } from 'lucide-react'
import { BrandMark } from './Brand'

/** Split-screen frame shared by Login and Register: burgundy brand side, warm form side. */
export default function AuthShell({ children }) {
  return (
    <div className="auth">
      <aside className="auth-brand">
        <div className="auth-body">
          <div className="brand-row"><BrandMark />Smart Legal Analysis</div>
        </div>
        <div className="auth-art-zone"><svg className="auth-art" viewBox="0 0 340 330" fill="none" aria-hidden>
          <rect x="70" y="8" width="250" height="300" stroke="rgba(255,255,255,.14)" />
          <path d="M40 30h190l50 50v250H40z" fill="rgba(255,255,255,.05)" stroke="rgba(255,255,255,.3)" />
          <path d="M230 30v50h50" stroke="rgba(255,255,255,.3)" />
          <g stroke="rgba(255,255,255,.28)" strokeWidth="3">
            <path d="M68 118h110M68 144h190M68 170h160" />
            <path d="M68 262h190M68 288h120" />
          </g>
          <rect x="62" y="194" width="206" height="46" fill="#B99A68" fillOpacity=".28" />
          <rect x="62" y="194" width="3" height="46" fill="#B99A68" />
          <g stroke="rgba(255,255,255,.55)" strokeWidth="3"><path d="M78 210h170M78 226h132" /></g>
        </svg></div>
        <div className="auth-body">
          <p className="auth-system">Smart Legal Document Analysis System</p>
          <h1>Intelligent Legal Document Analysis. Private by Design.</h1>
          <p className="auth-desc">Analyze, organize, compare, and explore your legal documents through locally processed NLP and machine-learning techniques.</p>
          <ul className="auth-points">
            <li><Lock size={16} aria-hidden />Local document processing</li>
            <li><ShieldCheck size={16} aria-hidden />No external AI service required after setup</li>
            <li><FileText size={16} aria-hidden />Private document workspace</li>
          </ul>
        </div>

      </aside>
      <main className="auth-panel">{children}</main>
    </div>
  )
}
