export type Locale = "ar" | "en";
export type Localized = Record<Locale, string>;
export type DataStatus = "official" | "unconfirmed" | "demo" | "unavailable";

export interface SourcedValue {
  value: number;
  unit: string;
  status: DataStatus;
  source_url: string;
  note: Localized | null;
}

export interface Product {
  id: string;
  line: "main" | "care";
  name: Localized;
  flavor: Localized | null;
  tagline: Localized;
  description: Localized;
  benefits: Record<Locale, string[]>;
  key_ingredients: Localized[];
  ingredients: { text: Localized | null; status: DataStatus; source_url: string | null; note: Localized };
  sizes: string[];
  analysis: Record<"protein" | "fat" | "fiber" | "ash", SourcedValue>;
  energy: SourcedValue;
  color: string;
  image: string;
  source_url: Localized;
  data_notes: Localized[];
}

export interface PetInput {
  name: string;
  sex: "male" | "female";
  birth_date: string;
  weight_kg: number;
  activity: "low" | "medium" | "high";
  breed: string | null;
  neutered: boolean;
  nursing: boolean;
  owner_email: string | null;
}

export interface Pet extends PetInput {
  id: number;
}

export interface Constant {
  key: string;
  value: number;
  source_title: string;
  source_url: string | null;
  is_assumption: boolean;
}

export interface Plan {
  id: number;
  product_id: string;
  created_at: string;
  result: {
    pet: { name: string };
    product: { id: string; name: Localized; image: string; energy: SourcedValue };
    calculation: {
      life_stage: "kitten" | "adult";
      weight_kg: number;
      rer_kcal: number;
      factor: number;
      activity_factor: number;
      daily_kcal: number;
      daily_grams: number;
      daily_grams_min: number;
      daily_grams_max: number;
      grams_per_meal: number[];
      constants_used: Constant[];
    };
    transition: { source_url: string; steps: { days: string; new_percent: number }[] };
  };
}

export interface Source {
  number: number;
  title: string;
  url: string;
  kind: string;
  excerpt: string;
}

export interface Health {
  ai_ready: boolean;
  email_mode: "outbox" | "smtp";
}
