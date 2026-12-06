# Spec Delta

## Purpose

Turns stored tasks and sessions into the personal statistics that show whether plans matched reality.

## ADDED Requirements

### Requirement: Personal summary
The system SHALL return the authenticated user's summary for today and the current week, including planned sessions, completed sessions, completion rate, and the current consecutive-day streak.

#### Scenario: Summary with activity
- **WHEN** a user with completed and planned sessions requests their summary
- **THEN** the response reports today and this week totals, a completion rate between 0 and 1, and the current streak in days

#### Scenario: Summary without data
- **WHEN** a user with no tasks or sessions requests their summary
- **THEN** the response returns zeroed counters and a streak of zero instead of an error

### Requirement: Completion trend
The system SHALL return completed versus planned session counts grouped into daily buckets for a requested date range.

#### Scenario: Weekly trend
- **WHEN** a user requests the completion trend for the last seven days
- **THEN** the response contains one bucket per day in order, each with planned and completed counts

#### Scenario: Range limits
- **WHEN** a user requests a range longer than 366 days
- **THEN** the system rejects the request with a validation error

### Requirement: Category distribution
The system SHALL return completed session time grouped by task category, including zero values for categories with no sessions.

#### Scenario: Distribution across categories
- **WHEN** a user has sessions in `study` and `sport` only
- **THEN** the response includes `study` and `sport` with their actual minutes and the other categories with zero

### Requirement: Planned versus actual time
The system SHALL compare planned session duration with recorded actual duration over a requested range, in total and per category.

#### Scenario: Over-planning
- **WHEN** a user's planned duration for the range exceeds the actual duration
- **THEN** the response reports the planned total, the actual total, and a negative difference

#### Scenario: Unrecorded actual time
- **WHEN** a completed session has no recorded actual duration
- **THEN** it contributes zero to the actual total and is counted in the response's missing-duration count

### Requirement: Analytics scope
The system SHALL compute analytics only from the authenticated user's own tasks and sessions, and SHALL reject statistics requests from anonymous callers.

#### Scenario: Another user's data is excluded
- **WHEN** two users have sessions and one requests analytics
- **THEN** only that user's sessions contribute to the response

#### Scenario: Anonymous analytics request
- **WHEN** a request without valid credentials asks for statistics
- **THEN** the system returns an unauthorized error
