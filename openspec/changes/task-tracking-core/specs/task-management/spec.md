# Spec Delta

## Purpose

Lets a user record the work they intend to do, with enough structure to measure completion later.

## ADDED Requirements

### Requirement: Create a task
The system SHALL let an authenticated user create a task with a required title, an optional description, a category from the fixed set `study`, `work`, `sport`, `personal`, a priority of `low`, `normal`, or `high`, and an optional estimate in minutes.

#### Scenario: Creating a valid task
- **WHEN** a user creates a task with a non-empty title, a valid category, and a positive estimate
- **THEN** the task is stored as owned by that user with status `TODO`

#### Scenario: Invalid category
- **WHEN** a user creates a task with a category outside the fixed set
- **THEN** the system rejects the request with a validation error and stores nothing

### Requirement: List and filter own tasks
The system SHALL let a user list only their own tasks with filters for status, category, a text query, and a creation-date range, returning pagination metadata.

#### Scenario: Filtering by category and status
- **WHEN** a user lists tasks filtered by category `study` and status `DONE`
- **THEN** the response contains only that user's completed study tasks

#### Scenario: Another user's tasks are invisible
- **WHEN** a user lists tasks
- **THEN** no task owned by another user is returned

### Requirement: Update a task
The system SHALL let the owner update a task's title, description, category, priority, estimate, and status. Moving a task to `DONE` SHALL record the completion time; moving it out of `DONE` SHALL clear the completion time.

#### Scenario: Completing a task
- **WHEN** the owner changes a task's status to `DONE`
- **THEN** the task is stored with status `DONE` and a completion timestamp

#### Scenario: Reopening a completed task
- **WHEN** the owner changes a completed task's status back to `IN_PROGRESS` or `TODO`
- **THEN** the completion timestamp is cleared

### Requirement: Delete a task
The system SHALL let the owner delete a task, and deleting a task SHALL also remove its planned sessions.

#### Scenario: Deleting a task with sessions
- **WHEN** the owner deletes a task that has planned sessions
- **THEN** the task and all of its sessions are removed

### Requirement: Ownership isolation
The system SHALL prevent a user from reading, modifying, or deleting a task owned by another user, and SHALL respond as if the task does not exist.

#### Scenario: Accessing another user's task
- **WHEN** a user requests, updates, or deletes a task owned by someone else
- **THEN** the system returns a not-found error without revealing whether the task exists

### Requirement: Administrator task override
The system SHALL let an administrator read, update, or delete any user's task, and SHALL record each override in the audit log.

#### Scenario: Administrator deletes a user's task
- **WHEN** an administrator deletes a task owned by another user
- **THEN** the task is removed and an audit entry naming the administrator and the task is recorded
