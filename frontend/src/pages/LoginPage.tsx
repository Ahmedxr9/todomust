import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { Alert, Button, Card, Field, Input } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthContext";
import { ApiError } from "@/lib/api";

export function LoginPage() {
  const { t } = useTranslation(["auth", "contact"]);
  const { status, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (status === "authenticated") {
    return <Navigate to="/" replace />;
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
      const from = (location.state as { from?: string } | null)?.from;
      navigate(from && from !== "/login" ? from : "/", { replace: true });
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : t("failed"));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-brand-50 via-slate-50 to-slate-100 px-4 py-10">
      <div className="w-full max-w-md">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-600 text-xl font-bold text-white">
            T
          </div>
          <h1 className="text-2xl font-semibold text-slate-900">TodoMust</h1>
          <p className="mt-1 text-sm text-slate-500">
            Plan it. Do it. See the difference.
          </p>
        </div>

        <Card className="p-6">
          <h2 className="text-lg font-semibold text-slate-900">{t("login.title")}</h2>
          <p className="mt-1 text-sm text-slate-500">{t("login.subtitle")}</p>

          <form className="mt-5 space-y-4" onSubmit={handleSubmit}>
            {error ? <Alert tone="danger">{error}</Alert> : null}

            <Field label={t("login.email")}>
              <Input
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
              />
            </Field>

            <Field label={t("login.password")}>
              <Input
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            </Field>

            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting ? t("login.submitting") : t("login.submit")}
            </Button>
          </form>

          <p className="mt-5 text-center text-sm text-slate-500">
            {t("login.noAccount")}{" "}
            <Link to="/register" className="font-medium text-brand-600 hover:text-brand-700">
              {t("login.registerLink")}
            </Link>
          </p>
        </Card>

        <p className="mt-4 text-center text-xs text-slate-400">
          Demo admin: admin@todomust.dev · admin12345
        </p>
        <p className="mt-2 text-center text-sm">
          <Link to="/contact" className="font-medium text-brand-600 hover:text-brand-700">
            {t("contact:title")}
          </Link>
        </p>
      </div>
    </div>
  );
}
