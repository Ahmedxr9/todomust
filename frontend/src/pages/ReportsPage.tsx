import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { Alert, Button, Card, EmptyState, Field, Input, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { addDays, formatDate, formatDateTime, toDateInput } from "@/lib/format";
import type { ReportType } from "@/lib/types";

export function ReportsPage() {
  const { t, i18n } = useTranslation(["reports", "common"]);
  const queryClient = useQueryClient();
  const today = new Date();
  const [range, setRange] = useState({
    from: toDateInput(addDays(today, -29)),
    to: toDateInput(today),
  });
  const [page, setPage] = useState(1);
  const [message, setMessage] = useState<string | null>(null);
  const pageSize = 10;

  const historyQuery = useQuery({
    queryKey: ["reports", "history", page],
    queryFn: () => api.reportHistory(page, pageSize),
  });

  const download = useMutation({
    mutationFn: (type: ReportType) => api.downloadReport(type, range.from, range.to),
    onSuccess: () => {
      setMessage(null);
      void queryClient.invalidateQueries({ queryKey: ["reports", "history"] });
    },
    onError: () => setMessage(t("reports:failed")),
  });

  const pageCount = useMemo(
    () => Math.max(1, Math.ceil((historyQuery.data?.total ?? 0) / pageSize)),
    [historyQuery.data],
  );

  return (
    <div>
      <PageHeader title={t("reports:title")} subtitle={t("reports:subtitle")} />

      {message ? (
        <div className="mb-4">
          <Alert tone="danger">{message}</Alert>
        </div>
      ) : null}

      <Card className="mb-6 p-5">
        <div className="flex flex-wrap items-end gap-3">
          <div className="w-40">
            <Field label={t("reports:from")}>
              <Input
                type="date"
                value={range.from}
                max={range.to}
                onChange={(event) => setRange({ ...range, from: event.target.value })}
              />
            </Field>
          </div>
          <div className="w-40">
            <Field label={t("reports:to")}>
              <Input
                type="date"
                value={range.to}
                min={range.from}
                onChange={(event) => setRange({ ...range, to: event.target.value })}
              />
            </Field>
          </div>
          <Button onClick={() => download.mutate("TASKS")} disabled={download.isPending}>
            {download.isPending ? t("reports:downloading") : t("reports:tasks")}
          </Button>
          <Button
            variant="secondary"
            onClick={() => download.mutate("SESSIONS")}
            disabled={download.isPending}
          >
            {t("reports:sessions")}
          </Button>
        </div>
        <div className="mt-3 grid gap-1 text-xs text-slate-500 sm:grid-cols-2">
          <p>{t("reports:tasksHint")}</p>
          <p>{t("reports:sessionsHint")}</p>
        </div>
      </Card>

      <Card>
        <div className="border-b border-slate-200 px-4 py-3">
          <h2 className="text-base font-semibold text-slate-900">{t("reports:history")}</h2>
        </div>

        {historyQuery.isLoading ? (
          <div className="p-6">
            <Spinner label={t("common:loading")} />
          </div>
        ) : historyQuery.isError ? (
          <EmptyState
            title={t("common:error")}
            action={<Button onClick={() => historyQuery.refetch()}>{t("common:actions.retry")}</Button>}
          />
        ) : (historyQuery.data?.items.length ?? 0) === 0 ? (
          <EmptyState title={t("reports:historyEmpty")} />
        ) : (
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th>{t("reports:type")}</th>
                  <th>{t("reports:range")}</th>
                  <th>{t("reports:created")}</th>
                </tr>
              </thead>
              <tbody>
                {historyQuery.data?.items.map((report) => (
                  <tr key={report.id}>
                    <td className="text-sm font-medium text-slate-800">
                      {t(`reports:types.${report.type}`)}
                    </td>
                    <td className="text-xs text-slate-500">
                      {formatDate(report.from_at, i18n.language)} –{" "}
                      {formatDate(report.to_at, i18n.language)}
                    </td>
                    <td className="text-xs text-slate-500">
                      {formatDateTime(report.created_at, i18n.language)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {(historyQuery.data?.total ?? 0) > pageSize ? (
          <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-sm">
            <span className="text-slate-500">
              {t("reports:page", { page, pages: pageCount })}
            </span>
            <div className="flex gap-2">
              <Button
                variant="secondary"
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage((current) => Math.max(1, current - 1))}
              >
                {t("common:previous")}
              </Button>
              <Button
                variant="secondary"
                size="sm"
                disabled={page >= pageCount}
                onClick={() => setPage((current) => Math.min(pageCount, current + 1))}
              >
                {t("common:next")}
              </Button>
            </div>
          </div>
        ) : null}
      </Card>
    </div>
  );
}
