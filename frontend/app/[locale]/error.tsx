"use client";

import { useI18n } from "@/components/I18nProvider";

export default function ErrorPage() {
  const { t } = useI18n();
  return (
    <div className="card mx-auto max-w-xl text-center" role="alert">
      <p>{t.errors.offline}</p>
      <button type="button" className="btn-primary mt-5" onClick={() => window.location.reload()}>{t.errors.retry}</button>
    </div>
  );
}
