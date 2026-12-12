import { PetForm } from "@/components/PetForm";
import { fill } from "@/lib/i18n";
import { pageLocale } from "@/lib/locale";
import { fetchBackend } from "@/lib/server";
import type { Pet } from "@/lib/types";

export default async function EditPet({ params }: { params: Promise<{ locale: string; id: string }> }) {
  const { t } = await pageLocale(params);
  const pet = await fetchBackend<Pet>(`/pets/${encodeURIComponent((await params).id)}`);
  return (
    <>
      <h1 className="mx-auto mb-10 max-w-3xl text-3xl">{fill(t.form.editTitle, { name: pet.name })}</h1>
      <PetForm pet={pet} />
    </>
  );
}
