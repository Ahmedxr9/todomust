import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import enAdmin from "../locales/en/admin.json";
import enAnalytics from "../locales/en/analytics.json";
import enAuth from "../locales/en/auth.json";
import enCommon from "../locales/en/common.json";
import enContact from "../locales/en/contact.json";
import enDashboard from "../locales/en/dashboard.json";
import enNotifications from "../locales/en/notifications.json";
import enReports from "../locales/en/reports.json";
import enSchedule from "../locales/en/schedule.json";
import enTasks from "../locales/en/tasks.json";
import ruAdmin from "../locales/ru/admin.json";
import ruAnalytics from "../locales/ru/analytics.json";
import ruAuth from "../locales/ru/auth.json";
import ruCommon from "../locales/ru/common.json";
import ruContact from "../locales/ru/contact.json";
import ruDashboard from "../locales/ru/dashboard.json";
import ruNotifications from "../locales/ru/notifications.json";
import ruReports from "../locales/ru/reports.json";
import ruSchedule from "../locales/ru/schedule.json";
import ruTasks from "../locales/ru/tasks.json";

export const SUPPORTED_LOCALES = ["en", "ru"] as const;
export type SupportedLocale = (typeof SUPPORTED_LOCALES)[number];

const STORAGE_KEY = "todomust.locale";

export const resources = {
  en: {
    common: enCommon,
    auth: enAuth,
    tasks: enTasks,
    schedule: enSchedule,
    admin: enAdmin,
    dashboard: enDashboard,
    analytics: enAnalytics,
    notifications: enNotifications,
    reports: enReports,
    contact: enContact,
  },
  ru: {
    common: ruCommon,
    auth: ruAuth,
    tasks: ruTasks,
    schedule: ruSchedule,
    admin: ruAdmin,
    dashboard: ruDashboard,
    analytics: ruAnalytics,
    notifications: ruNotifications,
    reports: ruReports,
    contact: ruContact,
  },
} as const;

export const NAMESPACES = [
  "common",
  "auth",
  "tasks",
  "schedule",
  "admin",
  "dashboard",
  "analytics",
  "notifications",
  "reports",
  "contact",
];

function initialLocale(): SupportedLocale {
  const stored = localStorage.getItem(STORAGE_KEY);
  if (stored === "en" || stored === "ru") return stored;
  return navigator.language.toLowerCase().startsWith("ru") ? "ru" : "en";
}

void i18n.use(initReactI18next).init({
  resources,
  lng: initialLocale(),
  fallbackLng: "en",
  ns: NAMESPACES,
  defaultNS: "common",
  interpolation: { escapeValue: false },
});

document.documentElement.lang = i18n.language;

export function isSupportedLocale(value: string | null | undefined): value is SupportedLocale {
  return value === "en" || value === "ru";
}

export function setLanguage(locale: SupportedLocale): void {
  void i18n.changeLanguage(locale);
  localStorage.setItem(STORAGE_KEY, locale);
  document.documentElement.lang = locale;
}

export default i18n;
