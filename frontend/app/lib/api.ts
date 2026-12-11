export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

// Calls the backend through the /api proxy. Pass `body` to send a JSON POST.
export async function api<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    // FastAPI sends a string for our errors and a list for validation errors.
    const detail = Array.isArray(data.detail) ? data.detail[0]?.msg : data.detail;
    throw new ApiError(res.status, detail ?? "Something went wrong");
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

export type User = { id: number; email: string; role: string };
export type Subject = { id: number; code: string; name: string; semester: number };
export type Unit = { id: number; number: number; title: string; topics: { id: number; title: string }[] };
export type SubjectDetail = Subject & { units: Unit[] };
