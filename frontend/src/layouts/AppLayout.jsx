import { useEffect, useRef, useState } from "react";
import {
  Link,
  NavLink,
  Outlet,
  useLocation,
  useMatch,
  useNavigate,
} from "react-router-dom";
import {
  ChevronDown,
  FolderOpen,
  GitCompare,
  History,
  Landmark,
  LayoutDashboard,
  LogOut,
  Lock,
  Menu,
  Search,
  Upload,
  UserRound,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { Disclaimer } from "../components/ui";
import { BrandMark } from "../components/Brand";

// Sidebar groups. Every entry points at a route that already exists in App.jsx.
const GROUPS = [
  [
    "Workspace",
    [
      ["/", LayoutDashboard, "Dashboard"],
      ["/documents", FolderOpen, "My Documents"],
      ["/documents/upload", Upload, "Upload Document"],
    ],
  ],
  [
    "Analysis",
    [
      ["/compare", GitCompare, "Compare Documents"],
      ["/search", Search, "Intelligent Search"],
      ["/legal", Landmark, "Labour Law Corpus"],
    ],
  ],
  ["Activity", [["/history", History, "Analysis History"]]],
  ["Preferences", [["/profile", UserRound, "Profile"]]],
];

const DOC_TABS = {
  clauses: "Clauses",
  legal: "Labour law",
  summary: "Summary",
  analysis: "Analysis details",
};

/** Breadcrumb trail derived from the URL. Each item is [label, link?]. */
function crumbsFor(pathname, docTitle) {
  const seg = pathname.split("/").filter(Boolean);
  const base = [["Workspace", "/"]];
  switch (seg[0]) {
    case undefined:
      return [...base, ["Dashboard"]];
    case "documents": {
      if (!seg[1]) return [...base, ["My Documents"]];
      if (seg[1] === "upload")
        return [...base, ["My Documents", "/documents"], ["Upload Document"]];
      const tab = DOC_TABS[seg[2]];
      return [
        ...base,
        ["My Documents", "/documents"],
        [docTitle || "Document", tab ? `/documents/${seg[1]}` : undefined],
        ...(tab ? [[tab]] : []),
      ];
    }
    case "compare":
      return [...base, ["Compare Documents"]];
    case "search":
      return [...base, ["Intelligent Search"]];
    case "legal":
      return [...base, ["Labour Law Corpus"]];
    case "history":
      return [...base, ["Analysis History"]];
    case "profile":
      return [...base, ["Profile"]];
    default:
      return base;
  }
}

export default function AppLayout() {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const [menu, setMenu] = useState(false);
  const [docTitle, setDocTitle] = useState("");
  const menuRef = useRef();
  const docMatch = useMatch("/documents/:id/*");
  const wide = !!docMatch && docMatch.params.id !== "upload";

  useEffect(() => {
    if (!menu) return;
    const away = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target))
        setMenu(false);
    };
    const esc = (e) => e.key === "Escape" && setMenu(false);
    document.addEventListener("mousedown", away);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("mousedown", away);
      document.removeEventListener("keydown", esc);
    };
  }, [menu]);

  const crumbs = crumbsFor(pathname, docTitle);
  const doLogout = async () => {
    await logout();
    nav("/login");
  };

  return (
    <div className="shell">
      <aside
        className={`sidebar ${open ? "open" : ""}`}
        aria-label="Workspace navigation"
      >
        <Link to="/" className="sidebar-brand" onClick={() => setOpen(false)}>
          <BrandMark />
          <div>
            <div className="brand-name">Smart Legal Analysis</div>
            <div className="brand-sub">Document workspace</div>
          </div>
        </Link>
        <nav className="sidebar-scroll" onClick={() => setOpen(false)}>
          {GROUPS.map(([title, items]) => (
            <div key={title}>
              <div className="nav-group-title">{title}</div>
              {items.map(([to, Ico, label]) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === "/" || to === "/documents/upload"}
                  className={({ isActive }) =>
                    `nav-link ${(to === "/documents" ? isActive && !pathname.startsWith("/documents/upload") : isActive) ? "active" : ""}`
                  }
                >
                  <Ico size={18} aria-hidden />
                  {label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
      </aside>
      {open && (
        <div
          className="sidebar-backdrop"
          onClick={() => setOpen(false)}
          aria-hidden
        />
      )}
      <div className="main">
        <header className="topbar">
          <button
            className="burger"
            onClick={() => setOpen(!open)}
            aria-label="Toggle menu"
            aria-expanded={open}
          >
            <Menu size={20} />
          </button>
          <ol className="crumbs" aria-label="Breadcrumb">
            {crumbs.map(([label, to], i) => (
              <li key={i}>
                {to && i < crumbs.length - 1 ? (
                  <Link to={to}>{label}</Link>
                ) : (
                  <span
                    aria-current={i === crumbs.length - 1 ? "page" : undefined}
                  >
                    {label}
                  </span>
                )}
              </li>
            ))}
          </ol>
          <div className="user-menu" ref={menuRef}>
            <button
              className="user-btn"
              onClick={() => setMenu(!menu)}
              aria-haspopup="menu"
              aria-expanded={menu}
            >
              <span className="avatar">{user.name[0].toUpperCase()}</span>
              <span className="user-name">{user.name}</span>
              <ChevronDown size={14} aria-hidden />
            </button>
            {menu && (
              <div className="menu" role="menu">
                <div className="menu-who">
                  <strong>{user.name}</strong>
                  <span>{user.email}</span>
                </div>
                <Link
                  className="menu-item"
                  role="menuitem"
                  to="/profile"
                  onClick={() => setMenu(false)}
                >
                  <UserRound size={16} aria-hidden />
                  Profile
                </Link>
                <button
                  className="menu-item"
                  role="menuitem"
                  onClick={doLogout}
                >
                  <LogOut size={16} aria-hidden />
                  Log out
                </button>
              </div>
            )}
          </div>
        </header>
        <main className={`content ${wide ? "content--wide" : ""}`}>
          <Outlet context={{ setDocTitle }} />
        </main>
        <footer className={`footer ${wide ? "footer--wide" : ""}`}>
          <Disclaimer />
        </footer>
      </div>
    </div>
  );
}
