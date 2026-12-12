"use client";

import Image from "next/image";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, errorCode } from "@/lib/api";
import { fill } from "@/lib/i18n";
import type { Pet, Plan, Product } from "@/lib/types";
import { EmailPlan } from "./EmailPlan";
import { useI18n } from "./I18nProvider";
import { Recommend } from "./Recommend";
import { ErrorNote, StatusBadge, Working } from "./ui";

interface Props {
  pet: Pet;
  products: Product[];
  savedPlan: Plan | null;
  emailMode: "outbox" | "smtp";
}

export function PlanView({ pet, products, savedPlan, emailMode }: Props) {
  const { locale, t } = useI18n();
  const [plan, setPlan] = useState(savedPlan);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const started = useRef(false);
  const unavailable = error === "nursing" || error === "too_young" ? error : null;

  const calculate = useCallback(
    async (productId?: string) => {
      setBusy(true);
      setError(null);
      try {
        setPlan(await api<Plan>("POST", `/pets/${pet.id}/plans`, { product_id: productId ?? null }));
      } catch (caught) {
        setPlan(null);
        setError(errorCode(caught));
      } finally {
        setBusy(false);
      }
    },
    [pet.id],
  );

  useEffect(() => {
    if (savedPlan || started.current) return;
    started.current = true;
    void calculate();
  }, [savedPlan, calculate]);

  return (
    <div className="grid items-start gap-6 lg:grid-cols-[1.6fr_1fr]">
      <div className="grid min-w-0 gap-6">
        {products.length > 1 && !unavailable && (
          <section aria-labelledby="food-title">
            <h2 id="food-title" className="mb-3 text-lg">{t.plan.food}</h2>
            <div className="flex flex-wrap gap-2.5">
              {products.map((product) => (
                <button
                  key={product.id}
                  type="button"
                  disabled={busy}
                  aria-pressed={plan?.product_id === product.id}
                  onClick={() => calculate(product.id)}
                  className="min-h-11 rounded-lg border border-line-strong px-5 text-sm font-medium text-brand aria-pressed:border-brand aria-pressed:bg-brand aria-pressed:text-white"
                >
                  {product.name[locale]}
                </button>
              ))}
            </div>
          </section>
        )}
        {unavailable ? (
          <section className="card bg-lilac">
            <p>{t.plan.unavailable[unavailable]}</p>
          </section>
        ) : (
          <ErrorNote code={error} />
        )}
        {plan && <PlanDetails key={plan.id} plan={plan} />}
      </div>
      <div className="grid min-w-0 gap-6">
        {products.length > 0 && <Recommend petId={pet.id} onUse={unavailable ? undefined : calculate} />}
        {plan && <EmailPlan planId={plan.id} defaultTo={pet.owner_email ?? ""} mode={emailMode} />}
      </div>
    </div>
  );
}

