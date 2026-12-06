import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useLocation } from "react-router-dom";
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
import { ApiError, api } from "@/lib/api";
import {
  addDays,
  combineDateAndTime,
  formatDate,
  formatTime,
  formatWeekday,
  startOfWeek,
  toDateInput,
  toTimeInput,
} from "@/lib/format";
import type { Session, SessionStatus } from "@/lib/types";

const HOUR_HEIGHT = 40;
const HOURS = Array.from({ length: 24 }, (_, index) => index);

const statusClasses: Record<SessionStatus, string> = {
  PLANNED: "border-brand-300 bg-brand-100 text-brand-800",
  DONE: "border-emerald-300 bg-emerald-100 text-emerald-800",
  MISSED: "border-rose-300 bg-rose-100 text-rose-800",
};

const statusTone: Record<SessionStatus, "info" | "success" | "danger"> = {
  PLANNED: "info",
  DONE: "success",
  MISSED: "danger",
};

function minutesOfDay(value: Date): number {
  return value.getHours() * 60 + value.getMinutes();
}

function sessionMinutes(session: Session) {
  const start = new Date(session.start_at);
  const end = new Date(session.end_at);
  const startMinutes = minutesOfDay(start);
  const endMinutes = start.toDateString() === end.toDateString() ? minutesOfDay(end) : 24 * 60;
  return { startMinutes, endMinutes: Math.max(endMinutes, startMinutes + 15) };
}

