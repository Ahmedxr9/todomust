# Spec Delta

## Purpose

Tells operators whether the service is healthy and how it is being used, without exposing private user content.

## ADDED Requirements

### Requirement: Health endpoint
The system SHALL expose an unauthenticated health endpoint reporting overall status and the status of the database connection, without revealing configuration, credentials, or user data.

#### Scenario: Healthy service
- **WHEN** the API and database are reachable
- **THEN** the health endpoint returns a success status and marks the database as available

#### Scenario: Database unavailable
- **WHEN** the database cannot be reached
- **THEN** the health endpoint returns a service-unavailable status and marks the database as unavailable

### Requirement: Administrator usage metrics
The system SHALL provide administrators with aggregate metrics: total accounts, accounts by role and status, new registrations in a requested period, active users in that period, tasks created, and overall session completion rate.

#### Scenario: Reading metrics
- **WHEN** an administrator requests metrics for the last 30 days
- **THEN** the response contains the account totals, registrations in the last 30 days, active users, tasks created, and a completion rate

#### Scenario: Metrics contain no personal content
- **WHEN** an administrator reads usage metrics
- **THEN** the response contains counts and rates only, with no task titles, descriptions, or contact message bodies

### Requirement: Metrics access control
The system SHALL restrict usage metrics to administrators.

#### Scenario: Non-admin requests metrics
- **WHEN** an authenticated `USER` requests usage metrics
- **THEN** the system returns a forbidden error
