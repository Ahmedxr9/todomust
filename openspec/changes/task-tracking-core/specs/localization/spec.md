# Spec Delta

## Purpose

Lets every user work in English or Russian and keeps interface text and API feedback in the language they chose.

## ADDED Requirements

### Requirement: Language preference
The system SHALL store a locale of `en` or `ru` on each account, default it from the request's accepted languages on registration, and allow the user to change it.

#### Scenario: Registering from a Russian browser
- **WHEN** a visitor registers with an `Accept-Language` header preferring Russian and no explicit locale
- **THEN** the account is created with locale `ru`

#### Scenario: Changing language
- **WHEN** a user changes their locale to `en`
- **THEN** the account stores `en` and subsequent responses use English

### Requirement: Localized interface text
The system SHALL render all user-facing interface text from locale resources, with no user-visible text hard-coded in components.

#### Scenario: Switching the interface language
- **WHEN** a user switches the interface language between English and Russian
- **THEN** navigation, labels, empty states, and validation messages are shown in the selected language without a page reload losing the session

### Requirement: Localized API errors
The system SHALL return human-readable error messages in the requested locale, falling back to English when the requested locale is unsupported.

#### Scenario: Error in Russian
- **WHEN** a request with `Accept-Language: ru` fails validation
- **THEN** the returned error message is in Russian

#### Scenario: Unsupported locale
- **WHEN** a request asks for a locale the system does not support
- **THEN** the error message is returned in English

### Requirement: Locale-aware formatting
The system SHALL format dates, times, and numbers according to the active locale.

#### Scenario: Date formatting
- **WHEN** a Russian-locale user views a date in the interface
- **THEN** the date is displayed using Russian formatting conventions
