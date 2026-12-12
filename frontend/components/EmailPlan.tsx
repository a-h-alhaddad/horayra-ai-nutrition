"use client";

import { useState } from "react";
import { api, errorCode } from "@/lib/api";
import { fill } from "@/lib/i18n";
import { useI18n } from "./I18nProvider";
import { ErrorNote } from "./ui";

export function EmailPlan({ planId, defaultTo, mode }: { planId: number; defaultTo: string; mode: "outbox" | "smtp" }) {
  const { locale, t } = useI18n();
  const [done, setDone] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function send(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const to = String(new FormData(event.currentTarget).get("to"));
    setBusy(true);
    setDone(null);
    setError(null);
    try {
      const reply = await api<{ mode: string; file: string | null }>("POST", `/plans/${planId}/email`, { to, locale });
      setDone(reply.mode === "outbox" ? fill(t.email.savedOutbox, { file: `\u2066${reply.file ?? ""}\u2069` }) : fill(t.email.sent, { to }));
    } catch (caught) {
      setError(errorCode(caught));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card">
      <h2 className="text-lg">{t.email.title}</h2>
      <form onSubmit={send} className="mt-4 grid gap-3">
        <input name="to" type="email" dir="ltr" required aria-label={t.email.to} defaultValue={defaultTo} placeholder="name@example.com" className="field" />
        <button className="btn-primary" disabled={busy}>{busy ? t.email.sending : t.email.send}</button>
      </form>
      {mode === "outbox" && <p className="mt-3 text-xs">{t.email.outboxHint}</p>}
      {done && <p role="status" className="mt-3 break-words rounded-xl bg-sage/15 p-3 text-sm text-[#2f6b58]">{done}</p>}
      <ErrorNote code={error} />
    </section>
  );
}
