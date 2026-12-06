import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { Alert, Badge, Button, Card, EmptyState, Field, Input, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { addDays, formatNumber, toDateInput } from "@/lib/format";

export function AdminMetricsPage() {
  const { t, i18n } = useTranslation(["admin", "common"]);
  const today = new Date();
  const [range, setRange] = useState({
    from: toDateInput(addDays(today, -29)),
    to: toDateInput(today),
  });
  const [applied, setApplied] = useState(range);

  const metricsQuery = useQuery({
    queryKey: ["admin", "metrics", applied],
    queryFn: () => api.adminMetrics(applied.from, applied.to),
  });

  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: () =>
      api.health().catch(() => ({ status: "unavailable", database: "down" })),
    refetchInterval: 30000,
  });

  const metrics = metricsQuery.data;
  const healthy = healthQuery.data?.status === "ok";
  const n = (value: number) => formatNumber(value, i18n.language);

  return (
    <div>
      <PageHeader title={t("admin:metrics.title")} subtitle={t("admin:metrics.subtitle")} />

      <Card className="mb-6 p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-end gap-2">
            <div className="w-40">
              <Field label={t("admin:metrics.from")}>
                <Input
                  type="date"
                  value={range.from}
                  max={range.to}
                  onChange={(event) => setRange({ ...range, from: event.target.value })}
                />
              </Field>
            </div>
            <div className="w-40">
              <Field label={t("admin:metrics.to")}>
                <Input
                  type="date"
                  value={range.to}
                  min={range.from}
                  onChange={(event) => setRange({ ...range, to: event.target.value })}
                />
              </Field>
            </div>
            <Button onClick={() => setApplied(range)}>{t("common:actions.confirm")}</Button>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-sm font-medium text-slate-700">{t("admin:metrics.health")}</span>
            <Badge tone={healthy ? "success" : "danger"}>
              {healthy ? t("admin:metrics.healthy") : t("admin:metrics.unhealthy")}
            </Badge>
            <span className="text-xs text-slate-500">
              {t("admin:metrics.database")}: {healthQuery.data?.database ?? "—"}
            </span>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => {
                void healthQuery.refetch();
                void metricsQuery.refetch();
              }}
            >
              {t("admin:metrics.refresh")}
            </Button>
          </div>
        </div>
      </Card>

      {metricsQuery.isLoading ? (
        <Card className="p-6">
          <Spinner label={t("common:loading")} />
        </Card>
      ) : metricsQuery.isError || !metrics ? (
        <Card>
          <EmptyState
            title={t("common:error")}
            action={<Button onClick={() => metricsQuery.refetch()}>{t("common:actions.retry")}</Button>}
          />
        </Card>
      ) : (
        <>
          {!healthy ? (
            <div className="mb-4">
              <Alert tone="danger">{t("admin:metrics.unhealthy")}</Alert>
            </div>
          ) : null}
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[
              ["totalAccounts", metrics.total_accounts],
              ["admins", metrics.admins],
              ["users", metrics.users],
              ["activeAccounts", metrics.active_accounts],
              ["blockedAccounts", metrics.blocked_accounts],
              ["newRegistrations", metrics.new_registrations],
              ["activeUsers", metrics.active_users],
              ["tasksCreated", metrics.tasks_created],
              ["sessionsPlanned", metrics.sessions_planned],
              ["sessionsCompleted", metrics.sessions_completed],
            ].map(([key, value]) => (
              <Card key={key as string} className="p-4">
                <p className="text-sm text-slate-500">{t(`admin:metrics.${key}`)}</p>
                <p className="mt-1 text-3xl font-semibold text-slate-900">{n(value as number)}</p>
              </Card>
            ))}
            <Card className="p-4">
              <p className="text-sm text-slate-500">{t("admin:metrics.completionRate")}</p>
              <p className="mt-1 text-3xl font-semibold text-slate-900">
                {n(Math.round(metrics.completion_rate * 100))}%
              </p>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
