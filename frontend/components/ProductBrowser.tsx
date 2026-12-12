"use client";

import { useRef, useState } from "react";
import { api, errorCode } from "@/lib/api";
import type { Product } from "@/lib/types";
import { useI18n } from "./I18nProvider";
import { ProductCard } from "./ProductCard";
import { ErrorNote, Working } from "./ui";

interface SearchReply {
  mode: "semantic" | "keyword";
  results: { product: Product; score: number }[];
}

const GRID = "grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5";

export function ProductBrowser({ products }: { products: Product[] }) {
  const { t } = useI18n();
  const form = useRef<HTMLFormElement>(null);
  const [reply, setReply] = useState<SearchReply | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function search(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const query = String(new FormData(event.currentTarget).get("q")).trim();
    setBusy(true);
    setError(null);
    try {
      setReply(await api<SearchReply>("GET", `/products/search?q=${encodeURIComponent(query)}`));
    } catch (caught) {
      setError(errorCode(caught));
    } finally {
      setBusy(false);
    }
  }

  function showAll() {
    setReply(null);
    form.current?.reset();
  }

  return (
    <>
      <form ref={form} onSubmit={search} role="search" className="mt-8 flex max-w-3xl flex-wrap gap-3">
        <input name="q" required minLength={2} maxLength={200} aria-label={t.products.search} placeholder={t.products.searchPlaceholder} className="field min-w-60 flex-1" />
        <button className="btn-coral" disabled={busy}>{t.products.searchButton}</button>
        {reply && <button type="button" className="btn-outline" onClick={showAll}>{t.products.clear}</button>}
      </form>
      {busy && <div className="mt-4"><Working>{t.products.searching}</Working></div>}
      <ErrorNote code={error} />
      {reply ? (
        <section className="mt-10" aria-live="polite">
          <h2 className="mb-5 text-2xl">{t.products.results}</h2>
          {reply.mode === "keyword" && <p className="mb-4 text-sm">{t.products.keyword}</p>}
          {reply.results.length ? (
            <div className={GRID}>{reply.results.map(({ product }) => <ProductCard key={product.id} product={product} />)}</div>
          ) : (
            <p>{t.products.noResults}</p>
          )}
        </section>
      ) : (
        (["main", "care"] as const).map((line) => (
          <section key={line} className="mt-12">
            <h2 className="mb-5 text-2xl">{t.products[line]}</h2>
            {line === "care" && <p className="-mt-3 mb-5 text-sm">{t.products.careNote}</p>}
            <div className={GRID}>
              {products.filter((p) => p.line === line).map((p) => <ProductCard key={p.id} product={p} />)}
            </div>
          </section>
        ))
      )}
    </>
  );
}
