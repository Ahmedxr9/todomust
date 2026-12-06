export type Role = "USER" | "ADMIN";
export type AccountStatus = "ACTIVE" | "BLOCKED";
export type Locale = "en" | "ru";
export type Category = "study" | "work" | "sport" | "personal";
export type Priority = "low" | "normal" | "high";
export type TaskStatus = "TODO" | "IN_PROGRESS" | "DONE" | "CANCELLED";
export type SessionStatus = "PLANNED" | "DONE" | "MISSED";

export interface User {
  id: string;
  email: string;
  display_name: string;
  role: Role;
  status: AccountStatus;
  locale: Locale;
  created_at: string;
  last_login_at: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface Task {
  id: string;
  user_id: string;
  title: string;
  description: string | null;
  category: Category;
  priority: Priority;
  status: TaskStatus;
  estimated_minutes: number | null;
  created_at: string;
  completed_at: string | null;
}

export interface SessionConflict {
  session_id: string;
  task_title: string;
  start_at: string;
  end_at: string;
}

export interface Session {
  id: string;
  task_id: string;
  task_title: string;
  category: Category;
  start_at: string;
  end_at: string;
  actual_minutes: number | null;
  status: SessionStatus;
  overlaps: SessionConflict[];
}

export interface ScheduleResponse {
  sessions: Session[];
}

export interface AuditEntry {
  id: string;
  actor_id: string | null;
  action: string;
  entity: string;
  entity_id: string | null;
  outcome: string;
  ip: string | null;
  created_at: string;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

// ---- analytics ----
export interface PeriodCounts {
  planned: number;
  completed: number;
  completion_rate: number;
}

export interface AnalyticsSummary {
  today: PeriodCounts;
  week: PeriodCounts;
  streak_days: number;
}

export interface TrendBucket {
  date: string;
  planned: number;
  completed: number;
}

export interface CategoryMinutes {
  category: Category;
  minutes: number;
}

export interface CategoryTime {
  category: Category;
  planned_minutes: number;
  actual_minutes: number;
}

export interface TimeBreakdown {
  planned_minutes: number;
  actual_minutes: number;
  difference: number;
  missing_actual: number;
  by_category: CategoryTime[];
}

// ---- notifications ----
export type NotificationStatus = "PENDING" | "SENT" | "EXPIRED" | "CANCELLED";
export type EmailStatus = "SKIPPED" | "SENT" | "FAILED";

export interface AppNotification {
  id: string;
  session_id: string | null;
  status: NotificationStatus;
  channel: string;
  title: string;
  body: string;
  scheduled_for: string;
  sent_at: string | null;
  read_at: string | null;
  muted: boolean;
  email_status: EmailStatus | null;
  created_at: string;
}

export interface NotificationPage extends Page<AppNotification> {
  unread_count: number;
}

export interface NotificationPreferences {
  in_app: boolean;
  email: boolean;
}

// ---- reports ----
export type ReportType = "TASKS" | "SESSIONS";

export interface Report {
  id: string;
  type: ReportType;
  target_user_id: string;
  from_at: string;
  to_at: string;
  locale: string;
  created_at: string;
}

// ---- contact ----
export type ContactStatus = "NEW" | "READ" | "REPLIED";

export interface ContactMessage {
  id: string;
  name: string;
  email: string;
  subject: string;
  body: string;
  status: ContactStatus;
  created_at: string;
}

// ---- monitoring ----
export interface HealthStatus {
  status: string;
  database: string;
}

export interface Metrics {
  from_date: string;
  to_date: string;
  total_accounts: number;
  admins: number;
  users: number;
  active_accounts: number;
  blocked_accounts: number;
  new_registrations: number;
  active_users: number;
  tasks_created: number;
  sessions_planned: number;
  sessions_completed: number;
  completion_rate: number;
}
