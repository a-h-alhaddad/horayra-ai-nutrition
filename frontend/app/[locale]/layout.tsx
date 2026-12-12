import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Header } from "@/components/Header";
import { I18nProvider } from "@/components/I18nProvider";
import { direction, getMessages, isLocale } from "@/lib/i18n";
import "../globals.css";

type Props = { children: React.ReactNode; params: Promise<{ locale: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  if (!isLocale(locale)) return {};
  return { ...getMessages(locale).meta, icons: "/brand/favicon.png" };
}

export default async function LocaleLayout({ children, params }: Props) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  const t = getMessages(locale);
  return (
    <html data-scroll-behavior="smooth" lang={locale} dir={direction(locale)}>
      <body className="flex min-h-screen flex-col">
        <a href="#main" className="sr-only z-30 rounded-xl bg-brand px-4 py-2 text-white focus:not-sr-only focus:fixed focus:start-4 focus:top-4">
          {t.nav.skip}
        </a>
        <I18nProvider locale={locale} t={t}>
          <Header />
          <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-4 py-10 sm:px-6">{children}</main>
        </I18nProvider>
        <footer className="mt-10 bg-brand text-sm text-white">
          <div className="mx-auto flex max-w-6xl flex-wrap justify-between gap-x-8 gap-y-2 px-4 py-8 sm:px-6">
            <p>{t.footer.rights}. {t.footer.note}</p>
            <p className="flex gap-6">
              <a className="underline underline-offset-4" href="https://horayra.life/">{t.footer.site}</a>
              <a className="underline underline-offset-4" href="https://dff.sa/">{t.footer.company}</a>
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
