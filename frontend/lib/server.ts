import { notFound } from "next/navigation";

/** Read only on the Next.js server. Never import this file from a client component. */
export const backendUrl = () => process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

export async function fetchBackend<T>(path: string): Promise<T> {
  const response = await fetch(`${backendUrl()}/api${path}`, { cache: "no-store" });
  if (response.status === 404 || response.status === 422) notFound();
  if (!response.ok) throw new Error(`Backend returned ${response.status}`);
  return response.json() as Promise<T>;
}
