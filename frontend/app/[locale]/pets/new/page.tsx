import { PetForm } from "@/components/PetForm";
import { pageLocale } from "@/lib/locale";

export default async function NewPet({ params }: { params: Promise<{ locale: string }> }) {
  const { t } = await pageLocale(params);
  return (
    <>
      <div className="mx-auto mb-10 max-w-3xl">
        <h1 className="text-3xl">{t.form.title}</h1>
        <p className="mt-1 text-2xl font-medium text-[#c4583a]">{t.form.subtitle}</p>
      </div>
      <PetForm />
    </>
  );
}
