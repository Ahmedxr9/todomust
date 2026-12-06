import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { useToast } from "@/components/Toast";
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  Field,
  Input,
  Modal,
  PageHeader,
  Select,
  Spinner,
} from "@/components/ui";
import { useAuth } from "@/features/auth/AuthContext";
import { ApiError, api } from "@/lib/api";
import { formatDate, formatDateTime, addDays, toDateInput } from "@/lib/format";
import type { AccountStatus, Role, User } from "@/lib/types";

export function AdminUsersPage() {
  const { t, i18n } = useTranslation(["admin", "common"]);
  const { user: currentUser } = useAuth();
  const toast = useToast();
  const queryClient = useQueryClient();

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [role, setRole] = useState<"" | Role>("");
  const [accountStatus, setAccountStatus] = useState<"" | AccountStatus>("");
  const [page, setPage] = useState(1);

  const [resetTarget, setResetTarget] = useState<User | null>(null);
  const [newPassword, setNewPassword] = useState("");
  const [resetError, setResetError] = useState<string | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSearch(searchInput.trim());
      setPage(1);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  const usersQuery = useQuery({
    queryKey: ["admin-users", { search, role, accountStatus, page }],
    queryFn: () =>
      api.adminListUsers({
        search: search || undefined,
        role: role || undefined,
        status: accountStatus || undefined,
        page,
        page_size: 10,
      }),
  });

  const updateMutation = useMutation({
    mutationFn: ({ user, payload }: { user: User; payload: { role?: Role; status?: AccountStatus } }) =>
      api.adminUpdateUser(user.id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["admin-users"] });
      await queryClient.invalidateQueries({ queryKey: ["audit"] });
      toast.push(t("admin:users.updated"), "success");
    },
    onError: (error) => {
      toast.push(error instanceof ApiError ? error.message : t("admin:users.error"), "danger");
    },
  });

  const resetMutation = useMutation({
    mutationFn: () => {
      if (!resetTarget) throw new Error("no target");
      return api.adminResetPassword(resetTarget.id, newPassword);
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["audit"] });
      toast.push(t("admin:users.passwordReset"), "success");
      setResetTarget(null);
      setNewPassword("");
    },
    onError: (error) => {
      setResetError(error instanceof ApiError ? error.message : t("common:error"));
    },
  });

  const pageCount = useMemo(
    () => Math.max(1, Math.ceil((usersQuery.data?.total ?? 0) / 10)),
    [usersQuery.data],
  );

  return (
    <div>
      <PageHeader
        title={t("admin:users.title")}
        subtitle={t("admin:users.subtitle")}
        actions={
          <Link
            to="/admin/audit"
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
          >
            {t("common:nav.audit")}
          </Link>
        }
      />

      <Card className="mb-4 p-3">
        <div className="flex flex-wrap items-end gap-2">
          <div className="min-w-48 flex-1">
            <Field label={t("common:actions.search")}>
              <Input
                value={searchInput}
                placeholder={t("admin:users.searchPlaceholder")}
                onChange={(event) => setSearchInput(event.target.value)}
              />
            </Field>
          </div>
          <div className="w-40">
            <Field label={t("admin:users.role")}>
              <Select
                value={role}
                onChange={(event) => {
                  setRole(event.target.value as "" | Role);
                  setPage(1);
                }}
              >
                <option value="">{t("common:all")}</option>
                <option value="USER">{t("admin:users.roles.USER")}</option>
                <option value="ADMIN">{t("admin:users.roles.ADMIN")}</option>
              </Select>
            </Field>
          </div>
          <div className="w-40">
            <Field label={t("admin:users.accountStatus")}>
              <Select
                value={accountStatus}
                onChange={(event) => {
                  setAccountStatus(event.target.value as "" | AccountStatus);
                  setPage(1);
                }}
              >
                <option value="">{t("common:all")}</option>
                <option value="ACTIVE">{t("admin:users.statuses.ACTIVE")}</option>
                <option value="BLOCKED">{t("admin:users.statuses.BLOCKED")}</option>
              </Select>
            </Field>
          </div>
        </div>
      </Card>

      <Card>
        {usersQuery.isLoading ? (
          <div className="p-6">
            <Spinner label={t("common:loading")} />
          </div>
        ) : usersQuery.isError ? (
          <EmptyState
            title={t("common:error")}
            action={<Button onClick={() => usersQuery.refetch()}>{t("common:actions.retry")}</Button>}
          />
        ) : (usersQuery.data?.items.length ?? 0) === 0 ? (
          <EmptyState title={t("admin:users.empty")} />
        ) : (
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th>Email</th>
                  <th>{t("admin:users.role")}</th>
                  <th>{t("admin:users.accountStatus")}</th>
                  <th>{t("admin:users.created")}</th>
                  <th>{t("admin:users.lastLogin")}</th>
                  <th className="text-right">{t("common:rowActions")}</th>
                </tr>
              </thead>
              <tbody>
                {usersQuery.data?.items.map((user) => {
                  const isSelf = user.id === currentUser?.id;
                  return (
                    <tr key={user.id}>
                      <td>
                        <div className="font-medium text-slate-900">{user.display_name}</div>
                        <div className="text-xs text-slate-500">{user.email}</div>
                      </td>
                      <td>
                        <Badge tone={user.role === "ADMIN" ? "info" : "neutral"}>
                          {t(`admin:users.roles.${user.role}`)}
                        </Badge>
                      </td>
                      <td>
                        <Badge tone={user.status === "ACTIVE" ? "success" : "danger"}>
                          {t(`admin:users.statuses.${user.status}`)}
                        </Badge>
                      </td>
                      <td className="whitespace-nowrap text-xs text-slate-500">
                        {formatDate(user.created_at, i18n.language)}
                      </td>
                      <td className="whitespace-nowrap text-xs text-slate-500">
                        {user.last_login_at
                          ? formatDateTime(user.last_login_at, i18n.language)
                          : t("admin:users.never")}
                      </td>
                      <td>
                        <div className="flex flex-wrap justify-end gap-1">
                          <Button
                            variant="ghost"
                            size="sm"
                            disabled={isSelf && user.status === "ACTIVE"}
                            onClick={() =>
                              updateMutation.mutate({
                                user,
                                payload: {
                                  status: user.status === "ACTIVE" ? "BLOCKED" : "ACTIVE",
                                },
                              })
                            }
                          >
                            {user.status === "ACTIVE"
                              ? t("admin:users.block")
                              : t("admin:users.unblock")}
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            disabled={isSelf && user.role === "ADMIN"}
                            onClick={() =>
                              updateMutation.mutate({
                                user,
                                payload: { role: user.role === "ADMIN" ? "USER" : "ADMIN" },
                              })
                            }
                          >
                            {user.role === "ADMIN"
                              ? t("admin:users.makeUser")
                              : t("admin:users.makeAdmin")}
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              setResetTarget(user);
                              setNewPassword("");
                              setResetError(null);
                            }}
                          >
                            {t("admin:users.resetPassword")}
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={async () => {
                              const today = new Date();
                              try {
                                await api.downloadReport(
                                  "TASKS",
                                  toDateInput(addDays(today, -29)),
                                  toDateInput(today),
                                  user.id,
                                );
                                await queryClient.invalidateQueries({ queryKey: ["audit"] });
                              } catch (error) {
                                toast.push(
                                  error instanceof ApiError ? error.message : t("common:error"),
                                  "danger",
                                );
                              }
                            }}
                          >
                            {t("admin:users.exportTasks")}
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {(usersQuery.data?.total ?? 0) > 10 ? (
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

      <Modal
        open={resetTarget !== null}
        title={t("admin:users.resetTitle")}
        onClose={() => setResetTarget(null)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setResetTarget(null)}>
              {t("common:actions.cancel")}
            </Button>
            <Button
              variant="danger"
              disabled={resetMutation.isPending || newPassword.length < 8}
              onClick={() => resetMutation.mutate()}
            >
              {t("admin:users.confirmReset")}
            </Button>
          </>
        }
      >
        <div className="space-y-3">
          {resetError ? <Alert tone="danger">{resetError}</Alert> : null}
          {resetTarget ? (
            <p className="text-sm text-slate-600">
              {resetTarget.display_name} · {resetTarget.email}
            </p>
          ) : null}
          <Field label={t("admin:users.newPassword")} hint={t("admin:users.passwordHint")}>
            <Input
              type="password"
              autoComplete="new-password"
              minLength={8}
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
            />
          </Field>
        </div>
      </Modal>
    </div>
  );
}
