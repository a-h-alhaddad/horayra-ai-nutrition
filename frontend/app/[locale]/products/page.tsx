import { ProductBrowser } from "@/components/ProductBrowser";
import { pageLocale } from "@/lib/locale";
import { fetchBackend } from "@/lib/server";
import type { Product } from "@/lib/types";

export default async function Products({ params }: { params: Promise<{ locale: string }> }) {
  const { t } = await pageLocale(params);
  const products = await fetchBackend<Product[]>("/products");
  return (
    <>
      <p className="text-xl text-brand">{t.products.eyebrow}</p>
      <h1 className="mt-1 text-4xl">{t.products.title}</h1>
      <ProductBrowser products={products} />
    </>
  );
}
