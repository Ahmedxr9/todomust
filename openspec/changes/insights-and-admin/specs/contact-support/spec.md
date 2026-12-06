# Spec Delta

## Purpose

Gives users a way to reach the team without leaving the product, and gives administrators a single place to answer.

## ADDED Requirements

### Requirement: Public contact form submission
The system SHALL accept a contact message from any visitor containing a name, a valid email address, a subject, and a message body of at least 10 characters, and SHALL store it with status `NEW`.

#### Scenario: Valid submission
- **WHEN** a visitor submits a contact form with a valid email, a subject, and a message of at least 10 characters
- **THEN** the message is stored with status `NEW` and the visitor receives a confirmation

#### Scenario: Invalid submission
- **WHEN** a visitor submits an invalid email or a message shorter than 10 characters
- **THEN** the system rejects the request with a validation error and stores nothing

### Requirement: Contact form abuse limits
The system SHALL limit repeated submissions from the same source so that a single client cannot flood the inbox.

#### Scenario: Repeated submissions
- **WHEN** one client submits more than the allowed number of messages within the rate window
- **THEN** the system rejects further submissions with a too-many-requests error

### Requirement: Administrator inbox
The system SHALL let an administrator list contact messages, filter by status, read a message, and change its status between `NEW`, `READ`, and `REPLIED`.

#### Scenario: Reading a new message
- **WHEN** an administrator opens a `NEW` message
- **THEN** the full message is returned and its status becomes `READ`

#### Scenario: Marking a message replied
- **WHEN** an administrator marks a message as `REPLIED`
- **THEN** the message keeps its content and its status becomes `REPLIED`

### Requirement: Message privacy
The system SHALL allow only administrators to read submitted contact messages, and SHALL prevent a visitor from listing messages through any public operation.

#### Scenario: Non-admin reads the inbox
- **WHEN** an authenticated `USER` requests the contact inbox
- **THEN** the system returns a forbidden error and no messages
