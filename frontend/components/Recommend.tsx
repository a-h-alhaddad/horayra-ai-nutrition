"use client";

import Image from "next/image";
import { useState } from "react";
import { errorCode, stream } from "@/lib/api";
import type { Product } from "@/lib/types";
import { useI18n } from "./I18nProvider";
import { ErrorNote, Working } from "./ui";

type Result = { type: "result"; product: Product; decided_by: "agent" | "rules"; reason: string; ask_vet: boolean };
type AgentEvent = { type: "step"; tool: string } | Result | { type: "refused"; text: string } | { type: "none_suitable" };

export function Recommend({ petId, onUse }: { petId: number; onUse?: (productId: string) => void }) {
  const { locale, t } = useI18n();
  const [steps, setSteps] = useState<string[]>([]);
  const [result, setResult] = useState<Result | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function run(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const question = String(new FormData(event.currentTarget).get("question")).trim();
    setBusy(true);
    setSteps([]);
    setResult(null);
    setMessage(null);
    setError(null);
    try {
      for await (const item of stream<AgentEvent>(`/pets/${petId}/recommendation`, { question: question || null, locale })) {
        if (item.type === "step") setSteps((all) => [...all, item.tool]);
        else if (item.type === "result") setResult(item);
        else setMessage(item.type === "refused" ? item.text : t.recommend.none);
      }
    } catch (caught) {
      setError(errorCode(caught));
    } finally {
      setBusy(false);
    }
  }

  const stepNames = t.recommend.steps as Record<string, string>;
  return (
    <section className="card">
      <h2 className="text-lg">{t.recommend.title}</h2>
      <p className="mt-1 text-sm">{t.recommend.body}</p>
      <form onSubmit={run} className="mt-4 grid gap-3">
        <input name="question" maxLength={300} aria-label={t.recommend.placeholder} placeholder={t.recommend.placeholder} className="field" />
        <button className="btn-coral" disabled={busy}>{t.recommend.run}</button>
      </form>
      {(busy || steps.length > 0) && (
        <div className="mt-4">
          {busy && <Working>{t.recommend.working}</Working>}
          <ol className="mt-2 list-decimal ps-5 text-sm">
            {steps.map((step, i) => <li key={i}>{stepNames[step] ?? step}</li>)}
          </ol>
        </div>
      )}
      {message && <p role="status" className="mt-4 rounded-xl bg-lilac p-4 text-sm">{message}</p>}
      {result && (
        <div role="status" className="mt-4 rounded-xl border border-line p-4">
          <div className="flex items-center gap-3">
            <Image src={result.product.image} alt="" width={72} height={72} className="object-contain" />
            <p className="font-medium text-brand">{result.product.name[locale]}</p>
          </div>
          <p className="mt-2 text-sm">{result.reason}</p>
          {result.ask_vet && <p className="mt-2 text-sm font-medium text-[#943b1c]">{t.recommend.askVet}</p>}
          <p className="mt-2 text-xs">
            {result.decided_by === "agent" ? t.recommend.byAgent : t.recommend.byRules}.{" "}
            <a href={result.product.source_url[locale]} target="_blank" rel="noreferrer" className="text-brand underline underline-offset-4">
              {t.products.source}
            </a>
          </p>
          {onUse && (
            <button type="button" className="btn-outline mt-3 w-full" onClick={() => onUse(result.product.id)}>
              {t.recommend.use}
            </button>
          )}
        </div>
      )}
      <ErrorNote code={error} />
    </section>
  );
}
