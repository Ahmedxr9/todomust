import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import {
  Badge,
  Button,
  Card,
  EmptyState,
  Field,
  PageHeader,
  Select,
  Spinner,
} from "@/components/ui";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import type { ContactStatus } from "@/lib/types";

const statusTone: Record<ContactStatus, "info" | "neutral" | "success"> = {
  NEW: "info",
  READ: "neutral",
  REPLIED: "success",
};

export function AdminContactPage() {
  const { t, i18n } = useTranslation(["admin", "common"]);
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<ContactStatus | "">("");
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const pageSize = 20;

  const listQuery = useQuery({
    queryKey: ["admin", "contact", { status, page }],
    queryFn: () =>
      api.adminListContactMessages({
        status: status || undefined,
        page,
        page_size: pageSize,
      }),
  });

  const detailQuery = useQuery({
    queryKey: ["admin", "contact", "message", selectedId],
    queryFn: () => api.adminGetContactMessage(selectedId as string),
    enabled: Boolean(selectedId),
  });

  const update = useMutation({
    mutationFn: ({ id, next }: { id: string; next: ContactStatus }) =>
      api.adminUpdateContactMessage(id, next),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["admin", "contact"] });
    },
  });

  const pageCount = Math.max(1, Math.ceil((listQuery.data?.total ?? 0) / pageSize));

  if (selectedId) {
    const message = detailQuery.data;
    return (
      <div>
        <PageHeader
          title={t("admin:contact.title")}
          subtitle={message?.subject}
          actions={
            <Button variant="secondary" onClick={() => setSelectedId(null)}>
              {t("admin:contact.back")}
            </Button>
          }
        />
        <Card className="p-5">
          {detailQuery.isLoading || !message ? (
            <Spinner label={t("common:loading")} />
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center gap-3 text-sm text-slate-600">
                <Badge tone={statusTone[message.status]}>
                  {t(`admin:contact.statuses.${message.status}`)}
                </Badge>
                <span>
                  {t("admin:contact.from")}: <strong>{message.name}</strong> ({message.email})
                </span>
                <span className="text-xs text-slate-400">
                  {formatDateTime(message.created_at, i18n.language)}
                </span>
              </div>
              <p className="whitespace-pre-wrap rounded-lg bg-slate-50 p-4 text-sm text-slate-800">
                {message.body}
              </p>
              <div className="flex flex-wrap gap-2">
                <Button
                  variant="secondary"
                  onClick={() => update.mutate({ id: message.id, next: "READ" })}
                  disabled={update.isPending || message.status === "READ"}
                >
                  {t("admin:contact.markRead")}
                </Button>
                <Button
                  onClick={() => update.mutate({ id: message.id, next: "REPLIED" })}
                  disabled={update.isPending || message.status === "REPLIED"}
                >
                  {t("admin:contact.markReplied")}
                </Button>
              </div>
            </div>
          )}
        </Card>
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        title={t("admin:contact.title")}
        subtitle={t("admin:contact.subtitle")}
      />

      <Card className="mb-4 p-3">
        <div className="flex flex-wrap items-end gap-2">
          <div className="w-48">
            <Field label={t("admin:contact.filterStatus")}>
              <Select
                value={status}
                onChange={(event) => {
                  setStatus(event.target.value as ContactStatus | "");
                  setPage(1);
                }}
              >
                <option value="">{t("common:all")}</option>
                {(["NEW", "READ", "REPLIED"] as ContactStatus[]).map((value) => (
                  <option key={value} value={value}>
                    {t(`admin:contact.statuses.${value}`)}
                  </option>
                ))}
              </Select>
            </Field>
          </div>
          <Button
            variant="secondary"
            onClick={() => {
              setStatus("");
              setPage(1);
            }}
          >
            {t("common:actions.reset")}
          </Button>
        </div>
      </Card>

      <Card>
        {listQuery.isLoading ? (
          <div className="p-6">
            <Spinner label={t("common:loading")} />
          </div>
        ) : listQuery.isError ? (
          <EmptyState
            title={t("common:error")}
            action={<Button onClick={() => listQuery.refetch()}>{t("common:actions.retry")}</Button>}
          />
        ) : (listQuery.data?.items.length ?? 0) === 0 ? (
          <EmptyState title={t("admin:contact.empty")} />
        ) : (
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th>{t("admin:contact.from")}</th>
                  <th>{t("admin:contact.subject")}</th>
                  <th>{t("common:status")}</th>
                  <th>{t("admin:contact.received")}</th>
                  <th>{t("common:rowActions")}</th>
                </tr>
              </thead>
              <tbody>
                {listQuery.data?.items.map((message) => (
                  <tr key={message.id}>
                    <td>
                      <div className="text-sm font-medium text-slate-800">{message.name}</div>
                      <div className="text-xs text-slate-500">{message.email}</div>
                    </td>
                    <td className="max-w-xs truncate text-sm text-slate-700">{message.subject}</td>
                    <td>
                      <Badge tone={statusTone[message.status]}>
                        {t(`admin:contact.statuses.${message.status}`)}
                      </Badge>
                    </td>
                    <td className="whitespace-nowrap text-xs text-slate-500">
                      {formatDateTime(message.created_at, i18n.language)}
                    </td>
                    <td>
                      <Button size="sm" variant="secondary" onClick={() => setSelectedId(message.id)}>
                        {t("admin:contact.select")}
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {(listQuery.data?.total ?? 0) > pageSize ? (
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
    </div>
  );
}
