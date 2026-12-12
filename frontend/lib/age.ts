import type { Locale } from "./types";

const pad = (n: number) => String(n).padStart(2, "0");

/** Turns "2 years 3 months old" into a birth date, clamped to a real day. */
export function birthDateFrom(years: number, months: number, today = new Date()): string {
  const total = today.getFullYear() * 12 + today.getMonth() - (years * 12 + months);
  const year = Math.floor(total / 12);
  const month = total % 12;
  const lastDay = new Date(year, month + 1, 0).getDate();
  return `${year}-${pad(month + 1)}-${pad(Math.min(today.getDate(), lastDay))}`;
}

export function ageOf(birthDate: string, today = new Date()) {
  const [year, month, day] = birthDate.split("-").map(Number);
  const total = (today.getFullYear() - year) * 12 + today.getMonth() + 1 - month - (today.getDate() < day ? 1 : 0);
  return { years: Math.floor(total / 12), months: total % 12 };
}

const measure = (locale: Locale, unit: "year" | "month" | "kilogram", value: number) =>
  new Intl.NumberFormat(`${locale}-u-nu-latn`, {
    style: "unit",
    unit,
    unitDisplay: unit === "kilogram" ? "short" : "long",
  }).format(value);

export const weightLabel = (kg: number, locale: Locale) => measure(locale, "kilogram", kg);

export function ageLabel(birthDate: string, locale: Locale): string {
  const { years, months } = ageOf(birthDate);
  const parts = [];
  if (years) parts.push(measure(locale, "year", years));
  if (months || !years) parts.push(measure(locale, "month", months));
  return parts.join(locale === "ar" ? " و" : ", ");
}