export function SchedulePage() {
  const { t, i18n } = useTranslation(["schedule", "tasks", "common"]);
  const toast = useToast();
  const queryClient = useQueryClient();
  const location = useLocation();
  const initialTaskId = (location.state as { taskId?: string } | null)?.taskId;

  const [anchor, setAnchor] = useState(() => startOfWeek(new Date()));
  const [selectedTaskId, setSelectedTaskId] = useState(initialTaskId ?? "");

  const [createOpen, setCreateOpen] = useState(false);
  const [createDate, setCreateDate] = useState(new Date());
  const [startTime, setStartTime] = useState("09:00");
  const [endTime, setEndTime] = useState("10:00");
  const [createError, setCreateError] = useState<string | null>(null);

  const [detailId, setDetailId] = useState<string | null>(null);
  const [actualMinutes, setActualMinutes] = useState("");

  const days = useMemo(() => Array.from({ length: 7 }, (_, index) => addDays(anchor, index)), [anchor]);
  const weekStart = days[0];
  const weekEnd = addDays(days[6], 1);

  const tasksQuery = useQuery({
    queryKey: ["tasks", "schedule-options"],
    queryFn: () => api.listTasks({ page_size: 100 }),
  });

  const scheduleQuery = useQuery({
    queryKey: ["schedule", weekStart.toISOString(), weekEnd.toISOString()],
    queryFn: () => api.getSchedule(weekStart.toISOString(), weekEnd.toISOString()),
  });

  const tasks = tasksQuery.data?.items ?? [];
  const sessions = scheduleQuery.data?.sessions ?? [];

  useEffect(() => {
    if (!selectedTaskId && tasks.length > 0) {
      setSelectedTaskId(tasks[0].id);
    }
  }, [selectedTaskId, tasks]);

  const selectedSession = sessions.find((session) => session.id === detailId) ?? null;

  const createMutation = useMutation({
    mutationFn: async () => {
      const start = combineDateAndTime(createDate, startTime);
      const end = combineDateAndTime(createDate, endTime);
      if (end <= start) throw new ApiError(400, t("schedule:invalidRange"));
      return api.createSession(selectedTaskId, start.toISOString(), end.toISOString());
    },
    onSuccess: async (created) => {
      await queryClient.invalidateQueries({ queryKey: ["schedule"] });
      await queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      if (created.overlaps.length > 0) {
        toast.push(t("schedule:overlapWarning", { count: created.overlaps.length }), "danger");
      } else {
        toast.push(t("schedule:created"), "success");
      }
      setCreateOpen(false);
    },
    onError: (error) => {
      setCreateError(error instanceof ApiError ? error.message : t("common:error"));
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ status }: { status: SessionStatus }) => {
      if (!selectedSession) throw new Error("no session");
      const payload: { status: SessionStatus; actual_minutes?: number } = { status };
      if (status === "DONE") {
        const duration =
          (new Date(selectedSession.end_at).getTime() -
            new Date(selectedSession.start_at).getTime()) /
          60000;
        const parsed = actualMinutes ? Number(actualMinutes) : Math.round(duration);
        if (Number.isFinite(parsed) && parsed >= 0) payload.actual_minutes = Math.round(parsed);
      }
      return api.updateSession(selectedSession.id, payload);
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["schedule"] });
      await queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.push(t("schedule:updated"), "success");
      setDetailId(null);
    },
    onError: (error) => {
      toast.push(error instanceof ApiError ? error.message : t("common:error"), "danger");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (sessionId: string) => api.deleteSession(sessionId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["schedule"] });
      await queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.push(t("schedule:deleted"), "success");
      setDetailId(null);
    },
    onError: (error) => {
      toast.push(error instanceof ApiError ? error.message : t("common:error"), "danger");
    },
  });

  function openCreate(date: Date, hour = 9) {
    setCreateDate(date);
    setStartTime(`${String(hour).padStart(2, "0")}:00`);
    setEndTime(`${String(Math.min(hour + 1, 23)).padStart(2, "0")}:00`);
    setCreateError(null);
    setCreateOpen(true);
  }

  function openDetail(session: Session) {
    setDetailId(session.id);
    setActualMinutes(session.actual_minutes === null ? "" : String(session.actual_minutes));
  }

  const createStart = combineDateAndTime(createDate, startTime);
  const createEnd = combineDateAndTime(createDate, endTime);
  const previewConflicts =
    createEnd > createStart
      ? sessions.filter((session) => {
          const sessionStart = new Date(session.start_at);
          const sessionEnd = new Date(session.end_at);
          return sessionStart < createEnd && sessionEnd > createStart;
        })
      : [];

  const now = new Date();
  const isCurrentWeek = days.some((day) => day.toDateString() === now.toDateString());
  const nowTop = ((now.getHours() * 60 + now.getMinutes()) / 60) * HOUR_HEIGHT;

  return (
    <div>
      <PageHeader
        title={t("schedule:title")}
        subtitle={t("schedule:subtitle")}
        actions={
          <>
            <Button variant="secondary" onClick={() => setAnchor(startOfWeek(new Date()))}>
              {t("schedule:today")}
            </Button>
            <Button variant="secondary" onClick={() => setAnchor(addDays(anchor, -7))}>
              ← {t("schedule:prevWeek")}
            </Button>
            <Button variant="secondary" onClick={() => setAnchor(addDays(anchor, 7))}>
              {t("schedule:nextWeek")} →
            </Button>
            <Button
              disabled={!selectedTaskId}
              onClick={() => openCreate(new Date(days[0]))}
            >
              {t("schedule:newSession")}
            </Button>
          </>
        }
      />

      <Card className="mb-4 p-3">
        <div className="flex flex-wrap items-end gap-3">
          <div className="min-w-64 flex-1">
            <Field label={t("schedule:fields.task")}>
              <Select
                value={selectedTaskId}
                disabled={tasks.length === 0}
                onChange={(event) => setSelectedTaskId(event.target.value)}
              >
                {tasks.length === 0 ? (
                  <option value="">{t("schedule:noTasks")}</option>
                ) : (
                  <>
                    <option value="">{t("schedule:chooseTask")}</option>
                    {tasks.map((task) => (
                      <option key={task.id} value={task.id}>
                        {task.title}
                      </option>
                    ))}
                  </>
                )}
              </Select>
            </Field>
          </div>
          <p className="pb-2 text-xs text-slate-500">{t("schedule:selectTaskHint")}</p>
          {tasks.length === 0 ? (
            <Link to="/tasks" className="pb-2 text-xs font-medium text-brand-600">
              {t("tasks:newTask")}
            </Link>
          ) : null}
        </div>
      </Card>

      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-4 py-3">
          <div>
            <p className="text-sm font-semibold text-slate-900">
              {t("schedule:weekOf", { date: formatDate(anchor, i18n.language) })}
            </p>
            <p className="text-xs text-slate-500">
              {formatDate(weekStart, i18n.language)} – {formatDate(days[6], i18n.language)}
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <Badge tone="info">{t("schedule:statuses.PLANNED")}</Badge>
            <Badge tone="success">{t("schedule:statuses.DONE")}</Badge>
            <Badge tone="danger">{t("schedule:statuses.MISSED")}</Badge>
            <span className="inline-flex items-center gap-1">
              <span className="h-3 w-3 rounded border-2 border-amber-400 bg-amber-50" />
              {t("schedule:overlapsTitle")}
            </span>
          </div>
        </div>

        {scheduleQuery.isLoading ? (
          <div className="p-6">
            <Spinner label={t("common:loading")} />
          </div>
        ) : scheduleQuery.isError ? (
          <EmptyState
            title={t("common:error")}
            action={<Button onClick={() => scheduleQuery.refetch()}>{t("common:actions.retry")}</Button>}
          />
        ) : (
          <div className="max-h-[70vh] overflow-auto">
            <div className="min-w-[900px]">
              <div className="sticky top-0 z-20 grid grid-cols-[56px_repeat(7,minmax(0,1fr))] border-b border-slate-200 bg-white">
                <div />
                {days.map((day) => {
                  const isToday = day.toDateString() === now.toDateString();
                  return (
                    <div
                      key={day.toISOString()}
                      className={`border-l border-slate-200 px-2 py-2 text-center ${
                        isToday ? "bg-brand-50" : ""
                      }`}
                    >
                      <div className="text-xs font-medium uppercase tracking-wide text-slate-500">
                        {formatWeekday(day, i18n.language)}
                      </div>
                      <div className={`text-sm font-semibold ${isToday ? "text-brand-700" : "text-slate-800"}`}>
                        {formatDate(day, i18n.language)}
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="grid grid-cols-[56px_repeat(7,minmax(0,1fr))]">
                <div className="relative" style={{ height: HOURS.length * HOUR_HEIGHT }}>
                  {HOURS.map((hour) => (
                    <div
                      key={hour}
                      className="pr-2 text-right text-[11px] leading-none text-slate-400"
                      style={{ height: HOUR_HEIGHT, paddingTop: 2 }}
                    >
                      {hour === 0 ? "" : `${String(hour).padStart(2, "0")}:00`}
                    </div>
                  ))}
                </div>

                {days.map((day) => {
                  const daySessions = sessions
                    .filter((session) => new Date(session.start_at).toDateString() === day.toDateString())
                    .sort((a, b) => a.start_at.localeCompare(b.start_at));
                  const isToday = day.toDateString() === now.toDateString();

                  return (
                    <div
                      key={day.toISOString()}
                      className={`relative border-l border-slate-200 ${isToday ? "bg-brand-50/30" : ""}`}
                      style={{ height: HOURS.length * HOUR_HEIGHT }}
                    >
                      {HOURS.map((hour) => (
                        <button
                          key={hour}
                          type="button"
                          aria-label={`${formatDate(day, i18n.language)} ${hour}:00`}
                          className="block w-full border-b border-slate-100 transition hover:bg-brand-50"
                          style={{ height: HOUR_HEIGHT }}
                          onClick={() => openCreate(day, hour)}
                        />
                      ))}

                      {isToday ? (
                        <div
                          className="pointer-events-none absolute left-0 right-0 z-10 border-t border-rose-500"
                          style={{ top: nowTop }}
                        >
                          <span className="absolute -top-1.5 left-0 h-2.5 w-2.5 rounded-full bg-rose-500" />
                        </div>
                      ) : null}

                      {daySessions.map((session) => {
                        const { startMinutes, endMinutes } = sessionMinutes(session);
                        const top = (startMinutes / 60) * HOUR_HEIGHT;
                        const height = Math.max(((endMinutes - startMinutes) / 60) * HOUR_HEIGHT, 20);
                        const overlapping = session.overlaps.length > 0;
                        return (
                          <button
                            key={session.id}
                            type="button"
                            onClick={() => openDetail(session)}
                            className={`absolute left-1 right-1 z-10 overflow-hidden rounded-md border px-1.5 py-0.5 text-left text-[11px] shadow-sm transition hover:brightness-95 ${
                              statusClasses[session.status]
                            } ${overlapping ? "ring-2 ring-amber-400" : ""}`}
                            style={{ top, height }}
                            title={`${session.task_title} · ${formatTime(session.start_at, i18n.language)}–${formatTime(session.end_at, i18n.language)}`}
                          >
                            <span className="block truncate font-semibold">{session.task_title}</span>
                            <span className="block truncate opacity-80">
                              {formatTime(session.start_at, i18n.language)}–
                              {formatTime(session.end_at, i18n.language)}
                            </span>
                            {overlapping ? (
                              <span className="block truncate font-medium text-amber-800">
                                ⚠ {session.overlaps.length}
                              </span>
                            ) : null}
                          </button>
                        );
                      })}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </Card>

      {sessions.length === 0 && !scheduleQuery.isLoading ? (
        <p className="mt-3 text-sm text-slate-500">{t("schedule:empty")}</p>
      ) : null}

      <Modal
        open={createOpen}
        title={t("schedule:newSession")}
        onClose={() => setCreateOpen(false)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setCreateOpen(false)}>
              {t("common:actions.cancel")}
            </Button>
            <Button
              disabled={createMutation.isPending || !selectedTaskId}
              onClick={() => createMutation.mutate()}
            >
              {t("schedule:create")}
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          {createError ? <Alert tone="danger">{createError}</Alert> : null}
          {previewConflicts.length > 0 ? (
            <Alert tone="warning">
              {t("schedule:overlapWarning", { count: previewConflicts.length })}
            </Alert>
          ) : null}

          <Field label={t("schedule:fields.task")}>
            <Select
              value={selectedTaskId}
              onChange={(event) => setSelectedTaskId(event.target.value)}
            >
              <option value="">{t("schedule:chooseTask")}</option>
              {tasks.map((task) => (
                <option key={task.id} value={task.id}>
                  {task.title}
                </option>
              ))}
            </Select>
          </Field>

          <Field label={t("schedule:fields.date")}>
            <Input
              type="date"
              value={toDateInput(createDate)}
              onChange={(event) => {
                const [year, month, day] = event.target.value.split("-").map(Number);
                setCreateDate(new Date(year, month - 1, day));
              }}
            />
          </Field>

          <div className="grid grid-cols-2 gap-3">
            <Field label={t("schedule:fields.start")}>
              <Input
                type="time"
                value={startTime}
                onChange={(event) => setStartTime(event.target.value)}
              />
            </Field>
            <Field label={t("schedule:fields.end")}>
              <Input
                type="time"
                value={endTime}
                onChange={(event) => setEndTime(event.target.value)}
              />
            </Field>
          </div>
        </div>
      </Modal>

      <Modal
        open={selectedSession !== null}
        title={t("schedule:details")}
        onClose={() => setDetailId(null)}
        footer={
          <>
            <Button
              variant="secondary"
              disabled={updateMutation.isPending}
              onClick={() => updateMutation.mutate({ status: "MISSED" })}
            >
              {t("schedule:markMissed")}
            </Button>
            <Button
              variant="danger"
              disabled={deleteMutation.isPending}
              onClick={() => selectedSession && deleteMutation.mutate(selectedSession.id)}
            >
              {t("schedule:deleteSession")}
            </Button>
            <Button
              disabled={updateMutation.isPending}
              onClick={() => updateMutation.mutate({ status: "DONE" })}
            >
              {t("schedule:markDone")}
            </Button>
          </>
        }
      >
        {selectedSession ? (
          <div className="space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-slate-900">{selectedSession.task_title}</p>
                <p className="mt-1 text-sm text-slate-500">
                  {formatDate(selectedSession.start_at, i18n.language)} ·{" "}
                  {formatTime(selectedSession.start_at, i18n.language)} –{" "}
                  {formatTime(selectedSession.end_at, i18n.language)}
                </p>
              </div>
              <Badge tone={statusTone[selectedSession.status]}>
                {t(`schedule:statuses.${selectedSession.status}`)}
              </Badge>
            </div>

            {selectedSession.overlaps.length > 0 ? (
              <Alert tone="warning">
                <p className="font-medium">{t("schedule:overlapsTitle")}</p>
                <ul className="mt-1 space-y-0.5">
                  {selectedSession.overlaps.map((overlap) => (
                    <li key={overlap.session_id}>
                      {overlap.task_title} · {formatTime(overlap.start_at, i18n.language)}–
                      {formatTime(overlap.end_at, i18n.language)}
                    </li>
                  ))}
                </ul>
              </Alert>
            ) : null}

            <Field label={t("schedule:actualMinutes")} hint={t("schedule:markDone")}>
              <Input
                type="number"
                min={0}
                value={actualMinutes}
                onChange={(event) => setActualMinutes(event.target.value)}
              />
            </Field>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
