import type {
  AuditEntry,
  Category,
  Locale,
  Page,
  Priority,
  Role,
  ScheduleResponse,
  Session,
  SessionStatus,
  Task,
  TaskStatus,
  TokenResponse,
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
};
