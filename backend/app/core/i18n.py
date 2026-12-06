from __future__ import annotations

from typing import Any

MESSAGES: dict[str, dict[str, str]] = {
    "error.unauthorized": {
        "en": "Authentication required",
        "ru": "Требуется авторизация",
    },
    "error.invalid_token": {
        "en": "Invalid or expired token",
        "ru": "Недействительный или истёкший токен",
    },
    "error.forbidden": {
        "en": "You do not have permission to perform this action",
        "ru": "У вас нет прав на выполнение этого действия",
    },
    "error.not_found": {
        "en": "The requested object was not found",
        "ru": "Запрошенный объект не найден",
    },
    "error.validation": {
        "en": "The submitted data is invalid",
        "ru": "Отправленные данные некорректны",
    },
    "error.email_taken": {
        "en": "An account with this email already exists",
        "ru": "Аккаунт с таким email уже существует",
    },
    "error.invalid_credentials": {
        "en": "Invalid email or password",
        "ru": "Неверный email или пароль",
    },
    "error.account_blocked": {
        "en": "This account is blocked",
        "ru": "Этот аккаунт заблокирован",
    },
    "error.last_admin": {
        "en": "At least one active administrator must remain",
        "ru": "Должен остаться хотя бы один активный администратор",
    },
    "error.cannot_block_self": {
        "en": "You cannot block your own account",
        "ru": "Вы не можете заблокировать свой аккаунт",
    },
    "error.refresh_missing": {
        "en": "No refresh token was provided",
        "ru": "Токен обновления не передан",
    },
    "error.refresh_invalid": {
        "en": "The refresh token is invalid or expired",
        "ru": "Токен обновления недействителен или истёк",
    },
    "error.invalid_range": {
        "en": "The end time must be after the start time",
        "ru": "Время окончания должно быть позже времени начала",
    },
    "error.range_too_long": {
        "en": "The requested range is too long",
        "ru": "Запрошенный диапазон слишком длинный",
    },
    "error.too_many_requests": {
        "en": "Too many requests, please try again later",
        "ru": "Слишком много запросов, попробуйте позже",
    },
    "notification.reminder.title": {
        "en": "Reminder: {task_title}",
        "ru": "Напоминание: {task_title}",
    },
    "notification.reminder.body": {
        "en": "Your session starts at {start}.",
        "ru": "Ваша сессия начинается в {start}.",
    },
    "email.reminder.subject": {
        "en": "TodoMust reminder: {task_title}",
        "ru": "Напоминание TodoMust: {task_title}",
    },
    "contact.received": {
        "en": "Thanks, your message has been sent.",
        "ru": "Спасибо, ваше сообщение отправлено.",
    },
    "csv.tasks.title": {"en": "Title", "ru": "Название"},
    "csv.tasks.category": {"en": "Category", "ru": "Категория"},
    "csv.tasks.priority": {"en": "Priority", "ru": "Приоритет"},
    "csv.tasks.status": {"en": "Status", "ru": "Статус"},
    "csv.tasks.estimate": {"en": "Estimate (min)", "ru": "Оценка (мин)"},
    "csv.tasks.created": {"en": "Created", "ru": "Создано"},
    "csv.tasks.completed": {"en": "Completed", "ru": "Завершено"},
    "csv.sessions.task": {"en": "Task", "ru": "Задача"},
    "csv.sessions.category": {"en": "Category", "ru": "Категория"},
    "csv.sessions.start": {"en": "Start", "ru": "Начало"},
    "csv.sessions.end": {"en": "End", "ru": "Окончание"},
    "csv.sessions.status": {"en": "Status", "ru": "Статус"},
    "csv.sessions.planned": {"en": "Planned (min)", "ru": "Плановые (мин)"},
    "csv.sessions.actual": {"en": "Actual (min)", "ru": "Фактические (мин)"},
    "csv.category.study": {"en": "Study", "ru": "Учёба"},
    "csv.category.work": {"en": "Work", "ru": "Работа"},
    "csv.category.sport": {"en": "Sport", "ru": "Спорт"},
    "csv.category.personal": {"en": "Personal", "ru": "Личное"},
    "csv.priority.low": {"en": "Low", "ru": "Низкий"},
    "csv.priority.normal": {"en": "Normal", "ru": "Обычный"},
    "csv.priority.high": {"en": "High", "ru": "Высокий"},
    "csv.status.TODO": {"en": "To do", "ru": "К выполнению"},
    "csv.status.IN_PROGRESS": {"en": "In progress", "ru": "В работе"},
    "csv.status.DONE": {"en": "Done", "ru": "Готово"},
    "csv.status.CANCELLED": {"en": "Cancelled", "ru": "Отменено"},
    "csv.session_status.PLANNED": {"en": "Planned", "ru": "Запланировано"},
    "csv.session_status.DONE": {"en": "Done", "ru": "Выполнено"},
    "csv.session_status.MISSED": {"en": "Missed", "ru": "Пропущено"},
}


def normalize_locale(value: str | None) -> str | None:
    if not value:
        return None
    primary = value.split(",")[0].split(";")[0].strip().lower()
    if not primary:
        return None
    language = primary.split("-")[0]
    return language or None


def resolve_locale(
    accept_language: str | None, supported: tuple[str, ...] = ("en", "ru"), default: str = "en"
) -> str:
    requested = normalize_locale(accept_language)
    if requested and requested in supported:
        return requested
    return default if default in supported else supported[0]


def translate(key: str, locale: str, **params: Any) -> str:
    catalog = MESSAGES.get(key, {})
    template = catalog.get(locale) or catalog.get("en") or key
    if params:
        try:
            return template.format(**params)
        except (KeyError, IndexError):
            return template
    return template


class APIError(Exception):
    status_code = 400
    key = "error.validation"

    def __init__(
        self,
        status_code: int | None = None,
        key: str | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        if status_code is not None:
            self.status_code = status_code
        if key is not None:
            self.key = key
        self.params = params or {}
        self.headers = headers or {}
        super().__init__(self.key)
