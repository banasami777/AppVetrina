import { NavLink, useNavigate } from "react-router-dom";

import { logout } from "../services/auth";
import { useAuthStore } from "../stores/authStore";
import type { Role } from "../types";


interface HeaderLink {
  label: string;
  to: string;
}

interface HeaderProps {
  role: Role;
  title: string;
  subtitle: string;
  links: HeaderLink[];
}

export function Header({ role, title, subtitle, links }: HeaderProps) {
  const navigate = useNavigate();
  const profile = useAuthStore((state) => state.profile);
  const refreshToken = useAuthStore((state) => state.refreshToken);
  const clearSession = useAuthStore((state) => state.clearSession);

  async function handleLogout() {
    try {
      if (refreshToken) {
        await logout(refreshToken);
      }
    } catch {
      // Session cleanup is more important than surfacing logout transport errors.
    } finally {
      clearSession();
      navigate("/login", { replace: true });
    }
  }

  const displayName =
    role === "shop"
      ? "shop_name" in (profile || {}) ? profile.shop_name : "Negozio"
      : "full_name" in (profile || {}) ? profile.full_name : "Utente";

  return (
    <header className="mb-6 rounded-[30px] border border-white/70 bg-white/80 px-5 py-5 shadow-[0_20px_60px_rgba(24,33,39,0.08)] backdrop-blur">
      <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.24em] text-clay">
            Prenota Locale
          </p>
          <h1 className="mt-2 text-2xl font-semibold text-ink">{title}</h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-ink/65">{subtitle}</p>
          <p className="mt-3 text-sm font-semibold text-ink">{displayName}</p>
        </div>

        <div className="flex flex-col gap-3 lg:items-end">
          <nav className="flex flex-wrap gap-2">
            {links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                className={({ isActive }) =>
                  `rounded-2xl px-4 py-3 text-sm font-semibold transition ${
                    isActive
                      ? "bg-clay text-white"
                      : "border border-ink/10 bg-white text-ink"
                  }`
                }
              >
                {link.label}
              </NavLink>
            ))}
          </nav>
          <button
            type="button"
            onClick={() => void handleLogout()}
            className="rounded-2xl border border-ink/10 bg-sand px-4 py-3 text-sm font-semibold text-ink"
          >
            Logout
          </button>
        </div>
      </div>
    </header>
  );
}
