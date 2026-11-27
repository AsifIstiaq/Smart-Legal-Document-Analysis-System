import { createContext, useCallback, useContext, useState } from 'react'
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react'

const Ctx = createContext(null)
export const useToast = () => useContext(Ctx)
const ICON = { success: CheckCircle2, error: AlertCircle, info: Info }

export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const push = useCallback((type, message) => {
    const id = Math.random().toString(36).slice(2)
    setItems((l) => [...l, { id, type, message }])
    setTimeout(() => setItems((l) => l.filter((x) => x.id !== id)), type === 'error' ? 7000 : 4000)
  }, [])
  const api = { success: (m) => push('success', m), error: (m) => push('error', m), info: (m) => push('info', m) }
  return (
    <Ctx.Provider value={api}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((t) => { const Ico = ICON[t.type] || Info; return (
          <div key={t.id} className={`toast toast-${t.type}`}>
            <Ico size={16} aria-hidden />
            <div className="toast-msg">{t.message}</div>
            <button className="toast-x" onClick={() => setItems((l) => l.filter((x) => x.id !== t.id))} aria-label="Dismiss"><X size={14} /></button>
          </div>) })}
      </div>
    </Ctx.Provider>
  )
}
