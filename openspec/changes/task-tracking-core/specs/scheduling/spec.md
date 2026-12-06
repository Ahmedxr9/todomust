# Spec Delta

## Purpose

Turns tasks into concrete time blocks so that planned work can later be compared with what actually happened.

## ADDED Requirements

### Requirement: Plan a session for a task
The system SHALL let the owner of a task create a session with a start and end time, requiring the end to be after the start. A new session SHALL start in status `PLANNED`.

#### Scenario: Creating a valid session
- **WHEN** a user adds a session to their own task with an end time after the start time
- **THEN** the session is stored with status `PLANNED`

#### Scenario: Invalid time range
- **WHEN** a user adds a session whose end time is not after its start time
- **THEN** the system rejects the request with a validation error and stores nothing

#### Scenario: Session on another user's task
- **WHEN** a user adds a session to a task they do not own
- **THEN** the system returns a not-found error and stores nothing

### Requirement: Week-range schedule query
The system SHALL return the authenticated user's sessions that overlap a requested time range, each with its task's title and category, ordered by start time.

#### Scenario: Reading a week of sessions
- **WHEN** a user requests the schedule for a one-week range
- **THEN** the response contains every session of that user overlapping the range, ordered by start time

#### Scenario: Sessions outside the range are excluded
- **WHEN** a user requests a schedule range
- **THEN** sessions that end before the range starts or start after it ends are not returned

### Requirement: Overlap warning
The system SHALL report when a session overlaps another session of the same user, without preventing the save.

#### Scenario: Overlapping sessions
- **WHEN** a user saves a session whose time range overlaps another of their sessions
- **THEN** the session is saved and the response includes an overlap warning identifying the conflicting session

#### Scenario: Adjacent sessions
- **WHEN** one session ends exactly when the next begins
- **THEN** the response reports no overlap

### Requirement: Update and delete a session
The system SHALL let the owner change a session's times, status, and actual duration, or delete it. Session status SHALL be one of `PLANNED`, `DONE`, or `MISSED`.

#### Scenario: Marking a session as done
- **WHEN** the owner marks a planned session as `DONE` and records an actual duration
- **THEN** the session stores status `DONE` and that actual duration

#### Scenario: Deleting a session
- **WHEN** the owner deletes a session
- **THEN** the session is removed and its task is unchanged
