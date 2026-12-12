/** Browser-side API client. It only knows this site's own /api path. */

export class ApiError extends Error {
  constructor(public code: string) {
    super(code);
  }
}

async function request(method: string, path: string, body?: unknown): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("offline");
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new ApiError(data?.detail?.code ?? (response.status === 422 ? "invalid" : "unknown"));
  }
  return response;
}

export async function api<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await request(method, path, body);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

/** POST and read the server-sent events one by one. */
export async function* stream<T>(path: string, body: unknown): AsyncGenerator<T> {
  const response = await request("POST", path, body);
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += value;
    const events = buffer.split("\n\n");
    buffer = events.pop()!;
    // Lines starting with ":" only keep the connection open.
    for (const event of events) if (event.startsWith("data: ")) yield JSON.parse(event.replace(/^data: /, "")) as T;
  }
}

export const errorCode = (error: unknown) => (error instanceof ApiError ? error.code : "unknown");
