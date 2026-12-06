# Spec Delta

## Purpose

Lets a person create an account and obtain an authenticated session with the role the system grants them.

## ADDED Requirements

### Requirement: Account registration
The system SHALL allow a visitor to register with a unique email address and a password of at least 8 characters. Registration SHALL create an active account with the `USER` role and SHALL normalize the email to lowercase before storing it.

#### Scenario: Successful registration
- **WHEN** a visitor registers with a valid unused email and a password of at least 8 characters
- **THEN** an active `USER` account is created and the visitor can log in

#### Scenario: Duplicate email
- **WHEN** a visitor registers with an email that already exists, ignoring case
- **THEN** the system rejects the request with a conflict error and creates no account

#### Scenario: Weak password
- **WHEN** a visitor registers with a password shorter than 8 characters
- **THEN** the system rejects the request with a validation error and creates no account

### Requirement: Login
The system SHALL authenticate an active account by email and password. A successful login SHALL return a short-lived access token and set a refresh token in an httpOnly cookie.

#### Scenario: Valid credentials
- **WHEN** an active account logs in with the correct email and password
- **THEN** the system returns an access token and sets an httpOnly refresh cookie

#### Scenario: Invalid credentials
- **WHEN** a login uses an unknown email or an incorrect password
- **THEN** the system returns the same generic authentication error and issues no token

#### Scenario: Blocked account
- **WHEN** a blocked account attempts to log in with correct credentials
- **THEN** the system rejects the login and issues no token

### Requirement: Session refresh and logout
The system SHALL allow an authenticated user to exchange a valid refresh cookie for a new access token, and SHALL revoke the refresh token on logout.

#### Scenario: Refresh access token
- **WHEN** a user presents a valid refresh cookie
- **THEN** the system returns a new access token

#### Scenario: Logout
- **WHEN** an authenticated user logs out
- **THEN** the refresh token is revoked and cannot be used again

### Requirement: Current user profile
The system SHALL expose the authenticated user's identity, role, status, locale, and display name.

#### Scenario: Read own profile
- **WHEN** an authenticated user requests their profile
- **THEN** the system returns their id, email, display name, role, status, and locale, and never returns the password hash

### Requirement: Authorization by role
The system SHALL restrict administrator-only operations to accounts with the `ADMIN` role and SHALL reject unauthenticated requests to protected operations.

#### Scenario: Non-admin calls an admin operation
- **WHEN** an authenticated `USER` calls an administrator-only operation
- **THEN** the system returns a forbidden error and performs no change

#### Scenario: Anonymous call to a protected operation
- **WHEN** a request without valid credentials calls a protected operation
- **THEN** the system returns an unauthorized error

### Requirement: First administrator bootstrap
The system SHALL provide a seed procedure that creates the first `ADMIN` account only when no administrator exists, using credentials supplied by configuration.

#### Scenario: Seeding an empty installation
- **WHEN** the seed procedure runs against a database with no administrator
- **THEN** exactly one `ADMIN` account is created from the configured credentials

#### Scenario: Seeding a configured installation
- **WHEN** the seed procedure runs against a database that already has an administrator
- **THEN** no account is created or modified
