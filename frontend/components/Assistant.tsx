"use client";

import { useState } from "react";
import { errorCode, stream } from "@/lib/api";
import type { Source } from "@/lib/types";
import { useI18n } from "./I18nProvider";
import { ErrorNote, Working } from "./ui";

type ReplyEvent =
  | { type: "sources"; sources: Source[] }
  | { type: "text"; text: string }
  | { type: "done"; kind: string; cited: number[]; caveats?: string[]; saved?: boolean }
  | { type: "error"; code: string };

interface Turn {
  question: string;
  text: string;
  sources: Source[];
  cited: number[];
  caveats: string[];
  saved: boolean;
  error: string | null;
  done: boolean;
}

const NEW_TURN = { text: "", sources: [], cited: [], caveats: [], saved: false, error: null, done: false };

export function Assistant({ ready }: { ready: boolean }) {
  const { t } = useI18n();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [question, setQuestion] = useState("");
  const busy = turns.some((turn) => !turn.done);

  async function ask(text: string) {
    const value = text.trim();
    if (value.length < 2 || busy) return;
    setQuestion("");
    setTurns((all) => [...all, { ...NEW_TURN, question: value }]);
    const update = (change: (turn: Turn) => Partial<Turn>) =>
      setTurns((all) => all.map((turn, i) => (i === all.length - 1 ? { ...turn, ...change(turn) } : turn)));
    try {
      for await (const event of stream<ReplyEvent>("/assistant", { question: value })) {
        if (event.type === "sources") update(() => ({ sources: event.sources }));
        if (event.type === "text") update((turn) => ({ text: turn.text + event.text }));
        if (event.type === "done") update(() => ({ cited: event.cited, caveats: event.caveats ?? [], saved: event.saved ?? false }));
        if (event.type === "error") update(() => ({ error: event.code }));
      }
    } catch (caught) {
      update(() => ({ error: errorCode(caught) }));
    }
    update(() => ({ done: true }));
  }

  return (
    <div className="mx-auto max-w-3xl">
      {!ready && <p className="mb-6 rounded-xl bg-sand/25 px-4 py-3 text-sm text-[#7a5312]">{t.assistant.offline}</p>}
      {turns.length === 0 && (
        <div className="mb-6">
          <p className="mb-3 text-sm">{t.assistant.try}</p>
          <div className="flex flex-wrap gap-2.5">
            {t.assistant.examples.map((example) => (
              <button key={example} type="button" onClick={() => ask(example)} className="min-h-11 rounded-xl border border-line-strong px-4 py-2 text-start text-sm text-brand hover:bg-lilac">
                {example}
              </button>
            ))}
          </div>
        </div>
      )}
      <div className="grid gap-6" aria-live="polite" aria-busy={busy}>
        {turns.map((turn, i) => <TurnView key={i} turn={turn} index={i} />)}
      </div>
      <form
        onSubmit={(event) => { event.preventDefault(); void ask(question); }}
        className="sticky bottom-0 mt-6 flex gap-3 bg-white py-4"
      >
        <input value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={500} aria-label={t.assistant.placeholder} placeholder={t.assistant.placeholder} className="field min-w-0 flex-1" />
        <button className="btn-primary" disabled={busy}>{t.assistant.send}</button>
      </form>
      <p className="text-xs">{t.assistant.disclaimer}</p>
    </div>
  );
}

function TurnView({ turn, index }: { turn: Turn; index: number }) {
  const { t } = useI18n();
  // Show what the answer cites; if it cites nothing, show everything consulted.
  const shown = turn.cited.length ? turn.sources.filter((s) => turn.cited.includes(s.number)) : turn.sources;
  const parts = turn.text.replaceAll("**", "").split(/(\[\d+\])/);
  return (
    <article className="card">
      <p className="text-xs">{t.assistant.you}</p>
      <h2 className="text-base" dir="auto">{turn.question}</h2>
      <div className="mt-4 border-t border-line pt-4">
        {turn.text && (
          <p className="whitespace-pre-line" dir="auto">
            {parts.map((part, i) => {
              const number = part.match(/^\[(\d+)\]$/)?.[1];
              return number ? (
                <a key={i} href={`#source-${index}-${number}`} className="mx-0.5 inline-block rounded-md bg-lilac px-1.5 text-xs font-medium text-brand">{number}</a>
              ) : (
                part
              );
            })}
          </p>
        )}
        {!turn.done && <div className={turn.text ? "mt-3" : ""}><Working>{t.assistant.thinking}</Working></div>}
        {turn.caveats.map((note) => (
          <p key={note} dir="auto" className="mt-3 rounded-xl bg-sand/25 px-4 py-2 text-sm text-[#7a5312]">{note}</p>
        ))}
        <ErrorNote code={turn.error} />
        {turn.saved && <p className="mt-3 text-xs">{t.assistant.saved}</p>}
        {turn.done && shown.length > 0 && turn.text && (
          <div className="mt-4">
            <h3 className="text-sm">{t.assistant.sources}</h3>
            <ol className="mt-1 grid gap-1 text-sm">
              {shown.map((source) => (
                <li key={source.number} id={`source-${index}-${source.number}`} className="scroll-mt-24">
                  <span className="me-2 rounded-md bg-lilac px-1.5 text-xs font-medium text-brand">{source.number}</span>
                  <a href={source.url} target="_blank" rel="noreferrer" title={source.excerpt} dir="auto" className="text-brand underline underline-offset-4">{source.title}</a>
                </li>
              ))}
            </ol>
          </div>
        )}
      </div>
    </article>
  );
}
