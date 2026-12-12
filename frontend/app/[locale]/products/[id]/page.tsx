import Image from "next/image";
import { notFound } from "next/navigation";
import { StatusBadge } from "@/components/ui";
import { pageLocale } from "@/lib/locale";
import { fetchBackend } from "@/lib/server";
import type { Product } from "@/lib/types";

export default async function ProductPage({ params }: { params: Promise<{ locale: string; id: string }> }) {
  const { locale, t } = await pageLocale(params);
  const { id } = await params;
  const product = (await fetchBackend<Product[]>("/products")).find((p) => p.id === id);
  if (!product) notFound();
  const labels = t.products;
  const values = [
    ...(["protein", "fat", "fiber", "ash"] as const).map((key) => [key, product.analysis[key]] as const),
    ["energy", product.energy] as const,
  ];
  return (
    <article className="grid items-start gap-10 lg:grid-cols-2">
      <div className="rounded-[18px] border border-line p-6 lg:sticky lg:top-28 lg:order-last">
        <Image src={product.image} alt={product.name[locale]} width={600} height={600} priority className="mx-auto w-full max-w-md object-contain" />
      </div>
      <div className="min-w-0">
        <h1 className="text-4xl">{product.name[locale]}</h1>
        {product.flavor && <p className="mt-3 inline-block rounded-lg bg-plum px-3 py-1 text-sm font-medium text-white">{product.flavor[locale]}</p>}
        <p className="mt-5 text-xl font-medium text-brand">{product.tagline[locale]}</p>
        <p className="mt-2">{product.description[locale]}</p>
        {product.line === "care" && <p className="mt-4 rounded-xl bg-coral/15 px-4 py-3 text-sm text-[#943b1c]">{labels.careNote}</p>}
        <h2 className="mb-2 mt-8 text-lg">{labels.sizes}</h2>
        <ul className="flex flex-wrap gap-2">
          {product.sizes.map((size) => <li key={size} dir="ltr" className="rounded-lg border border-line-strong px-3.5 py-1 text-sm text-brand">{size}</li>)}
        </ul>
        <h2 className="mb-2 mt-8 text-lg">{labels.benefits}</h2>
        <ul className="list-disc ps-5">{product.benefits[locale].map((item) => <li key={item}>{item}</li>)}</ul>
        <h2 className="mb-2 mt-8 text-lg">{labels.key}</h2>
        <p>{product.key_ingredients.map((item) => item[locale]).join(locale === "ar" ? "، " : ", ")}</p>
        <h2 className="mb-2 mt-8 text-lg">{labels.analysis}</h2>
        <dl className="divide-y divide-line rounded-xl border border-line">
          {values.map(([key, item]) => (
            <div key={key} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3">
              <dt className="w-20">{labels[key]}</dt>
              <dd className="font-medium text-brand"><bdi dir="ltr">{item.value.toLocaleString("en")}{item.unit === "%" ? "%" : ` ${item.unit}`}</bdi></dd>
              <dd className="ms-auto flex items-center gap-3">
                <StatusBadge status={item.status} />
                <a href={item.source_url} target="_blank" rel="noreferrer" className="text-sm text-brand underline underline-offset-4">{labels.source}</a>
              </dd>
              {item.note && <dd className="w-full text-sm">{item.note[locale]}</dd>}
            </div>
          ))}
        </dl>
        <h2 className="mb-2 mt-8 flex items-center gap-3 text-lg">{labels.ingredients} <StatusBadge status={product.ingredients.status} /></h2>
        <p>{product.ingredients.text?.[locale] ?? labels.noIngredients}</p>
        {product.ingredients.text && <p className="text-sm">{product.ingredients.note[locale]}</p>}
        {product.data_notes.length > 0 && (
          <>
            <h2 className="mb-2 mt-8 text-lg">{labels.dataNotes}</h2>
            {product.data_notes.map((note) => <p key={note.en}>{note[locale]}</p>)}
          </>
        )}
        <a href={product.source_url[locale]} target="_blank" rel="noreferrer" className="btn-outline mt-8">{labels.official}</a>
      </div>
    </article>
  );
}
