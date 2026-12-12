import type { NextRequest } from "next/server";
import { backendUrl } from "@/lib/server";

export const dynamic = "force-dynamic";

/** Forwards /api/* to FastAPI, so the backend address stays on the server. */
async function forward(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const site = request.headers.get("sec-fetch-site");
  if (request.method !== "GET" && site && site !== "same-origin" && site !== "none") {
    return Response.json({ detail: { code: "forbidden" } }, { status: 403 });
  }
  const { path } = await params;
  const target = `${backendUrl()}/api/${path.map(encodeURIComponent).join("/")}${request.nextUrl.search}`;
  const hasBody = request.method === "POST" || request.method === "PUT";
  try {
    const response = await fetch(target, {
      method: request.method,
      headers: hasBody ? { "Content-Type": "application/json" } : undefined,
      body: hasBody ? await request.text() : undefined,
      cache: "no-store",
      signal: request.signal,
    });
    return new Response(response.body, {
      status: response.status,
      headers: {
        "Content-Type": response.headers.get("Content-Type") ?? "application/json",
        "Cache-Control": "no-store",
      },
    });
  } catch {
    return Response.json({ detail: { code: "offline" } }, { status: 503 });
  }
}

export { forward as DELETE, forward as GET, forward as POST, forward as PUT };
