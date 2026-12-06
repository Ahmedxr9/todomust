# Spec Delta

## Purpose

Lets a user take their tracking data out as a spreadsheet-friendly file with headers in their language.

## ADDED Requirements

### Requirement: CSV export of tasks
The system SHALL export the authenticated user's tasks for a requested creation-date range as a UTF-8 CSV file with one row per task and the columns title, category, priority, status, estimate, created date, and completed date.

#### Scenario: Exporting a month of tasks
- **WHEN** a user exports tasks for a month that contains tasks
- **THEN** the downloaded file has a header row and one row per task created in that range

#### Scenario: Empty range
- **WHEN** a user exports a range that contains no tasks
- **THEN** the file contains only the header row and the download still succeeds

### Requirement: CSV export of sessions
The system SHALL export the authenticated user's sessions for a requested time range, one row per session, with task title, category, start, end, status, planned minutes, and actual minutes.

#### Scenario: Sessions overlapping the range
- **WHEN** a user exports sessions for a range
- **THEN** every session overlapping that range appears exactly once

### Requirement: Localized export headers
The system SHALL render CSV headers in the user's locale, falling back to English for an unsupported locale.

#### Scenario: Russian headers
- **WHEN** a user with locale `ru` exports tasks
- **THEN** the header row is in Russian

### Requirement: CSV correctness
The system SHALL quote and escape fields so that commas, quotes, and newlines inside a value do not break the row structure.

#### Scenario: Title containing a comma and quote
- **WHEN** a task title contains a comma, a double quote, and a newline
- **THEN** the exported value is quoted and escaped, and the file parses back to the original title

### Requirement: Export scope and audit
The system SHALL export only the authenticated user's data. An administrator MAY export another user's data, and that export SHALL be recorded in the audit log.

#### Scenario: User exports another user's data
- **WHEN** a user requests an export for another user's identifier
- **THEN** the system returns a not-found error and exports nothing

#### Scenario: Administrator export
- **WHEN** an administrator exports another user's data
- **THEN** the file is produced and an audit entry records the administrator and the target user

### Requirement: Export history
The system SHALL record each successful export with its requester, type, date range, locale, and creation time.

#### Scenario: Listing previous exports
- **WHEN** a user requests their export history
- **THEN** the response contains their previous exports, newest first
