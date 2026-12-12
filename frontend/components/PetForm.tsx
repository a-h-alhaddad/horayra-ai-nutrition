"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { ageOf, birthDateFrom } from "@/lib/age";
import { api, errorCode } from "@/lib/api";
import { fill } from "@/lib/i18n";
import type { Pet, PetInput } from "@/lib/types";
import { useI18n } from "./I18nProvider";
import { Choice, ErrorNote } from "./ui";

export function PetForm({ pet }: { pet?: Pet }) {
  const { locale, t } = useI18n();
  const router = useRouter();
  const age = pet ? ageOf(pet.birth_date) : null;
  const [sex, setSex] = useState<PetInput["sex"]>(pet?.sex ?? "male");
  const [activity, setActivity] = useState<PetInput["activity"]>(pet?.activity ?? "medium");
  const [neutered, setNeutered] = useState(pet?.neutered ?? false);
  const [nursing, setNursing] = useState(pet?.nursing ?? false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const canNurse = sex === "female" && !neutered;
  const yesNo: ["yes" | "no", string][] = [["no", t.form.no], ["yes", t.form.yes]];

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const years = Number(data.get("years") || 0);
    const months = Number(data.get("months") || 0);
    // Keep the stored birth date when the age was not edited.
    const unchanged = pet && age && years === age.years && months === age.months;
    const body: PetInput = {
      name: String(data.get("name")),
      sex,
      birth_date: unchanged ? pet.birth_date : birthDateFrom(years, months),
      weight_kg: Number(data.get("weight")),
      activity,
      breed: String(data.get("breed")) || null,
      neutered,
      nursing: canNurse && nursing,
      owner_email: String(data.get("email")) || null,
    };
    setBusy(true);
    setError(null);
    try {
      const saved = await api<Pet>(pet ? "PUT" : "POST", pet ? `/pets/${pet.id}` : "/pets", body);
      router.push(`/${locale}/pets/${saved.id}`);
    } catch (caught) {
      setError(errorCode(caught));
      setBusy(false);
    }
  }

  async function remove() {
    if (!pet || !window.confirm(fill(t.form.deleteConfirm, { name: pet.name }))) return;
    try {
      await api("DELETE", `/pets/${pet.id}`);
      router.push(`/${locale}/pets`);
    } catch (caught) {
      setError(errorCode(caught));
    }
  }

  return (
    <form onSubmit={submit} className="mx-auto max-w-3xl">
      <div className="grid gap-x-10 gap-y-6 sm:grid-cols-2">
        <div>
          <label className="label" htmlFor="name">{t.form.name}</label>
          <input id="name" name="name" required maxLength={60} defaultValue={pet?.name} placeholder={t.form.namePlaceholder} className="field" />
        </div>
        <Choice legend={t.form.sex} name="sex" value={sex} onChange={setSex} options={[["male", t.form.male], ["female", t.form.female]]} />
        <fieldset>
          <legend className="label">{t.form.age}</legend>
          <div className="flex gap-2.5">
            {([["years", 25, age?.years ?? 1], ["months", 11, age?.months ?? 0]] as const).map(([name, max, value]) => (
              <label key={name} className="relative flex-1">
                <input name={name} type="number" inputMode="numeric" min={0} max={max} required defaultValue={value} className="field pe-16" />
                <span className="pointer-events-none absolute inset-y-0 end-4 flex items-center text-xs">{t.form[name]}</span>
              </label>
            ))}
          </div>
        </fieldset>
        <Choice legend={t.form.activity} name="activity" value={activity} onChange={setActivity} options={[["low", t.form.low], ["medium", t.form.medium], ["high", t.form.high]]} />
        <div>
          <label className="label" htmlFor="weight">{t.form.weight}</label>
          <input id="weight" name="weight" type="number" inputMode="decimal" step="0.1" min="0.3" max="15" required defaultValue={pet?.weight_kg} placeholder="4.2" className="field" aria-describedby="weight-hint" />
          <p id="weight-hint" className="mt-1 text-xs">{t.form.weightHint}</p>
        </div>
        <Choice legend={t.form.neutered} name="neutered" value={neutered ? "yes" : "no"} onChange={(v) => setNeutered(v === "yes")} options={yesNo} />
        <div>
          <label className="label" htmlFor="breed">{t.form.breed}</label>
          <input id="breed" name="breed" maxLength={80} defaultValue={pet?.breed ?? ""} placeholder={t.form.breedPlaceholder} className="field" />
        </div>
        {canNurse && (
          <Choice legend={t.form.nursing} name="nursing" value={nursing ? "yes" : "no"} onChange={(v) => setNursing(v === "yes")} options={yesNo} />
        )}
        <div>
          <label className="label" htmlFor="email">{t.form.email}</label>
          <input id="email" name="email" type="email" dir="ltr" defaultValue={pet?.owner_email ?? ""} placeholder="name@example.com" className="field" aria-describedby="email-hint" />
          <p id="email-hint" className="mt-1 text-xs">{t.form.emailHint}</p>
        </div>
      </div>
      <ErrorNote code={error} />
      <div className="mt-9 flex flex-wrap items-center justify-center gap-4">
        <button className="btn-primary min-w-56" disabled={busy}>
          {busy ? t.form.saving : pet ? t.form.save : t.form.submit}
        </button>
        {pet && (
          <button type="button" onClick={remove} className="min-h-11 px-3 text-sm text-[#943b1c] underline underline-offset-4">
            {t.form.delete}
          </button>
        )}
      </div>
    </form>
  );
}
