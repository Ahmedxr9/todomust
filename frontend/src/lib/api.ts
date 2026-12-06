import type {
  AnalyticsSummary,
  AppNotification,
  AuditEntry,
  Category,
  CategoryMinutes,
  ContactMessage,
  ContactStatus,
  HealthStatus,
  Locale,
  Metrics,
  NotificationPage,
  NotificationPreferences,
  Page,
  Priority,
  Report,
  ReportType,
  Role,
  ScheduleResponse,
  Session,
  SessionStatus,
  Task,
  TaskStatus,
  TimeBreakdown,
  TokenResponse,
  TrendBucket,
  User,
} from "./types";

const PREFIX = "/api/v1";
const TOKEN_KEY = "todomust.access_token";

let accessToken: string | null = localStorage.getItem(TOKEN_KEY);
let refreshPromise: Promise<boolean> | null = null;

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(status: number, message: string, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

export function setAccessToken(token: string | null): void {
  accessToken = token;
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export function hasAccessToken(): boolean {
  return Boolean(accessToken);
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  auth?: boolean;
  retry?: boolean;
  query?: Record<string, string | number | undefined | null>;
}

function buildQuery(query?: RequestOptions["query"]): string {
  if (!query) return "";
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, String(value));
    }
  }
  const encoded = params.toString();
  return encoded ? `?${encoded}` : "";
}

async function tryRefresh(): Promise<boolean> {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      try {
        const response = await fetch(`${PREFIX}/auth/refresh`, {
          method: "POST",
          credentials: "include",
        });
        if (!response.ok) return false;
        const data = (await response.json()) as TokenResponse;
        setAccessToken(data.access_token);
        return true;
      } catch {
        return false;
      } finally {
        refreshPromise = null;
      }
    })();
  }
  return refreshPromise;
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, auth = true, retry = true, query } = options;
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (auth && accessToken) headers.Authorization = `Bearer ${accessToken}`;

  const response = await fetch(`${PREFIX}${path}${buildQuery(query)}`, {
    method,
    headers,
    credentials: "include",
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (response.status === 401 && auth && retry) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      return request<T>(path, { ...options, retry: false });
    }
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(
      response.status,
      (data && (data.detail as string)) || "Request failed",
      data?.code as string | undefined,
    );
  }
  return data as T;
}

