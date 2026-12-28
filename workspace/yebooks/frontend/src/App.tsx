import type { ReactNode } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes, useNavigate } from "react-router-dom";

import { AuthProvider, ROLE_LABELS, useAuth } from "./auth";
import BookDetailPage from "./pages/BookDetailPage";
import BooksPage from "./pages/BooksPage";
import LoginPage from "./pages/LoginPage";
import PrintingsPage from "./pages/PrintingsPage";

function TopBar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  if (!user) return null;
  return (
    <header className="topbar">
      <div className="brand">页间书局 · 出版后台</div>
      <nav className="nav">
        <Link to="/books" data-testid="nav-books">书目</Link>
        <Link to="/printings" data-testid="nav-printings">印次</Link>
      </nav>
      <div className="identity">
        <span>
          {user.displayName}（{ROLE_LABELS[user.role] ?? user.role}）
        </span>
        <button
          type="button"
          className="link-button"
          data-testid="nav-logout"
          onClick={async () => {
            await logout();
            navigate("/login");
          }}
        >
          退出登录
        </button>
      </div>
    </header>
  );
}

function Shell({ children }: { children: ReactNode }) {
  return (
    <div className="app-shell">
      <TopBar />
      <main className="content">{children}</main>
    </div>
  );
}

function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="page-loading">正在加载…</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <Shell>{children}</Shell>;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/books" element={<RequireAuth><BooksPage /></RequireAuth>} />
          <Route path="/books/:bookId" element={<RequireAuth><BookDetailPage /></RequireAuth>} />
          <Route path="/printings" element={<RequireAuth><PrintingsPage /></RequireAuth>} />
          <Route path="/" element={<Navigate to="/books" replace />} />
          <Route path="*" element={<Navigate to="/books" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
