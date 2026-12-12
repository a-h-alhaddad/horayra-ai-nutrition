"use client";

import Image from "next/image";
import Link from "next/link";
import type { Product } from "@/lib/types";
import { useI18n } from "./I18nProvider";

/** White tile with a coloured band, like the product tiles on horayra.life. */
export function ProductCard({ product }: { product: Product }) {
  const { locale } = useI18n();
  return (
    <Link
      href={`/${locale}/products/${product.id}`}
      className="group flex flex-col overflow-hidden rounded-[18px] border border-line-strong bg-white"
    >
      <Image
        src={product.image}
        alt=""
        width={300}
        height={300}
        className="mx-auto aspect-square w-full max-w-56 object-contain p-4 transition-transform group-hover:scale-105"
      />
      <span
        className="mt-auto flex min-h-16 items-center justify-center border-t-[6px] px-3 py-2 text-center text-sm font-medium text-brand"
        style={{ borderColor: product.color }}
      >
        {product.name[locale]}
      </span>
    </Link>
  );
}
