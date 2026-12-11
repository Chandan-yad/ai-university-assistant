export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

// Calls the backend through the /api proxy. Pass `body` to POST (JSON, or FormData for uploads).
export async function api<T>(path: string, body?: unknown, method?: string): Promise<T> {
  const isForm = body instanceof FormData;
  const res = await fetch(`/api${path}`, {
    method: method ?? (body === undefined ? "GET" : "POST"),
    headers: body === undefined || isForm ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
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
export type Resource = {
  id: number;
  title: string;
  filename: string;
  kind: string;
  visibility: string;
  status: "pending" | "processing" | "ready" | "failed";
  error: string | null;
  mine: boolean;
};
export type Hit = { chunk_id: number; title: string; page: number | null; text: string };
export type Citation = { n: number; resource_id: number; title: string; page: number | null; text: string };
export type Answer = {
  message_id: number;
  answer: string;
  grounded: boolean;
  citations: Citation[];
  suggestions: string[];
};
