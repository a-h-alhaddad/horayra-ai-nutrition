"use client";

import { createContext, useContext } from "react";
import type { Messages } from "@/lib/i18n";
import type { Locale } from "@/lib/types";

const Context = createContext<{ locale: Locale; t: Messages } | null>(null);

export function I18nProvider({ locale, t, children }: { locale: Locale; t: Messages; children: React.ReactNode }) {
  return <Context value={{ locale, t }}>{children}</Context>;
}

export function useI18n() {
  const value = useContext(Context);
  if (!value) throw new Error("useI18n needs I18nProvider");
  return value;
}
