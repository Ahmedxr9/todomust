# Spec Delta

## Purpose

Reminds users before a planned session and keeps a durable in-app record of every reminder, with optional email delivery.

## ADDED Requirements

### Requirement: Reminder scheduling
The system SHALL create one in-app reminder 30 minutes before each planned session by default, and SHALL reschedule or cancel it when the session's times change or the session is deleted.

#### Scenario: Creating a session
- **WHEN** a user creates a session starting later than the reminder lead time
- **THEN** a reminder is scheduled for that session at the default lead time

#### Scenario: Moving a session
- **WHEN** a user changes a session's start time
- **THEN** the pending reminder is moved to the new lead time and is not delivered twice

#### Scenario: Deleting a session
- **WHEN** a user deletes a session with a pending reminder
- **THEN** the pending reminder is cancelled and never delivered

#### Scenario: Session in the past
- **WHEN** a session is created with a start time earlier than the reminder lead time
- **THEN** no reminder is scheduled for it

### Requirement: In-app inbox
The system SHALL provide each user with an inbox of their own notifications, newest first, with pagination and an unread count.

#### Scenario: Reading the inbox
- **WHEN** a user opens their notification inbox
- **THEN** the response contains only that user's notifications, newest first, with the unread count

#### Scenario: Marking notifications read
- **WHEN** a user marks one notification or all notifications as read
- **THEN** the unread count decreases accordingly and other users are unaffected

### Requirement: Notification preferences
The system SHALL store per-user preferences enabling or disabling in-app and email delivery independently, defaulting both to enabled for in-app and disabled for email.

#### Scenario: Disabling email
- **WHEN** a user disables email notifications
- **THEN** subsequent reminders are delivered in-app and no email is attempted

#### Scenario: In-app notifications remain available
- **WHEN** a user disables in-app notifications
- **THEN** reminders are still recorded in the inbox but marked as muted rather than shown as unread

### Requirement: Email delivery
The system SHALL deliver a reminder by email when the user enabled email, rendering the message in the user's locale. A failed email SHALL NOT remove the in-app notification.

#### Scenario: Successful email
- **WHEN** a reminder fires for a user with email enabled
- **THEN** one email is sent in the user's locale and the notification records the delivery outcome

#### Scenario: Email failure
- **WHEN** the mail server rejects the message
- **THEN** the in-app notification still exists, and the notification records the failed delivery

### Requirement: Reminder delivery time
The system SHALL deliver a reminder once, at or shortly after its scheduled time, and SHALL mark reminders for past sessions as expired instead of sending them late.

#### Scenario: Late worker run
- **WHEN** the scheduler processes a reminder whose session already started
- **THEN** the reminder is marked expired and no notification is delivered
