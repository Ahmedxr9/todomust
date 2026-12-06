import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { Alert, Button, Card, Field, Input, PageHeader, Textarea } from "@/components/ui";
import { api } from "@/lib/api";

const EMPTY = { name: "", email: "", subject: "", body: "" };

export function ContactPage() {
  const { t } = useTranslation(["contact", "common"]);
  const [form, setForm] = useState(EMPTY);
  const [done, setDone] = useState(false);

  const submit = useMutation({
    mutationFn: () => api.submitContact(form),
    onSuccess: () => {
      setForm(EMPTY);
      setDone(true);
    },
  });

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-10">
      <div className="mx-auto max-w-xl">
        <PageHeader
          title={t("contact:title")}
          subtitle={t("contact:subtitle")}
          actions={
            <Link
              to="/login"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
            >
              {t("contact:back")}
            </Link>
          }
        />

        <Card className="p-5">
          {done ? (
            <div className="mb-4">
              <Alert tone="success">{t("contact:sent")}</Alert>
            </div>
          ) : null}
          {submit.isError ? (
            <div className="mb-4">
              <Alert tone="danger">{t("contact:failed")}</Alert>
            </div>
          ) : null}

          <form
            className="space-y-4"
            onSubmit={(event) => {
              event.preventDefault();
              setDone(false);
              submit.mutate();
            }}
          >
            <Field label={t("contact:name")}>
              <Input
                required
                maxLength={120}
                value={form.name}
                onChange={(event) => setForm({ ...form, name: event.target.value })}
              />
            </Field>
            <Field label={t("contact:email")}>
              <Input
                required
                type="email"
                value={form.email}
                onChange={(event) => setForm({ ...form, email: event.target.value })}
              />
            </Field>
            <Field label={t("contact:subject")}>
              <Input
                required
                maxLength={200}
                value={form.subject}
                onChange={(event) => setForm({ ...form, subject: event.target.value })}
              />
            </Field>
            <Field label={t("contact:body")} hint={t("contact:bodyHint")}>
              <Textarea
                required
                minLength={10}
                maxLength={5000}
                value={form.body}
                onChange={(event) => setForm({ ...form, body: event.target.value })}
              />
            </Field>
            <Button type="submit" disabled={submit.isPending}>
              {submit.isPending ? t("contact:sending") : t("contact:send")}
            </Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
