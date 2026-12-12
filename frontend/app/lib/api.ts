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

export type User = { id: number; email: string; role: string; semester?: number };
export const isStaff = (u: User | null) => u?.role === "teacher" || u?.role === "admin";
export type Role = "student" | "teacher" | "admin";
// Each role has its own login tab and its own home page.
export const ROLE_LABEL: Record<Role, string> = { student: "Student", teacher: "Faculty", admin: "Admin" };
export const homeFor = (role?: string) => (role === "teacher" ? "/faculty" : role === "admin" ? "/admin" : "/subjects");
export type AdminUser = { id: number; email: string; role: Role; semester: number | null; subjects: string[] };
export type Overview = {
  students: number;
  teachers: number;
  admins: number;
  subjects: number;
  files: number;
  files_failed: number;
  questions_pending: number;
};
export type Subject = { id: number; code: string; name: string; semester: number };
export type Unit = { id: number; number: number; title: string; topics: { id: number; title: string; pyq_count: number; badge: "frequent" | "asked" | null }[] };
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
export type Question = {
  id: number;
  source: "pyq" | "generated";
  exam: string | null;
  number: string | null;
  text: string;
  marks: number | null;
  status: "approved" | "pending" | "rejected";
};
export type Practice = { topic_id: number; subject_id: number; topic: string; unit: string; questions: Question[] };
export type AttemptResult = { score: number; max_score: number; feedback: string; model_answer: string | null };
export type TeacherQuestion = Question & { model_answer: string | null };
export type Progress = {
  asked: number;
  attempts: number;
  tokens_used_today: number;
  daily_token_limit: number;
  topics: {
    topic_id: number;
    topic: string;
    subject_code: string;
    attempts: number;
    average_percent: number;
    best_percent: number;
    last_attempt: string;
  }[];
  recent: { question: string; score: number; max_score: number; created_at: string }[];
};
