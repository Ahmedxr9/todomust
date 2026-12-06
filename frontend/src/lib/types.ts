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
