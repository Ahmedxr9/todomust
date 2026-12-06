import { useEffect, useMemo, useState, type FormEvent } from "react";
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
  Textarea,
} from "@/components/ui";
import { ApiError, api } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { Category, Priority, Task, TaskStatus } from "@/lib/types";

const statusTone: Record<TaskStatus, "neutral" | "info" | "success" | "danger"> = {
  TODO: "neutral",
  IN_PROGRESS: "info",
  DONE: "success",
  CANCELLED: "danger",
};

const priorityTone: Record<Priority, "neutral" | "info" | "warning"> = {
  low: "neutral",
  normal: "info",
  high: "warning",
};

const emptyForm = {
  title: "",
  description: "",
  category: "study" as Category,
  priority: "normal" as Priority,
  estimated_minutes: "",
  status: "TODO" as TaskStatus,
};

type FormState = typeof emptyForm;

export function TasksPage() {
  const { t, i18n } = useTranslation(["tasks", "common"]);
  const toast = useToast();
  const queryClient = useQueryClient();

  const [status, setStatus] = useState<"" | TaskStatus>("");
  const [category, setCategory] = useState<"" | Category>("");
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Task | null>(null);
  const [form, setForm] = useState<FormState>(emptyForm);
  const [deleteTarget, setDeleteTarget] = useState<Task | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSearch(searchInput.trim());
      setPage(1);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  const tasksQuery = useQuery({
    queryKey: ["tasks", { status, category, search, page }],
    queryFn: () =>
      api.listTasks({
        status: status || undefined,
        category: category || undefined,
        q: search || undefined,
        page,
        page_size: 10,
      }),
  });

  const saveMutation = useMutation({
    mutationFn: async () => {
      const payload = {
        title: form.title.trim(),
        description: form.description.trim() || null,
        category: form.category,
        priority: form.priority,
        estimated_minutes: form.estimated_minutes ? Number(form.estimated_minutes) : null,
      };
      if (editing) {
        return api.updateTask(editing.id, { ...payload, status: form.status });
      }
      return api.createTask(payload);
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["tasks"] });
      toast.push(editing ? t("tasks:updated") : t("tasks:created"), "success");
      setFormOpen(false);
      setEditing(null);
    },
    onError: (error) => {
      setFormError(error instanceof ApiError ? error.message : t("common:error"));
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (task: Task) => api.deleteTask(task.id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["tasks"] });
      toast.push(t("tasks:deleted"), "success");
      setDeleteTarget(null);
    },
    onError: (error) => {
      toast.push(error instanceof ApiError ? error.message : t("common:error"), "danger");
    },
  });

  function openCreate() {
    setEditing(null);
    setForm(emptyForm);
    setFormError(null);
    setFormOpen(true);
  }

  function openEdit(task: Task) {
    setEditing(task);
    setForm({
      title: task.title,
      description: task.description ?? "",
      category: task.category,
      priority: task.priority,
      estimated_minutes: task.estimated_minutes ? String(task.estimated_minutes) : "",
      status: task.status,
    });
    setFormError(null);
    setFormOpen(true);
  }

  function submitForm(event: FormEvent) {
    event.preventDefault();
    if (!form.title.trim()) return;
    setFormError(null);
    saveMutation.mutate();
  }

  const pageCount = useMemo(() => {
    const total = tasksQuery.data?.total ?? 0;
    return Math.max(1, Math.ceil(total / 10));
  }, [tasksQuery.data]);

  return (
    <div>
      <PageHeader
        title={t("tasks:title")}
        subtitle={t("tasks:subtitle")}
        actions={<Button onClick={openCreate}>{t("tasks:newTask")}</Button>}
      />

      <Card className="mb-4 p-3">
        <div className="flex flex-wrap items-end gap-2">
          <div className="min-w-48 flex-1">
            <Field label={t("common:actions.search")}>
              <Input
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
                placeholder={t("tasks:searchPlaceholder")}
              />
            </Field>
          </div>
          <div className="w-40">
            <Field label={t("tasks:fields.status")}>
              <Select
                value={status}
                onChange={(event) => {
                  setStatus(event.target.value as "" | TaskStatus);
                  setPage(1);
                }}
              >
                <option value="">{t("common:all")}</option>
                {(Object.keys(statusTone) as TaskStatus[]).map((value) => (
                  <option key={value} value={value}>
                    {t(`tasks:statuses.${value}`)}
                  </option>
                ))}
              </Select>
            </Field>
          </div>
          <div className="w-40">
            <Field label={t("tasks:fields.category")}>
              <Select
                value={category}
                onChange={(event) => {
                  setCategory(event.target.value as "" | Category);
                  setPage(1);
                }}
              >
                <option value="">{t("common:all")}</option>
                {(["study", "work", "sport", "personal"] as Category[]).map((value) => (
                  <option key={value} value={value}>
                    {t(`tasks:categories.${value}`)}
                  </option>
                ))}
              </Select>
            </Field>
          </div>
        </div>
      </Card>

      <Card>
        {tasksQuery.isLoading ? (
          <div className="p-6">
            <Spinner label={t("common:loading")} />
          </div>
        ) : tasksQuery.isError ? (
          <EmptyState title={t("common:error")} action={<Button onClick={() => tasksQuery.refetch()}>{t("common:actions.retry")}</Button>} />
        ) : (tasksQuery.data?.items.length ?? 0) === 0 ? (
          <EmptyState
            title={t("tasks:empty")}
            hint={t("tasks:emptyHint")}
            action={<Button onClick={openCreate}>{t("tasks:newTask")}</Button>}
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="table-base">
              <thead>
                <tr>
                  <th>{t("tasks:table.title")}</th>
                  <th>{t("tasks:table.category")}</th>
                  <th>{t("tasks:table.priority")}</th>
                  <th>{t("tasks:table.status")}</th>
                  <th>{t("tasks:table.created")}</th>
                  <th className="text-right">{t("common:rowActions")}</th>
                </tr>
              </thead>
              <tbody>
                {tasksQuery.data?.items.map((task) => (
                  <tr key={task.id}>
                    <td>
                      <div className="font-medium text-slate-900">{task.title}</div>
                      {task.description ? (
                        <div className="max-w-xs truncate text-xs text-slate-500">
                          {task.description}
                        </div>
                      ) : null}
                    </td>
                    <td>
                      <Badge tone="neutral">{t(`tasks:categories.${task.category}`)}</Badge>
                    </td>
                    <td>
                      <Badge tone={priorityTone[task.priority]}>
                        {t(`tasks:priorities.${task.priority}`)}
                      </Badge>
                    </td>
                    <td>
                      <Badge tone={statusTone[task.status]}>
                        {t(`tasks:statuses.${task.status}`)}
                      </Badge>
                    </td>
                    <td className="whitespace-nowrap text-xs text-slate-500">
                      {formatDate(task.created_at, i18n.language)}
                    </td>
                    <td>
                      <div className="flex justify-end gap-1">
                        <Link
                          to="/schedule"
                          state={{ taskId: task.id }}
                          className="rounded-lg px-2.5 py-1.5 text-xs font-medium text-brand-600 hover:bg-brand-50"
                        >
                          {t("tasks:schedule")}
                        </Link>
                        <Button variant="ghost" size="sm" onClick={() => openEdit(task)}>
                          {t("common:actions.edit")}
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-rose-600 hover:bg-rose-50"
                          onClick={() => setDeleteTarget(task)}
                        >
                          {t("common:actions.delete")}
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {(tasksQuery.data?.total ?? 0) > 10 ? (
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
        open={formOpen}
        title={editing ? t("tasks:editTask") : t("tasks:newTask")}
        onClose={() => setFormOpen(false)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setFormOpen(false)}>
              {t("common:actions.cancel")}
            </Button>
            <Button type="submit" form="task-form" disabled={saveMutation.isPending}>
              {t("common:actions.save")}
            </Button>
          </>
        }
      >
        <form id="task-form" className="space-y-4" onSubmit={submitForm}>
          {formError ? <Alert tone="danger">{formError}</Alert> : null}

          <Field label={t("tasks:fields.title")}>
            <Input
              required
              maxLength={200}
              value={form.title}
              placeholder={t("tasks:titlePlaceholder")}
              onChange={(event) => setForm({ ...form, title: event.target.value })}
            />
          </Field>

          <Field label={t("tasks:fields.description")}>
            <Textarea
              value={form.description}
              placeholder={t("tasks:descriptionPlaceholder")}
              onChange={(event) => setForm({ ...form, description: event.target.value })}
            />
          </Field>

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label={t("tasks:fields.category")}>
              <Select
                value={form.category}
                onChange={(event) =>
                  setForm({ ...form, category: event.target.value as Category })
                }
              >
                {(["study", "work", "sport", "personal"] as Category[]).map((value) => (
                  <option key={value} value={value}>
                    {t(`tasks:categories.${value}`)}
                  </option>
                ))}
              </Select>
            </Field>

            <Field label={t("tasks:fields.priority")}>
              <Select
                value={form.priority}
                onChange={(event) =>
                  setForm({ ...form, priority: event.target.value as Priority })
                }
              >
                {(["low", "normal", "high"] as Priority[]).map((value) => (
                  <option key={value} value={value}>
                    {t(`tasks:priorities.${value}`)}
                  </option>
                ))}
              </Select>
            </Field>

            <Field label={t("tasks:fields.estimate")}>
              <Input
                type="number"
                min={1}
                value={form.estimated_minutes}
                placeholder={t("tasks:estimatePlaceholder")}
                onChange={(event) =>
                  setForm({ ...form, estimated_minutes: event.target.value })
                }
              />
            </Field>

            {editing ? (
              <Field label={t("tasks:fields.status")}>
                <Select
                  value={form.status}
                  onChange={(event) =>
                    setForm({ ...form, status: event.target.value as TaskStatus })
                  }
                >
                  {(Object.keys(statusTone) as TaskStatus[]).map((value) => (
                    <option key={value} value={value}>
                      {t(`tasks:statuses.${value}`)}
                    </option>
                  ))}
                </Select>
              </Field>
            ) : null}
          </div>
        </form>
      </Modal>

      <Modal
        open={deleteTarget !== null}
        title={t("tasks:deleteTitle")}
        onClose={() => setDeleteTarget(null)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleteTarget(null)}>
              {t("common:actions.cancel")}
            </Button>
            <Button
              variant="danger"
              disabled={deleteMutation.isPending}
              onClick={() => deleteTarget && deleteMutation.mutate(deleteTarget)}
            >
              {t("common:actions.delete")}
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">{t("tasks:deleteBody")}</p>
        {deleteTarget ? (
          <p className="mt-2 text-sm font-medium text-slate-900">{deleteTarget.title}</p>
        ) : null}
      </Modal>
    </div>
  );
}
