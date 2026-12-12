"use client";

import type { DataStatus } from "@/lib/types";
import { useI18n } from "./I18nProvider";

const STATUS_STYLE: Record<DataStatus, string> = {
  official: "bg-sage/15 text-[#2f6b58]",
  unconfirmed: "bg-sand/25 text-[#7a5312]",
  demo: "bg-coral/20 text-[#943b1c]",
  unavailable: "bg-lilac text-ink",
};

export function StatusBadge({ status }: { status: DataStatus }) {
  const { t } = useI18n();
  return (
    <span className={`inline-block whitespace-nowrap rounded-md px-2 py-0.5 text-xs font-medium ${STATUS_STYLE[status]}`}>
      {t.status[status]}
    </span>
  );
}

export function ErrorNote({ code }: { code: string | null }) {
  const { t } = useI18n();
  if (!code) return null;
  const text = (t.errors as Record<string, string>)[code] ?? t.errors.unknown;
  return (
    <p role="alert" className="mt-4 rounded-xl bg-coral/15 px-4 py-3 text-sm text-[#943b1c]">
      {text}
    </p>
  );
}

export function Working({ children }: { children: React.ReactNode }) {
  return (
    <p role="status" className="flex items-center gap-3 text-sm text-brand">
      <span className="size-2.5 shrink-0 animate-pulse rounded-full bg-coral" aria-hidden />
      {children}
    </p>
  );
}

interface ChoiceProps<T extends string> {
  legend: string;
  name: string;
  value: T;
  options: [T, string][];
  onChange: (value: T) => void;
}

/** Radio buttons styled as the pill boxes of the original Horayra form. */
export function Choice<T extends string>({ legend, name, value, options, onChange }: ChoiceProps<T>) {
  return (
    <fieldset>
      <legend className="label">{legend}</legend>
      <div className="flex flex-wrap gap-2.5">
        {options.map(([option, label]) => (
          <label
            key={option}
            className="flex min-h-12 min-w-20 flex-1 cursor-pointer items-center justify-center rounded-xl border border-line-strong px-4 text-sm font-medium text-brand has-checked:border-brand has-checked:bg-brand has-checked:text-white has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-brand"
          >
            <input
              type="radio"
              name={name}
              value={option}
              checked={value === option}
              onChange={() => onChange(option)}
              className="sr-only"
            />
            {label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
