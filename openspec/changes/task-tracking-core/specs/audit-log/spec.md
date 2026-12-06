# Spec Delta

## Purpose

Provides an accountable, tamper-resistant record of administrative actions that touch user data.

## ADDED Requirements

### Requirement: Record administrative access
The system SHALL record an audit entry for every administrator read or write of another user's data. Each entry SHALL include the acting administrator, the action, the affected entity and its identifier, the timestamp, the source address, and the outcome.

#### Scenario: Successful administrative read
- **WHEN** an administrator retrieves another user's tasks
- **THEN** an audit entry is stored with the action, the acting administrator, the target user, and a success outcome

#### Scenario: Rejected administrative action
- **WHEN** an administrative action is rejected by validation or authorization after reaching the business layer
- **THEN** the audit entry records the failure outcome rather than success

### Requirement: Read the audit log
The system SHALL let an administrator read the audit log with filters for actor, action, and date range, ordered newest first with pagination.

#### Scenario: Filtering by action
- **WHEN** an administrator filters the audit log by a specific action
- **THEN** only entries for that action are returned, newest first

#### Scenario: Non-admin reads the audit log
- **WHEN** a `USER` attempts to read the audit log
- **THEN** the system returns a forbidden error and no entries

### Requirement: Immutable audit entries
The system SHALL NOT expose any operation that edits or deletes an audit entry.

#### Scenario: Attempting to delete an audit entry
- **WHEN** any client calls an API operation that would modify or remove an audit entry
- **THEN** the system responds with a not-found or method-not-allowed error and the entry remains unchanged
