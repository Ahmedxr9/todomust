import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";

import {
  Badge,
  Button,
  Card,
  EmptyState,
  Field,
  Input,
  PageHeader,
  Spinner,
} from "@/components/ui";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";

const ACTIONS = [
  "user.block",
  "user.unblock",
  "user.role",
  "user.password_reset",
  "user.tasks.read",
  "task.admin.read",
  "task.admin.update",
  "task.admin.delete",
];

export function AdminAuditPage() {
  const { t, i18n } = useTranslation(["admin", "common"]);
  const [action, setAction] = useState("");
  const [page, setPage] = useState(1);

  const auditQuery = useQuery({
    queryKey: ["audit", { action, page }],
    queryFn: () =>
      api.adminListAudit({
        action: action || undefined,
        page,
        page_size: 25,
      }),
  });

  const pageCount = useMemo(
    () => Math.max(1, Math.ceil((auditQuery.data?.total ?? 0) / 25)),
    [auditQuery.data],
  );

  return (
    <div>
      <PageHeader
        title={t("admin:audit.title")}
        subtitle={t("admin:audit.subtitle")}
        actions={
          <Link
            to="/admin/users"
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
          >
            {t("common:nav.users")}
          </Link>
        }
      />

      <Card className="mb-4 p-3">
        <div className="flex flex-wrap items-end gap-2">
          <div className="min-w-56 flex-1">
            <Field label={t("admin:audit.filterAction")}>
              <Input
                list="audit-actions"
                value={action}
                placeholder="user.block"
                onChange={(event) => {
                  setAction(event.target.value);
                  setPage(1);
                }}
              />
              <datalist id="audit-actions">
                {ACTIONS.map((value) => (
                  <option key={value} value={value} />
                ))}
              </datalist>
            </Field>
          </div>
          <Button
            variant="secondary"
            onClick={() => {
              setAction("");
              setPage(1);
            }}
          >
            {t("common:actions.reset")}
          </Button>
        </div>
      </Card>

      <Card>
        {auditQuery.isLoading ? (
          <div className="p-6">
            <Spinner label={t("common:loading")} />
          </div>
        ) : auditQuery.isError ? (
          <EmptyState
            title={t("common:error")}
            action={<Button onClick={() => auditQuery.refetch()}>{t("common:actions.retry")}</Button>}
          />
        ) : (auditQuery.data?.items.length ?? 0) === 0 ? (
          <EmptyState title={t("admin:audit.empty")} />
        ) : (
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th>{t("admin:audit.time")}</th>
                  <th>{t("admin:audit.action")}</th>
                  <th>{t("admin:audit.actor")}</th>
                  <th>{t("admin:audit.entity")}</th>
                  <th>{t("admin:audit.outcome")}</th>
                  <th>{t("admin:audit.ip")}</th>
                </tr>
              </thead>
              <tbody>
                {auditQuery.data?.items.map((entry) => (
                  <tr key={entry.id}>
                    <td className="whitespace-nowrap text-xs text-slate-500">
                      {formatDateTime(entry.created_at, i18n.language)}
                    </td>
                    <td>
                      <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-700">
                        {entry.action}
                      </code>
                    </td>
                    <td className="text-xs text-slate-500">
                      {entry.actor_id ? entry.actor_id.slice(0, 8) : "—"}
                    </td>
                    <td className="text-xs text-slate-500">
                      <span className="font-medium text-slate-700">{entry.entity}</span>
                      {entry.entity_id ? ` · ${entry.entity_id.slice(0, 8)}` : ""}
                    </td>
                    <td>
                      <Badge tone={entry.outcome === "SUCCESS" ? "success" : "danger"}>
                        {entry.outcome}
                      </Badge>
                    </td>
                    <td className="text-xs text-slate-500">{entry.ip ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {(auditQuery.data?.total ?? 0) > 25 ? (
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
