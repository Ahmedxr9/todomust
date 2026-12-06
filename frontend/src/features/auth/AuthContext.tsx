import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { api, hasAccessToken, setAccessToken } from "@/lib/api";
import { setLanguage, isSupportedLocale, type SupportedLocale } from "@/lib/i18n";
import type { Locale, User } from "@/lib/types";

type AuthStatus = "loading" | "authenticated" | "anonymous";

interface AuthContextValue {
  user: User | null;
  status: AuthStatus;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    password: string;
    display_name?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  updateLocale: (locale: Locale) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<AuthStatus>("loading");

  useEffect(() => {
    let cancelled = false;

    async function bootstrap() {
      try {
        const me = await api.me();
        if (cancelled) return;
        setUser(me);
        setStatus("authenticated");
        if (isSupportedLocale(me.locale)) setLanguage(me.locale);
      } catch {
        if (cancelled) return;
        setAccessToken(null);
        setUser(null);
        setStatus("anonymous");
      }
    }

    void bootstrap();
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    await api.login(email, password);
    const me = await api.me();
    setUser(me);
    setStatus("authenticated");
    if (isSupportedLocale(me.locale)) setLanguage(me.locale);
  }, []);

  const register = useCallback(
    async (payload: { email: string; password: string; display_name?: string }) => {
      await api.register(payload);
      await api.login(payload.email, payload.password);
      const me = await api.me();
      setUser(me);
      setStatus("authenticated");
      if (isSupportedLocale(me.locale)) setLanguage(me.locale);
    },
    [],
  );

  const logout = useCallback(async () => {
    try {
      await api.logout();
    } finally {
      setAccessToken(null);
      setUser(null);
      setStatus("anonymous");
    }
  }, []);

  const updateLocale = useCallback(async (locale: Locale) => {
    setLanguage(locale as SupportedLocale);
    if (!hasAccessToken()) return;
    try {
      const updated = await api.updateLocale(locale);
      setUser(updated);
    } catch {
      // The language switch still applies locally if the profile update fails.
    }
  }, []);

  const value = useMemo(
    () => ({ user, status, login, register, logout, updateLocale }),
    [user, status, login, register, logout, updateLocale],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
