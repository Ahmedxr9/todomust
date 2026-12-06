import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { Alert, Button, Card, Field, Input } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthContext";
import { ApiError } from "@/lib/api";

export function RegisterPage() {
  const { t } = useTranslation("auth");
  const { status, register } = useAuth();
  const navigate = useNavigate();
  const [displayName, setDisplayName] = useState("");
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
      await register({ email, password, display_name: displayName });
      navigate("/", { replace: true });
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : t("failed"));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-brand-50 via-slate-50 to-slate-100 px-4 py-10">
      <div className="w-full max-w-md">
        <Card className="p-6">
          <h1 className="text-lg font-semibold text-slate-900">{t("register.title")}</h1>
          <p className="mt-1 text-sm text-slate-500">{t("register.subtitle")}</p>

          <form className="mt-5 space-y-4" onSubmit={handleSubmit}>
            {error ? <Alert tone="danger">{error}</Alert> : null}

            <Field label={t("register.displayName")}>
              <Input
                autoComplete="name"
                value={displayName}
                onChange={(event) => setDisplayName(event.target.value)}
              />
            </Field>

            <Field label={t("register.email")}>
              <Input
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
              />
            </Field>

            <Field label={t("register.password")} hint={t("register.passwordHint")}>
              <Input
                type="password"
                autoComplete="new-password"
                required
                minLength={8}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            </Field>

            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting ? t("register.submitting") : t("register.submit")}
            </Button>
          </form>

          <p className="mt-5 text-center text-sm text-slate-500">
            {t("register.haveAccount")}{" "}
            <Link to="/login" className="font-medium text-brand-600 hover:text-brand-700">
              {t("register.loginLink")}
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}
