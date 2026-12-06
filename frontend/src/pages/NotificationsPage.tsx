import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { Alert, Badge, Button, Card, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";

export function NotificationsPage() {
  const { t, i18n } = useTranslation(["notifications", "common"]);
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [message, setMessage] = useState<string | null>(null);
  const pageSize = 20;

  const inboxQuery = useQuery({
    queryKey: ["notifications", page],
    queryFn: () => api.listNotifications(page, pageSize),
    refetchInterval: 15_000,
  });

  const preferencesQuery = useQuery({
    queryKey: ["notification-preferences"],
    queryFn: () => api.getNotificationPreferences(),
  });

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["notifications"] });
    void queryClient.invalidateQueries({ queryKey: ["notification-preferences"] });
    void queryClient.invalidateQueries({ queryKey: ["notifications", "unread"] });
  };

  const markRead = useMutation({
    mutationFn: (id: string) => api.markNotificationRead(id),
    onSuccess: invalidate,
  });

  const markAll = useMutation({
    mutationFn: () => api.markAllNotificationsRead(),
    onSuccess: () => {
      setMessage(t("notifications:allRead"));
      invalidate();
    },
  });

  const updatePreferences = useMutation({
    mutationFn: (payload: { in_app?: boolean; email?: boolean }) =>
      api.updateNotificationPreferences(payload),
    onSuccess: () => {
      setMessage(t("notifications:saved"));
      invalidate();
    },
  });

  const pageCount = useMemo(
    () => Math.max(1, Math.ceil((inboxQuery.data?.total ?? 0) / pageSize)),
    [inboxQuery.data],
  );

  const prefs = preferencesQuery.data;

  return (
    <div>
      <PageHeader
        title={t("notifications:title")}
        subtitle={t("notifications:subtitle")}
        actions={
          (inboxQuery.data?.unread_count ?? 0) > 0 ? (
            <Button variant="secondary" onClick={() => markAll.mutate()} disabled={markAll.isPending}>
              {t("notifications:markAllRead")}
            </Button>
          ) : null
        }
      />

      {message ? (
        <div className="mb-4">
          <Alert tone="success">{message}</Alert>
        </div>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
            <h2 className="text-base font-semibold text-slate-900">
              {t("notifications:title")}
            </h2>
            <Badge tone={(inboxQuery.data?.unread_count ?? 0) > 0 ? "info" : "neutral"}>
              {t("notifications:unread", { count: inboxQuery.data?.unread_count ?? 0 })}
            </Badge>
          </div>

          {inboxQuery.isLoading ? (
            <div className="p-6">
              <Spinner label={t("common:loading")} />
            </div>
          ) : inboxQuery.isError ? (
            <EmptyState
              title={t("common:error")}
              action={<Button onClick={() => inboxQuery.refetch()}>{t("common:actions.retry")}</Button>}
            />
          ) : (inboxQuery.data?.items.length ?? 0) === 0 ? (
            <EmptyState title={t("notifications:empty")} />
          ) : (
            <ul className="divide-y divide-slate-100">
              {inboxQuery.data?.items.map((item) => (
                <li
                  key={item.id}
                  className={`flex flex-wrap items-start gap-3 px-4 py-3 ${
                    item.read_at || item.muted ? "" : "bg-brand-50/40"
                  }`}
                >
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-slate-900">{item.title}</p>
                    <p className="mt-0.5 text-sm text-slate-600">{item.body}</p>
                    <p className="mt-1 text-xs text-slate-400">
                      {formatDateTime(item.sent_at ?? item.scheduled_for, i18n.language)}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {item.email_status ? (
                      <Badge tone={item.email_status === "FAILED" ? "danger" : "neutral"}>
                        {t(`notifications:statuses.${item.email_status}`)}
                      </Badge>
                    ) : null}
                    {!item.read_at && !item.muted ? (
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => markRead.mutate(item.id)}
                        disabled={markRead.isPending}
                      >
                        {t("notifications:markRead")}
                      </Button>
                    ) : null}
                  </div>
                </li>
              ))}
            </ul>
          )}

          {(inboxQuery.data?.total ?? 0) > pageSize ? (
            <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-sm">
              <span className="text-slate-500">
                {t("common:page", { page, pages: pageCount })}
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

        <Card className="p-5">
          <h2 className="text-base font-semibold text-slate-900">
            {t("notifications:preferences")}
          </h2>
          {preferencesQuery.isLoading || !prefs ? (
            <div className="mt-4">
              <Spinner label={t("common:loading")} />
            </div>
          ) : (
            <div className="mt-4 space-y-4">
              <label className="flex items-start gap-3">
                <input
                  type="checkbox"
                  className="mt-1 h-4 w-4 rounded border-slate-300"
                  checked={prefs.in_app}
                  disabled={updatePreferences.isPending}
                  onChange={(event) => updatePreferences.mutate({ in_app: event.target.checked })}
                />
                <span>
                  <span className="block text-sm font-medium text-slate-800">
                    {t("notifications:inApp")}
                  </span>
                </span>
              </label>
              <label className="flex items-start gap-3">
                <input
                  type="checkbox"
                  className="mt-1 h-4 w-4 rounded border-slate-300"
                  checked={prefs.email}
                  disabled={updatePreferences.isPending}
                  onChange={(event) => updatePreferences.mutate({ email: event.target.checked })}
                />
                <span>
                  <span className="block text-sm font-medium text-slate-800">
                    {t("notifications:email")}
                  </span>
                  <span className="block text-xs text-slate-500">
                    {t("notifications:emailHint")}
                  </span>
                </span>
              </label>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
