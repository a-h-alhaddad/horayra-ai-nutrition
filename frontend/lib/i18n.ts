import ar from "@/messages/ar.json";
import en from "@/messages/en.json";
import type { Locale } from "./types";

export type Messages = typeof en;
export const LOCALES: Locale[] = ["ar", "en"];

// Typing both files as Messages makes a missing translation a build error.
const messages: Record<Locale, Messages> = { ar, en };

export const isLocale = (value: string): value is Locale => LOCALES.includes(value as Locale);
export const getMessages = (locale: Locale): Messages => messages[locale];
export const direction = (locale: Locale) => (locale === "ar" ? "rtl" : "ltr");

/** fill("Hi {name}", { name: "Lulu" }) */
export const fill = (text: string, values: Record<string, string | number>) =>
  text.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key] ?? ""));
