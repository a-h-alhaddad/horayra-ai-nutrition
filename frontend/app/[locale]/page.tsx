import Image from "next/image";
import Link from "next/link";
import { ProductCard } from "@/components/ProductCard";
import { pageLocale } from "@/lib/locale";
import { fetchBackend } from "@/lib/server";
import type { Product } from "@/lib/types";

export default async function Home({ params }: { params: Promise<{ locale: string }> }) {
  const { locale, t } = await pageLocale(params);
  const products = await fetchBackend<Product[]>("/products");
  return (
    <>
      <Image src="/brand/banner-desktop.webp" alt={t.home.banner} width={2000} height={567} priority className="hidden w-full rounded-[40px] sm:block" />
      <Image src="/brand/banner-mobile.webp" alt={t.home.banner} width={1080} height={375} priority className="w-full rounded-[22px] sm:hidden" />
      <section className="mt-14 max-w-3xl">
        <p className="text-xl text-brand">{t.home.eyebrow}</p>
        <h1 className="mt-1 text-4xl sm:text-5xl">{t.home.title}</h1>
        <p className="mt-2 text-2xl font-medium text-[#c4583a]">{t.home.subtitle}</p>
        <p className="mt-5 text-lg">{t.home.body}</p>
        <div className="mt-7 flex flex-wrap gap-3">
          <Link href={`/${locale}/pets/new`} className="btn-coral">{t.nav.cta}</Link>
          <Link href={`/${locale}/assistant`} className="btn-outline">{t.home.ask}</Link>
        </div>
      </section>
      <section className="mt-16">
        <div className="mb-6 flex flex-wrap items-baseline justify-between gap-3">
          <h2 className="text-3xl">{t.home.ranges}</h2>
          <Link href={`/${locale}/products`} className="text-sm text-brand underline underline-offset-4">{t.home.all}</Link>
        </div>
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
          {products.filter((p) => p.line === "main").map((p) => <ProductCard key={p.id} product={p} />)}
        </div>
      </section>
    </>
  );
}
