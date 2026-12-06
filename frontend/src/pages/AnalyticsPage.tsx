import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Button, Card, EmptyState, Field, Input, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { addDays, formatDayMonth, formatNumber, toDateInput } from "@/lib/format";
import type { Category } from "@/lib/types";

const CATEGORY_COLORS: Record<Category, string> = {
  study: "#2563eb",
  work: "#7c3aed",
  sport: "#059669",
  personal: "#d97706",
};

function defaultRange(days: number): { from: string; to: string } {
  const to = new Date();
  return { from: toDateInput(addDays(to, -(days - 1))), to: toDateInput(to) };
}

export function AnalyticsPage() {
  const { t, i18n } = useTranslation(["analytics", "common"]);
  const [range, setRange] = useState(() => defaultRange(30));
  const [applied, setApplied] = useState(range);

  const summaryQuery = useQuery({
    queryKey: ["analytics", "summary"],
    queryFn: () => api.analyticsSummary(),
  });

  const trendQuery = useQuery({
    queryKey: ["analytics", "trend", applied],
    queryFn: () => api.analyticsTrend(applied.from, applied.to),
  });

  const categoriesQuery = useQuery({
    queryKey: ["analytics", "categories", applied],
    queryFn: () => api.analyticsCategories(applied.from, applied.to),
  });

  const timeQuery = useQuery({
    queryKey: ["analytics", "time", applied],
    queryFn: () => api.analyticsTime(applied.from, applied.to),
  });

  const loading =
    summaryQuery.isLoading ||
    trendQuery.isLoading ||
    categoriesQuery.isLoading ||
    timeQuery.isLoading;
  const failed =
    summaryQuery.isError || trendQuery.isError || categoriesQuery.isError || timeQuery.isError;

  const summary = summaryQuery.data;
  const buckets = trendQuery.data?.buckets ?? [];
  const categories = categoriesQuery.data?.categories ?? [];
  const time = timeQuery.data;

  const hasData =
    buckets.some((bucket) => bucket.planned > 0 || bucket.completed > 0) ||
    categories.some((item) => item.minutes > 0) ||
    Boolean(time && time.planned_minutes > 0);

  const trendData = buckets.map((bucket) => ({
    ...bucket,
    label: formatDayMonth(`${bucket.date}T00:00:00`, i18n.language),
  }));

  const categoryData = categories.map((item) => ({
    ...item,
    label: t(`analytics:categoryNames.${item.category}`),
  }));

  const timeData = (time?.by_category ?? []).map((item) => ({
    ...item,
    label: t(`analytics:categoryNames.${item.category}`),
  }));

  function applyPreset(days: number) {
    const next = defaultRange(days);
    setRange(next);
    setApplied(next);
  }

  return (
    <div>
      <PageHeader title={t("analytics:title")} subtitle={t("analytics:subtitle")} />

      <Card className="mb-4 p-3">
        <div className="flex flex-wrap items-end gap-2">
          <div className="w-40">
            <Field label={t("analytics:from")}>
              <Input
                type="date"
                value={range.from}
                max={range.to}
                onChange={(event) => setRange({ ...range, from: event.target.value })}
              />
            </Field>
          </div>
          <div className="w-40">
            <Field label={t("analytics:to")}>
              <Input
                type="date"
                value={range.to}
                min={range.from}
                onChange={(event) => setRange({ ...range, to: event.target.value })}
              />
            </Field>
          </div>
          <Button onClick={() => setApplied(range)}>{t("analytics:apply")}</Button>
          <div className="flex gap-1">
            {[7, 30, 90].map((days) => (
              <Button key={days} variant="secondary" size="sm" onClick={() => applyPreset(days)}>
                {t(`analytics:last${days}`)}
              </Button>
            ))}
          </div>
        </div>
      </Card>

      {failed ? (
        <Card>
          <EmptyState
            title={t("analytics:error")}
            action={
              <Button
                onClick={() => {
                  void summaryQuery.refetch();
                  void trendQuery.refetch();
                  void categoriesQuery.refetch();
                  void timeQuery.refetch();
                }}
              >
                {t("common:actions.retry")}
              </Button>
            }
          />
        </Card>
      ) : loading || !summary ? (
        <Card className="p-6">
          <Spinner label={t("common:loading")} />
        </Card>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Card className="p-4">
              <p className="text-sm text-slate-500">{t("analytics:todayCompleted")}</p>
              <p className="mt-1 text-3xl font-semibold text-slate-900">
                {formatNumber(summary.today.completed, i18n.language)}
                <span className="ml-1 text-base text-slate-400">
                  / {formatNumber(summary.today.planned, i18n.language)}
                </span>
              </p>
              <p className="mt-1 text-xs text-slate-400">
                {t("analytics:todayRate")}:{" "}
                {formatNumber(Math.round(summary.today.completion_rate * 100), i18n.language)}%
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-sm text-slate-500">{t("analytics:weekCompleted")}</p>
              <p className="mt-1 text-3xl font-semibold text-slate-900">
                {formatNumber(summary.week.completed, i18n.language)}
                <span className="ml-1 text-base text-slate-400">
                  / {formatNumber(summary.week.planned, i18n.language)}
                </span>
              </p>
              <p className="mt-1 text-xs text-slate-400">
                {t("analytics:weekRate")}:{" "}
                {formatNumber(Math.round(summary.week.completion_rate * 100), i18n.language)}%
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-sm text-slate-500">{t("analytics:streak")}</p>
              <p className="mt-1 text-3xl font-semibold text-slate-900">
                {formatNumber(summary.streak_days, i18n.language)}
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-sm text-slate-500">{t("analytics:actual")}</p>
              <p className="mt-1 text-3xl font-semibold text-slate-900">
                {formatNumber(time?.actual_minutes ?? 0, i18n.language)}
                <span className="ml-1 text-base text-slate-400">/ {formatNumber(time?.planned_minutes ?? 0, i18n.language)} {t("analytics:minutes")}</span>
              </p>
              {time && time.missing_actual > 0 ? (
                <p className="mt-1 text-xs text-amber-600">
                  {t("analytics:missingActual", { count: time.missing_actual })}
                </p>
              ) : null}
            </Card>
          </div>

          {!hasData ? (
            <Card className="mt-6">
              <EmptyState title={t("analytics:empty")} />
            </Card>
          ) : (
            <div className="mt-6 grid gap-6 xl:grid-cols-2">
              <Card className="p-5 xl:col-span-2">
                <h2 className="text-base font-semibold text-slate-900">{t("analytics:trend")}</h2>
                <p className="mt-1 text-xs text-slate-500">{t("analytics:trendHint")}</p>
                <div className="mt-4 h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trendData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="planned"
                        name={t("analytics:planned")}
                        stroke="#94a3b8"
                        strokeWidth={2}
                        dot={false}
                      />
                      <Line
                        type="monotone"
                        dataKey="completed"
                        name={t("analytics:completed")}
                        stroke="#2563eb"
                        strokeWidth={2}
                        dot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card className="p-5">
                <h2 className="text-base font-semibold text-slate-900">{t("analytics:categories")}</h2>
                <p className="mt-1 text-xs text-slate-500">{t("analytics:categoriesHint")}</p>
                <div className="mt-4 h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={categoryData.filter((item) => item.minutes > 0)}
                        dataKey="minutes"
                        nameKey="label"
                        innerRadius={50}
                        outerRadius={90}
                        paddingAngle={2}
                      >
                        {categoryData
                          .filter((item) => item.minutes > 0)
                          .map((item) => (
                            <Cell key={item.category} fill={CATEGORY_COLORS[item.category]} />
                          ))}
                      </Pie>
                      <Tooltip formatter={(value: number) => `${value} ${t("analytics:minutes")}`} />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card className="p-5">
                <h2 className="text-base font-semibold text-slate-900">{t("analytics:time")}</h2>
                <p className="mt-1 text-xs text-slate-500">{t("analytics:timeHint")}</p>
                <div className="mt-4 h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={timeData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="planned_minutes" name={t("analytics:planned")} fill="#94a3b8" />
                      <Bar dataKey="actual_minutes" name={t("analytics:actual")} fill="#059669" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </div>
          )}
        </>
      )}
    </div>
  );
}
