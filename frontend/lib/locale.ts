import { notFound } from "next/navigation";
import { getMessages, isLocale } from "./i18n";

/** Locale and messages for a page; unknown locales become a 404. */
export async function pageLocale(params: Promise<{ locale: string }>) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  return { locale, t: getMessages(locale) };
}
