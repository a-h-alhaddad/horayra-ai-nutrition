"use client";

import Link from "next/link";
import { useI18n } from "@/components/I18nProvider";

export default function NotFound() {
  const { locale, t } = useI18n();
  return (
    <div className="card mx-auto max-w-xl text-center">
      <h1 className="text-xl">{t.errors.notFound}</h1>
      <Link href={`/${locale}`} className="btn-primary mt-5">{t.errors.home}</Link>
    </div>
  );
}
