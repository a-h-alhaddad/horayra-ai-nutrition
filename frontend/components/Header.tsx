"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { useI18n } from "./I18nProvider";

export function Header() {
  const { locale, t } = useI18n();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const other = locale === "ar" ? "en" : "ar";
  const links = [
    ["", t.nav.home],
    ["/pets", t.nav.pets],
    ["/products", t.nav.products],
    ["/assistant", t.nav.assistant],
  ].map(([path, label]) => {
    const href = `/${locale}${path}`;
    const active = path ? pathname.startsWith(href) : pathname === href;
    return { href, label, active };
  });

  return (
    <header className="sticky top-0 z-20 border-b border-line bg-white">
      <div className="mx-auto flex h-20 max-w-6xl items-center gap-3 px-4 sm:px-6">
        <Link href={`/${locale}`} className="shrink-0">
          <Image src="/brand/horayra-logo.png" alt={t.assistant.bot} width={64} height={57} priority />
        </Link>
        <nav aria-label={t.nav.menu} className="mx-6 hidden h-full gap-7 lg:flex">
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              aria-current={link.active ? "page" : undefined}
              className="flex items-center border-b-[3px] border-transparent text-sm font-medium text-brand hover:border-line-strong aria-[current]:border-coral"
            >
              {link.label}
            </Link>
          ))}
        </nav>
        <div className="ms-auto flex items-center gap-3">
          <Image src="/brand/saudi-made.svg" alt="Saudi Made" width={60} height={22} className="hidden sm:block" unoptimized />
          <Link
            href={pathname.replace(/^\/(ar|en)/, `/${other}`)}
            hrefLang={other}
            lang={other}
            className="rounded-full bg-lilac px-4 py-2 text-sm font-medium text-brand hover:bg-line"
          >
            {t.nav.switch}
          </Link>
          <Link href={`/${locale}/pets/new`} className="btn-coral max-md:hidden !rounded-full">
            {t.nav.cta}
          </Link>
          <button
            type="button"
            className="flex size-11 flex-col items-center justify-center gap-1.5 lg:hidden"
            aria-expanded={open}
            aria-controls="mobile-nav"
            aria-label={t.nav.menu}
            onClick={() => setOpen(!open)}
          >
            <span className="h-0.5 w-6 bg-brand" />
            <span className="h-0.5 w-6 bg-brand" />
            <span className="h-0.5 w-6 bg-brand" />
          </button>
        </div>
      </div>
      {open && (
        <nav id="mobile-nav" aria-label={t.nav.menu} className="border-t border-line px-4 pb-4 lg:hidden">
          {[...links, { href: `/${locale}/pets/new`, label: t.nav.cta, active: false }].map((link) => (
            <Link
              key={link.href}
              href={link.href}
              aria-current={link.active ? "page" : undefined}
              onClick={() => setOpen(false)}
              className="block border-b border-line py-3.5 font-medium text-brand aria-[current]:text-plum"
            >
              {link.label}
            </Link>
          ))}
        </nav>
      )}
    </header>
  );
}