function PlanDetails({ plan }: { plan: Plan }) {
  const { locale, t } = useI18n();
  const { calculation: c, product, transition } = plan.result;
  const [explanation, setExplanation] = useState<{ text: string; ai_text: string | null } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function explain() {
    setBusy(true);
    setError(null);
    try {
      setExplanation(await api("POST", `/plans/${plan.id}/explanation`, { locale }));
    } catch (caught) {
      setError(errorCode(caught));
    } finally {
      setBusy(false);
    }
  }

  const energy = product.energy.value.toLocaleString("en");
  const sources = [...new Map(c.constants_used.map((item) => [item.source_title, item])).values()];
  const assumptions = c.constants_used.filter((k) => k.is_assumption).map((k) => `${k.key} = ${k.value}`).join(", ");
  return (
    <>
      <section className="card">
        <div className="flex items-center gap-5">
          <div className="min-w-0 flex-1">
            <p className="font-medium text-plum">{product.name[locale]}</p>
            <p className="text-brand">
              <span className="text-6xl font-semibold tabular-nums">{c.daily_grams}</span>{" "}
              <span className="text-lg">{t.plan.perDay}</span>
            </p>
            <p className="mt-2">{fill(t.plan.kcal, { kcal: c.daily_kcal })}</p>
            <p className="text-sm">{fill(t.plan.range, { min: c.daily_grams_min, max: c.daily_grams_max })}</p>
            <p className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
              {t.plan.energyNote}: <bdi dir="ltr">{energy} kcal/kg</bdi> <StatusBadge status={product.energy.status} />
            </p>
          </div>
          <Image src={product.image} alt="" width={150} height={150} className="size-28 object-contain sm:size-36" />
        </div>
        <h3 className="mb-3 mt-6">{t.plan.meals}</h3>
        <ol className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          {c.grams_per_meal.map((grams, i) => (
            <li key={i} className="rounded-xl bg-lilac px-4 py-3">
              <span className="block text-xs">{fill(t.plan.meal, { n: i + 1 })}</span>
              <span className="font-medium text-brand">{fill(t.plan.grams, { g: grams })}</span>
            </li>
          ))}
        </ol>
        <div className="mt-6">
          {busy ? (
            <Working>{t.plan.explaining}</Working>
          ) : explanation ? (
            <div className="rounded-xl border border-line p-4">
              <p>{explanation.text}</p>
              {explanation.ai_text && (
                <>
                  <p className="mt-3 border-t border-line pt-3">{explanation.ai_text}</p>
                  <p className="mt-1 text-xs">{t.plan.byAi}</p>
                </>
              )}
            </div>
          ) : (
            <button type="button" className="btn-outline" onClick={explain}>{t.plan.explain}</button>
          )}
          <ErrorNote code={error} />
        </div>
      </section>

      <section className="card">
        <h2 className="mb-4 text-lg">{t.plan.switch}</h2>
        <ol className="grid gap-3">
          {transition.steps.map((step) => (
            <li key={step.days} className="grid grid-cols-[5.5rem_1fr_6.5rem] items-center gap-3 text-sm">
              <span>{fill(t.plan.days, { days: `⁦${step.days}⁩` })}</span>
              <span className="h-3 overflow-hidden rounded-full bg-line" aria-hidden>
                <span className="block h-full rounded-full bg-brand" style={{ width: `${step.new_percent}%` }} />
              </span>
              <span className="text-brand">{fill(t.plan.newFood, { p: step.new_percent })}</span>
            </li>
          ))}
        </ol>
        <a href={transition.source_url} target="_blank" rel="noreferrer" className="mt-4 inline-block text-sm text-brand underline underline-offset-4">
          {t.plan.switchSource}
        </a>
      </section>

      <details className="card text-sm">
        <summary className="cursor-pointer text-lg font-medium text-brand">{t.plan.how}</summary>
        <p className="mt-4">
          {fill(t.plan.formula, { weight: c.weight_kg, rer: c.rer_kcal, factor: c.factor, activity: c.activity_factor, energy })}
        </p>
        <p className="mt-3 flex flex-wrap items-center gap-2">
          <span>{t.products.energy}: <bdi dir="ltr">{energy} kcal/kg</bdi></span>
          <StatusBadge status={product.energy.status} />
        </p>
        {product.energy.note && <p>{product.energy.note[locale]}</p>}
        <ul className="mt-3 list-disc ps-5">
          {sources.map((item) => (
            <li key={item.source_title}>
              {item.source_url ? (
                <a href={item.source_url} target="_blank" rel="noreferrer" dir="ltr" className="text-brand underline underline-offset-4">
                  {item.source_title}
                </a>
              ) : (
                <>{t.plan.assumption}: <bdi dir="ltr">{assumptions}</bdi></>
              )}
            </li>
          ))}
        </ul>
      </details>
      <p className="text-sm">{t.plan.notOfficial} {t.plan.vet}</p>
    </>
  );
}
