import Link from "next/link";
import { ageLabel, weightLabel } from "@/lib/age";
import { pageLocale } from "@/lib/locale";
import { fetchBackend } from "@/lib/server";
import type { Pet } from "@/lib/types";

export default async function Pets({ params }: { params: Promise<{ locale: string }> }) {
  const { locale, t } = await pageLocale(params);
  const pets = await fetchBackend<Pet[]>("/pets");
  return (
    <>
      <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl">{t.pets.title}</h1>
        <Link href={`/${locale}/pets/new`} className="btn-primary">{t.pets.add}</Link>
      </div>
      {pets.length === 0 && <p>{t.pets.empty}</p>}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {pets.map((pet) => (
          <li key={pet.id} className="card">
            <h2 className="break-words text-xl"><bdi>{pet.name}</bdi></h2>
            <p className="mt-1 text-sm">
              {[pet.breed, ageLabel(pet.birth_date, locale), weightLabel(pet.weight_kg, locale)].filter(Boolean).map((item, i) => (
                <span key={i} className="me-3 inline-block"><bdi>{item}</bdi></span>
              ))}
            </p>
            <Link href={`/${locale}/pets/${pet.id}`} className="btn-outline mt-5">{t.pets.view}</Link>
          </li>
        ))}
      </ul>
    </>
  );
}
