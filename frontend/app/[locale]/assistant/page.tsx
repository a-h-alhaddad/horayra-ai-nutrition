import { Assistant } from "@/components/Assistant";
import { pageLocale } from "@/lib/locale";
import { fetchBackend } from "@/lib/server";
import type { Health } from "@/lib/types";

export default async function AssistantPage({ params }: { params: Promise<{ locale: string }> }) {
  const { t } = await pageLocale(params);
  const health = await fetchBackend<Health>("/health");
  return (
    <>
      <div className="mx-auto mb-8 max-w-3xl">
        <h1 className="text-4xl">{t.assistant.title}</h1>
        <p className="mt-2">{t.assistant.body}</p>
      </div>
      <Assistant ready={health.ai_ready} />
    </>
  );
}