// ---- auth ----
export const api = {
  register(payload: {
    email: string;
    password: string;
    display_name?: string;
    locale?: Locale;
  }) {
    return request<User>("/auth/register", {
      method: "POST",
      body: payload,
      auth: false,
    });
  },

  async login(email: string, password: string): Promise<TokenResponse> {
    const tokens = await request<TokenResponse>("/auth/login", {
      method: "POST",
      body: { email, password },
      auth: false,
    });
    setAccessToken(tokens.access_token);
    return tokens;
  },

  async logout(): Promise<void> {
    try {
      await request<void>("/auth/logout", { method: "POST" });
    } finally {
      setAccessToken(null);
    }
  },

  me() {
    return request<User>("/auth/me");
  },

  updateLocale(locale: Locale) {
    return request<User>("/auth/me/locale", {
      method: "PATCH",
      body: { locale },
    });
  },

  // ---- tasks ----
  listTasks(params: {
    status?: TaskStatus;
    category?: Category;
    q?: string;
    page?: number;
    page_size?: number;
  } = {}) {
    return request<Page<Task>>("/tasks", { query: params });
  },

  createTask(payload: {
    title: string;
    description?: string | null;
    category: Category;
    priority: Priority;
    estimated_minutes?: number | null;
  }) {
    return request<Task>("/tasks", { method: "POST", body: payload });
  },

  updateTask(
    taskId: string,
    payload: Partial<{
      title: string;
      description: string | null;
      category: Category;
      priority: Priority;
      status: TaskStatus;
      estimated_minutes: number | null;
    }>,
  ) {
    return request<Task>(`/tasks/${taskId}`, { method: "PATCH", body: payload });
  },

  deleteTask(taskId: string) {
    return request<void>(`/tasks/${taskId}`, { method: "DELETE" });
  },

  // ---- schedule ----
  getSchedule(from: string, to: string) {
    return request<ScheduleResponse>("/schedule", { query: { from, to } });
  },

  createSession(taskId: string, startAt: string, endAt: string) {
    return request<Session>(`/tasks/${taskId}/sessions`, {
      method: "POST",
      body: { start_at: startAt, end_at: endAt },
    });
  },

  updateSession(
    sessionId: string,
    payload: Partial<{ start_at: string; end_at: string; status: SessionStatus; actual_minutes: number }>,
  ) {
    return request<Session>(`/sessions/${sessionId}`, {
      method: "PATCH",
      body: payload,
    });
  },

  deleteSession(sessionId: string) {
    return request<void>(`/sessions/${sessionId}`, { method: "DELETE" });
  },

  // ---- admin ----
  adminListUsers(params: {
    search?: string;
    role?: Role;
    status?: "ACTIVE" | "BLOCKED";
    page?: number;
    page_size?: number;
  } = {}) {
    return request<Page<User>>("/admin/users", { query: params });
  },

  adminUpdateUser(userId: string, payload: { role?: Role; status?: "ACTIVE" | "BLOCKED" }) {
    return request<User>(`/admin/users/${userId}`, { method: "PATCH", body: payload });
  },

  adminResetPassword(userId: string, password: string) {
    return request<void>(`/admin/users/${userId}/reset-password`, {
      method: "POST",
      body: { password },
    });
  },

  adminListUserTasks(userId: string) {
    return request<Page<Task>>(`/admin/users/${userId}/tasks`);
  },

  adminListAudit(params: {
    action?: string;
    actor_id?: string;
    from?: string;
    to?: string;
    page?: number;
    page_size?: number;
  } = {}) {
    return request<Page<AuditEntry>>("/admin/audit", { query: params });
  },

  // ---- analytics ----
  analyticsSummary() {
    return request<AnalyticsSummary>("/analytics/summary");
  },

  analyticsTrend(from: string, to: string) {
    return request<{ buckets: TrendBucket[] }>("/analytics/trend", {
      query: { from, to },
    });
  },

  analyticsCategories(from: string, to: string) {
    return request<{ categories: CategoryMinutes[] }>("/analytics/categories", {
      query: { from, to },
    });
  },

  analyticsTime(from: string, to: string) {
    return request<TimeBreakdown>("/analytics/time", { query: { from, to } });
  },

  // ---- notifications ----
  listNotifications(page = 1, pageSize = 20) {
    return request<NotificationPage>("/notifications", {
      query: { page, page_size: pageSize },
    });
  },

  markNotificationRead(notificationId: string) {
    return request<AppNotification>(`/notifications/${notificationId}/read`, {
      method: "PATCH",
    });
  },

  markAllNotificationsRead() {
    return request<{ updated: number }>("/notifications/read-all", {
      method: "POST",
    });
  },

  getNotificationPreferences() {
    return request<NotificationPreferences>("/notifications/preferences");
  },

  updateNotificationPreferences(payload: Partial<NotificationPreferences>) {
    return request<NotificationPreferences>("/notifications/preferences", {
      method: "PATCH",
      body: payload,
    });
  },

  // ---- reports ----
  async downloadReport(
    type: ReportType,
    from: string,
    to: string,
    userId?: string,
  ): Promise<void> {
    const path = `/reports/${type === "TASKS" ? "tasks" : "sessions"}`;
    const blob = await requestBlob(path, { from, to, user_id: userId });
    saveBlob(blob, `todomust-${type.toLowerCase()}-${from}-${to}.csv`);
  },

  reportHistory(page = 1, pageSize = 20) {
    return request<Page<Report>>("/reports/history", {
      query: { page, page_size: pageSize },
    });
  },

  // ---- contact ----
  submitContact(payload: {
    name: string;
    email: string;
    subject: string;
    body: string;
  }) {
    return request<{ detail: string; code: string }>("/contact", {
      method: "POST",
      body: payload,
      auth: false,
    });
  },

  adminListContactMessages(params: {
    status?: ContactStatus;
    page?: number;
    page_size?: number;
  } = {}) {
    return request<Page<ContactMessage>>("/admin/contact-messages", {
      query: params,
    });
  },

  adminGetContactMessage(messageId: string) {
    return request<ContactMessage>(`/admin/contact-messages/${messageId}`);
  },

  adminUpdateContactMessage(messageId: string, status: ContactStatus) {
    return request<ContactMessage>(`/admin/contact-messages/${messageId}`, {
      method: "PATCH",
      body: { status },
    });
  },

  // ---- monitoring ----
  health() {
    return request<HealthStatus>("/health", { auth: false });
  },

  adminMetrics(from: string, to: string) {
    return request<Metrics>("/admin/metrics", { query: { from, to } });
  },
};

async function requestBlob(
  path: string,
  query: Record<string, string | number | undefined | null>,
): Promise<Blob> {
  const headers: Record<string, string> = {};
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
  let response = await fetch(`${PREFIX}${path}${buildQuery(query)}`, {
    headers,
    credentials: "include",
  });
  if (response.status === 401) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      response = await fetch(`${PREFIX}${path}${buildQuery(query)}`, {
        headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
        credentials: "include",
      });
    }
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new ApiError(
      response.status,
      (data && (data.detail as string)) || "Request failed",
      data?.code as string | undefined,
    );
  }
  return response.blob();
}

function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
