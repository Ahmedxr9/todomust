# Entity-Relationship Diagram

The `task-tracking-core` change implements `users`, `refresh_tokens`, `tasks`,
`sessions`, and `audit_log`. The tables `notifications`, `reports`, and
`contact_messages` are added by `insights-and-admin` and are shown here so the
diagram matches the full product plan.

```mermaid
erDiagram
    USERS ||--o{ REFRESH_TOKENS : holds
    USERS ||--o{ TASKS : owns
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ REPORTS : requests
    USERS ||--o{ AUDIT_LOG : acts
    USERS ||--o{ CONTACT_MESSAGES : assigned
    TASKS ||--o{ SESSIONS : plans
    SESSIONS ||--o{ NOTIFICATIONS : triggers

    USERS {
        uuid id PK
        string email UK
        string password_hash
        string display_name
        string role "USER | ADMIN"
        string status "ACTIVE | BLOCKED"
        string locale "en | ru"
        timestamptz created_at
        timestamptz last_login_at
    }

    REFRESH_TOKENS {
        uuid id PK
        uuid user_id FK
        string token_hash
        timestamptz expires_at
        timestamptz revoked_at
    }

    TASKS {
        uuid id PK
        uuid user_id FK
        string title
        text description
        string category "study | work | sport | personal"
        string priority "low | normal | high"
        string status "TODO | IN_PROGRESS | DONE | CANCELLED"
        int estimated_minutes
        timestamptz created_at
        timestamptz completed_at
    }

    SESSIONS {
        uuid id PK
        uuid user_id FK
        uuid task_id FK
        timestamptz start_at
        timestamptz end_at
        int actual_minutes
        string status "PLANNED | DONE | MISSED"
        timestamptz created_at
    }

    NOTIFICATIONS {
        uuid id PK
        uuid user_id FK
        uuid session_id FK
        string channel "IN_APP | EMAIL"
        string status "PENDING | SENT | EXPIRED | CANCELLED"
        string title
        text body
        timestamptz scheduled_for
        timestamptz sent_at
        timestamptz read_at
        string email_status
    }

    REPORTS {
        uuid id PK
        uuid user_id FK
        string type "TASKS | SESSIONS"
        json params
        string locale
        timestamptz created_at
    }

    AUDIT_LOG {
        uuid id PK
        uuid actor_id FK
        string action
        string entity
        uuid entity_id
        string outcome
        string ip
        timestamptz created_at
    }

    CONTACT_MESSAGES {
        uuid id PK
        string name
        string email
        string subject
        text body
        string status "NEW | READ | REPLIED"
        uuid assigned_to FK
        timestamptz created_at
    }
```

## Indexes

| Table | Index | Purpose |
|---|---|---|
| `users` | unique `email` | login lookup |
| `refresh_tokens` | `user_id`, unique `token_hash` | rotation and revocation |
| `tasks` | `(user_id, status)`, `(user_id, created_at)` | task lists and exports |
| `sessions` | `(user_id, start_at)`, `task_id` | calendar range and cascades |
| `notifications` | `(status, scheduled_for)`, `(user_id, read_at)` | dispatcher claims and inbox |
| `reports` | `(user_id, created_at)` | export history |
| `audit_log` | `(created_at)`, `(actor_id)`, `(action)` | audit browsing |
| `contact_messages` | `(status, created_at)` | admin inbox (planned) |

## Notes

- Primary keys are application-generated UUIDv4 values (`uuid.uuid4`), not database defaults.
- All timestamps are `timestamptz` stored in UTC; API payloads carry ISO-8601 offsets.
- `audit_log` is append-only: no API operation updates or deletes rows.
- Deleting a task cascades to its sessions; blocking a user is preferred over deleting because the MVP exposes no user deletion.
- `refresh_tokens` stores only a SHA-256 hash of the cookie value, never the raw token.
