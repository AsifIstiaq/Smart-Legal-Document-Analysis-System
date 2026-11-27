/** Legal-document mark: a folded sheet with a highlighted clause. Presentation only. */
export function BrandMark({ size = 32, icon = 18 }) {
  return (
    <span className="brand-mark" style={{ width: size, height: size }} aria-hidden>
      <svg width={icon} height={icon} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="miter">
        <path d="M6 3h8.5L19 7.5V21H6z" />
        <path d="M14 3v5h5" />
        <path d="M9 12.5h7M9 16.5h4" strokeWidth="1.5" />
        <path d="M9 9h3" strokeWidth="2.4" />
      </svg>
    </span>
  )
}
