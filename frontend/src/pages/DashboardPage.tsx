import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { Badge, Card, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthContext";
import { api } from "@/lib/api";
import {
  formatDate,
  formatNumber,
  formatTime,
  startOfWeek,
} from "@/lib/format";
import type { SessionStatus, TaskStatus } from "@/lib/types";

const statusTone: Record<TaskStatus, "neutral" | "info" | "success" | "danger"> = {
  TODO: "neutral",
  IN_PROGRESS: "info",
  DONE: "success",
  CANCELLED: "danger",
};

const sessionTone: Record<SessionStatus, "info" | "success" | "danger"> = {
  PLANNED: "info",
  DONE: "success",
  MISSED: "danger",
};

const statusBarColor: Record<TaskStatus, string> = {
  TODO: "bg-slate-300",
  IN_PROGRESS: "bg-brand-500",
  DONE: "bg-emerald-500",
  CANCELLED: "bg-rose-400",
};

export function DashboardPage() {
  const { t, i18n } = useTranslation(["dashboard", "tasks", "schedule"]);
  const { user } = useAuth();

  const tasksQuery = useQuery({
    queryKey: ["tasks", "dashboard"],
    queryFn: () => api.listTasks({ page_size: 100 }),
  });

  const dayStart = new Date();
  dayStart.setHours(0, 0, 0, 0);
  const dayEnd = new Date(dayStart);
  dayEnd.setDate(dayEnd.getDate() + 1);

  const scheduleQuery = useQuery({
    queryKey: ["schedule", "today", dayStart.toISOString()],
    queryFn: () => api.getSchedule(dayStart.toISOString(), dayEnd.toISOString()),
  });

  if (tasksQuery.isLoading || scheduleQuery.isLoading) {
    return <Spinner label={t("common:loading")} />;
  }

  if (tasksQuery.isError || scheduleQuery.isError || !tasksQuery.data || !scheduleQuery.data) {
    return <EmptyState title={t("common:error")} />;
  }

  const tasks = tasksQuery.data.items;
  const sessions = scheduleQuery.data.sessions;

  const openTasks = tasks.filter(
    (task) => task.status === "TODO" || task.status === "IN_PROGRESS",
  ).length;
  const doneTasks = tasks.filter((task) => task.status === "DONE").length;
  const counted = tasks.filter((task) => task.status !== "CANCELLED").length;
  const completion = counted === 0 ? 0 : Math.round((doneTasks / counted) * 100);
  const plannedMinutes = sessions.reduce(
    (total, session) =>
      total + Math.max(0, (new Date(session.end_at).getTime() - new Date(session.start_at).getTime()) / 60000),
    0,
  );

  const counts: Record<TaskStatus, number> = {
    TODO: 0,
    IN_PROGRESS: 0,
    DONE: 0,
    CANCELLED: 0,
  };
  for (const task of tasks) counts[task.status] += 1;

  const weekStart = startOfWeek(new Date());

  return (
    <div>
      <PageHeader
        title={t("dashboard:greeting", { name: user?.display_name ?? "" })}
        subtitle={t("dashboard:subtitle")}
        actions={
          <>
            <Link
              to="/tasks"
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-brand-700"
            >
              {t("dashboard:newTask")}
            </Link>
            <Link
              to="/schedule"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
            >
              {t("dashboard:openSchedule")}
            </Link>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card className="p-4">
          <p className="text-sm text-slate-500">{t("dashboard:openTasks")}</p>
          <p className="mt-1 text-3xl font-semibold text-slate-900">{formatNumber(openTasks, i18n.language)}</p>
          <p className="mt-1 text-xs text-slate-400">{t("dashboard:openTasksHint")}</p>
        </Card>
        <Card className="p-4">
          <p className="text-sm text-slate-500">{t("dashboard:doneTasks")}</p>
          <p className="mt-1 text-3xl font-semibold text-slate-900">{formatNumber(doneTasks, i18n.language)}</p>
          <p className="mt-1 text-xs text-slate-400">
            {t("dashboard:completionRate")}: {formatNumber(completion, i18n.language)}%
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-sm text-slate-500">{t("dashboard:plannedToday")}</p>
          <p className="mt-1 text-3xl font-semibold text-slate-900">{formatNumber(sessions.length, i18n.language)}</p>
          <p className="mt-1 text-xs text-slate-400">{formatDate(dayStart, i18n.language)}</p>
        </Card>
        <Card className="p-4">
          <p className="text-sm text-slate-500">{t("dashboard:minutesToday")}</p>
          <p className="mt-1 text-3xl font-semibold text-slate-900">
            {formatNumber(Math.round(plannedMinutes), i18n.language)}
          </p>
          <p className="mt-1 text-xs text-slate-400">{t("dashboard:minutes", { count: Math.round(plannedMinutes) })}</p>
        </Card>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card className="p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">{t("dashboard:today")}</h2>
            <Link to="/schedule" className="text-sm font-medium text-brand-600 hover:text-brand-700">
              {t("dashboard:openSchedule")}
            </Link>
          </div>

          {sessions.length === 0 ? (
            <EmptyState title={t("dashboard:noToday")} />
          ) : (
            <ul className="space-y-2">
              {sessions
                .slice()
                .sort((a, b) => a.start_at.localeCompare(b.start_at))
                .map((session) => (
                  <li
                    key={session.id}
                    className="flex flex-wrap items-center gap-3 rounded-lg border border-slate-200 px-3 py-2"
                  >
                    <span className="w-24 shrink-0 text-sm font-medium text-slate-600">
                      {formatTime(session.start_at, i18n.language)} –{" "}
                      {formatTime(session.end_at, i18n.language)}
                    </span>
                    <span className="min-w-0 flex-1 truncate text-sm text-slate-900">
                      {session.task_title}
                    </span>
                    <Badge tone="neutral">{t(`tasks:categories.${session.category}`)}</Badge>
                    <Badge tone={sessionTone[session.status]}>
                      {t(`schedule:statuses.${session.status}`)}
                    </Badge>
                  </li>
                ))}
            </ul>
          )}
        </Card>

        <div className="space-y-6">
          <Card className="p-5">
            <h2 className="text-base font-semibold text-slate-900">{t("dashboard:taskProgress")}</h2>
            <p className="mt-1 text-xs text-slate-500">
              {t("schedule:weekOf", { date: formatDate(weekStart, i18n.language) })}
            </p>

            <div className="mt-4 flex h-3 overflow-hidden rounded-full bg-slate-100">
              {(Object.keys(counts) as TaskStatus[]).map((status) =>
                counts[status] > 0 ? (
                  <div
                    key={status}
                    className={statusBarColor[status]}
                    style={{ width: `${(counts[status] / Math.max(tasks.length, 1)) * 100}%` }}
                    title={`${t(`tasks:statuses.${status}`)}: ${counts[status]}`}
                  />
                ) : null,
              )}
            </div>

            <ul className="mt-4 space-y-2">
              {(Object.keys(counts) as TaskStatus[]).map((status) => (
                <li key={status} className="flex items-center justify-between text-sm">
                  <span className="flex items-center gap-2 text-slate-600">
                    <span className={`h-2.5 w-2.5 rounded-full ${statusBarColor[status]}`} />
                    {t(`tasks:statuses.${status}`)}
                  </span>
                  <span className="font-medium text-slate-900">
                    {formatNumber(counts[status], i18n.language)}
                  </span>
                </li>
              ))}
            </ul>
          </Card>

          <Card className="p-5">
            <h2 className="text-base font-semibold text-slate-900">{t("dashboard:quickLinks")}</h2>
            <div className="mt-3 space-y-2">
              <Link
                to="/tasks"
                className="block rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 transition hover:border-brand-300 hover:bg-brand-50"
              >
                {t("dashboard:newTask")}
              </Link>
              <Link
                to="/schedule"
                className="block rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 transition hover:border-brand-300 hover:bg-brand-50"
              >
                {t("dashboard:openSchedule")}
              </Link>
              {user?.role === "ADMIN" ? (
                <Link
                  to="/admin/users"
                  className="block rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 transition hover:border-brand-300 hover:bg-brand-50"
                >
                  {t("dashboard:manageUsers")}
                </Link>
              ) : null}
            </div>
          </Card>
        </div>
      </div>

      <div className="mt-6 flex flex-wrap gap-2 text-xs text-slate-400">
        {(Object.keys(statusTone) as TaskStatus[]).map((status) => (
          <Badge key={status} tone={statusTone[status]}>
            {t(`tasks:statuses.${status}`)}
          </Badge>
        ))}
      </div>
    </div>
  );
}
