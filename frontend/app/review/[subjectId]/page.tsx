"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api, type TeacherQuestion } from "../../lib/api";

export default function ReviewPage() {
  const { subjectId } = useParams<{ subjectId: string }>();
  const [status, setStatus] = useState("pending");
  const [questions, setQuestions] = useState<TeacherQuestion[] | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    api<TeacherQuestion[]>(`/teacher/questions?subject_id=${subjectId}&status=${status}`)
      .then((qs) => {
        setQuestions(qs);
        setError("");
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load questions"));
  }, [subjectId, status]);

  useEffect(load, [load]);

  async function review(id: number, verdict: "approved" | "rejected") {
    try {
      await api(`/questions/${id}/review`, { status: verdict });
      setQuestions((qs) => qs?.filter((q) => q.id !== id) ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col gap-4 p-8">
      <Link href={`/subjects/${subjectId}`} className="text-sm underline">← Back to subject</Link>
      <h1 className="text-2xl font-semibold">Review practice questions</h1>
      <select value={status} onChange={(e) => setStatus(e.target.value)} className="w-40 rounded border p-2">
        <option value="pending">Pending</option>
        <option value="approved">Approved</option>
        <option value="rejected">Rejected</option>
      </select>
      {error && <p className="text-red-600">{error}</p>}
      {questions?.length === 0 && <p className="text-zinc-600">Nothing here.</p>}
      <ul className="flex flex-col gap-3">
        {questions?.map((q) => (
          <li key={q.id} className="flex flex-col gap-2 rounded border p-3">
            <div className="text-xs text-zinc-500">
              {q.source === "pyq" ? `Past paper: ${q.exam ?? ""} ${q.number ? `Q${q.number}` : ""}` : "AI-generated"}
              {q.marks ? ` · ${q.marks} marks` : ""}
            </div>
            <p>{q.text}</p>
            {q.model_answer && (
              <details>
                <summary className="cursor-pointer text-sm underline">Model answer</summary>
                <p className="mt-1 whitespace-pre-wrap text-sm text-zinc-600">{q.model_answer}</p>
              </details>
            )}
            <div className="flex gap-3 text-sm">
              {status !== "approved" && (
                <button onClick={() => review(q.id, "approved")} className="rounded border px-3 py-1">Approve</button>
              )}
              {status !== "rejected" && (
                <button onClick={() => review(q.id, "rejected")} className="rounded border px-3 py-1">Reject</button>
              )}
            </div>
          </li>
        ))}
      </ul>
    </main>
  );
}
