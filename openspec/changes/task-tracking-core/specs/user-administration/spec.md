# Spec Delta

## Purpose

Lets an administrator find accounts, control access, assign roles, and reset credentials.

## ADDED Requirements

### Requirement: List and search users
The system SHALL let an administrator list accounts with pagination and filter by role, status, and a text query matched against email and display name.

#### Scenario: Filter by blocked status
- **WHEN** an administrator lists users filtered to blocked accounts
- **THEN** the response contains only blocked accounts and pagination metadata

#### Scenario: Search by email fragment
- **WHEN** an administrator searches for a fragment of an email address
- **THEN** the response contains accounts whose email contains that fragment, ignoring case

### Requirement: Block and unblock accounts
The system SHALL let an administrator block or unblock an account. A blocked account SHALL NOT be able to log in or use an existing refresh token.

#### Scenario: Blocking an active user
- **WHEN** an administrator blocks an active account
- **THEN** that account's refresh tokens are revoked and further logins are rejected

#### Scenario: Unblocking a user
- **WHEN** an administrator unblocks a blocked account
- **THEN** the account can log in again

#### Scenario: Blocking an administrator
- **WHEN** an administrator attempts to block themselves or the last remaining active administrator
- **THEN** the system rejects the change and keeps the account active

### Requirement: Change a user's role
The system SHALL let an administrator promote a `USER` to `ADMIN` or demote an `ADMIN` to `USER`, while guaranteeing that at least one active administrator always exists.

#### Scenario: Promoting a user
- **WHEN** an administrator changes a `USER` account to `ADMIN`
- **THEN** that account can call administrator-only operations after its next token refresh

#### Scenario: Demoting the last administrator
- **WHEN** an administrator attempts to demote the last active administrator
- **THEN** the system rejects the change and the account keeps the `ADMIN` role

### Requirement: Reset a user's password
The system SHALL let an administrator set a new password for any account. The new password SHALL NOT be stored in plaintext or written to logs, and the target user's refresh tokens SHALL be revoked.

#### Scenario: Administrator resets a password
- **WHEN** an administrator sets a new password for an account
- **THEN** the old password stops working, existing refresh tokens are revoked, and the new password is not returned by any read operation

### Requirement: Audited administrative access
The system SHALL record every administrator read or write of another user's data, including the acting administrator, the action, the target, the timestamp, and the outcome.

#### Scenario: Administrator reads another user's tasks
- **WHEN** an administrator opens another user's task list
- **THEN** an audit entry is recorded with the administrator as actor and the target user as subject

#### Scenario: Administrator changes a user account
- **WHEN** an administrator changes a role, status, or password of another account
- **THEN** an audit entry capturing the change is recorded
