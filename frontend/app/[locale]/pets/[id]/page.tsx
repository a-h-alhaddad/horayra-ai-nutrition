import Link from "next/link";
import { PlanView } from "@/components/PlanView";
import { ageLabel, weightLabel } from "@/lib/age";
import { fill } from "@/lib/i18n";
import { pageLocale } from "@/lib/locale";
import { fetchBackend } from "@/lib/server";
import type { Health, Pet, Plan, Product } from "@/lib/types";

interface SavedPet extends Pet {
  updated_at: string;
}

export default async function PetPlan({ params }: { params: Promise<{ locale: string; id: string }> }) {
  const { locale, t } = await pageLocale(params);
  const path = `/pets/${encodeURIComponent((await params).id)}`;
  const pet = await fetchBackend<SavedPet>(path);
  const [products, plans, health] = await Promise.all([
    fetchBackend<Product[]>(`${path}/products`),
    fetchBackend<Plan[]>(`${path}/plans`),
    fetchBackend<Health>("/health"),
  ]);
  // A plan made before the last profile edit is out of date, so a new one is calculated.
  const current = plans[0] && plans[0].created_at >= pet.updated_at ? plans[0] : null;
  const facts = [pet.breed, ageLabel(pet.birth_date, locale), weightLabel(pet.weight_kg, locale)].filter(Boolean);
  return (
    <>
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <h1 className="break-words text-3xl">{fill(t.plan.title, { name: pet.name })}</h1>
          <p className="mt-1">{facts.map((fact, i) => <span key={i} className="me-4 inline-block"><bdi>{fact}</bdi></span>)}</p>
        </div>
        <Link href={`/${locale}/pets/${pet.id}/edit`} className="btn-outline">{t.plan.edit}</Link>
      </div>
      <PlanView key={pet.updated_at} pet={pet} products={products} savedPlan={current} emailMode={health.email_mode} />
    </>
  );
}
