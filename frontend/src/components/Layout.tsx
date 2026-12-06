import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { Button } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthContext";
import { api } from "@/lib/api";
import { SUPPORTED_LOCALES, type SupportedLocale } from "@/lib/i18n";
import type { Locale } from "@/lib/types";

const linkBase =
  "rounded-lg px-3 py-1.5 text-sm font-medium transition hover:bg-slate-100 hover:text-slate-900";

function navClass(isActive: boolean): string {
  return `${linkBase} ${isActive ? "bg-brand-50 text-brand-700" : "text-slate-600"}`;
}

export function Layout() {
  const { t, i18n } = useTranslation("common");
  const { user, logout, updateLocale } = useAuth();
  const navigate = useNavigate();

  const unreadQuery = useQuery({
    queryKey: ["notifications", "unread"],
    queryFn: () => api.listNotifications(1, 1),
    refetchInterval: 60000,
  });
  const unread = unreadQuery.data?.unread_count ?? 0;

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  async function handleLocale(event: React.ChangeEvent<HTMLSelectElement>) {
    await updateLocale(event.target.value as Locale);
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-3 px-4 py-3">
          <NavLink to="/" className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-sm font-bold text-white">
              T
            </span>
            <span className="text-lg font-semibold tracking-tight text-slate-900">
              {t("appName")}
            </span>
          </NavLink>

          <nav className="order-3 flex w-full gap-1 overflow-x-auto sm:order-none sm:w-auto">
            <NavLink to="/" end className={({ isActive }) => navClass(isActive)}>
              {t("nav.dashboard")}
            </NavLink>
            <NavLink to="/tasks" className={({ isActive }) => navClass(isActive)}>
              {t("nav.tasks")}
            </NavLink>
            <NavLink to="/schedule" className={({ isActive }) => navClass(isActive)}>
              {t("nav.schedule")}
            </NavLink>
            <NavLink to="/analytics" className={({ isActive }) => navClass(isActive)}>
              {t("nav.analytics")}
            </NavLink>
            <NavLink to="/notifications" className={({ isActive }) => navClass(isActive)}>
              <span className="flex items-center gap-1">
                {t("nav.notifications")}
                {unread > 0 ? (
                  <span className="rounded-full bg-brand-600 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                    {unread}
                  </span>
                ) : null}
              </span>
            </NavLink>
            <NavLink to="/reports" className={({ isActive }) => navClass(isActive)}>
              {t("nav.reports")}
            </NavLink>
            <NavLink to="/contact" className={({ isActive }) => navClass(isActive)}>
              {t("nav.contact")}
            </NavLink>
            {user?.role === "ADMIN" ? (
              <>
                <NavLink to="/admin/users" className={({ isActive }) => navClass(isActive)}>
                  {t("nav.users")}
                </NavLink>
                <NavLink to="/admin/audit" className={({ isActive }) => navClass(isActive)}>
                  {t("nav.audit")}
                </NavLink>
                <NavLink to="/admin/contact" className={({ isActive }) => navClass(isActive)}>
                  {t("nav.inbox")}
                </NavLink>
                <NavLink to="/admin/metrics" className={({ isActive }) => navClass(isActive)}>
                  {t("nav.metrics")}
                </NavLink>
              </>
            ) : null}
          </nav>

          <div className="ml-auto flex items-center gap-2">
            <select
              aria-label={t("language")}
              value={i18n.language.startsWith("ru") ? "ru" : "en"}
              onChange={handleLocale}
              className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-medium text-slate-700 outline-none focus:border-brand-500"
            >
              {SUPPORTED_LOCALES.map((locale: SupportedLocale) => (
                <option key={locale} value={locale}>
                  {locale === "ru" ? "RU" : "EN"}
                </option>
              ))}
            </select>

            {user ? (
              <div className="flex items-center gap-2">
                <div className="hidden text-right sm:block">
                  <div className="text-sm font-medium text-slate-900">{user.display_name}</div>
                  <div className="text-xs text-slate-500">
                    {user.role === "ADMIN" ? "Admin" : "User"}
                  </div>
                </div>
                <Button variant="secondary" size="sm" onClick={handleLogout}>
                  {t("signOut")}
                </Button>
              </div>
            ) : null}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  );
}
