"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ApiError, type AttemptResult, type Practice, type Question } from "../../lib/api";

function QuestionCard({ q }: { q: Question }) {
  const [result, setResult] = useState<AttemptResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const answer = String(new FormData(e.currentTarget).get("answer")).trim();
    if (!answer) return;
    setBusy(true);
    setError("");
    try {
      setResult(await api<AttemptResult>(`/questions/${q.id}/attempts`, { answer }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="flex flex-col gap-2 rounded border p-3">
      <div className="text-xs text-zinc-500">
        {q.source === "pyq" ? `Past paper: ${q.exam ?? ""} ${q.number ? `Q${q.number}` : ""}` : "AI-generated"}
        {q.status === "pending" && " · not yet reviewed by a teacher"}
        {q.marks ? ` · ${q.marks} marks` : ""}
      </div>
      <p>{q.text}</p>
      <form onSubmit={submit} className="flex flex-col gap-2">
        <textarea name="answer" required maxLength={5000} rows={4} placeholder="Write your answer…" className="rounded border p-2" />
        <button disabled={busy} className="rounded bg-black p-2 text-white disabled:opacity-50">
          {busy ? "Grading…" : result ? "Try again" : "Submit for grading"}
        </button>
      </form>
      {error && <p className="text-sm text-red-600">{error}</p>}
      {result && (
        <div className="flex flex-col gap-2 text-sm">
          <p className="font-semibold">
            Score: {result.score} / {result.max_score}
          </p>
          <p>{result.feedback}</p>
          {result.model_answer && (
            <details>
              <summary className="cursor-pointer underline">Model answer (AI-written, not reviewed)</summary>
              <p className="mt-1 whitespace-pre-wrap text-zinc-600">{result.model_answer}</p>
            </details>
          )}
        </div>
      )}
    </li>
  );
}

export default function PracticePage() {
  const { topicId } = useParams<{ topicId: string }>();
  const router = useRouter();
  const [practice, setPractice] = useState<Practice | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Practice>(`/topics/${topicId}/practice`, {})
      .then(setPractice)
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) router.replace("/login");
        else setError(err instanceof Error ? err.message : "Could not load questions");
      });
  }, [topicId, router]);

  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col gap-4 p-8">
      <Link href={practice ? `/subjects/${practice.subject_id}` : "/subjects"} className="text-sm underline">
        ← Back to subject
      </Link>
      {error && <p className="text-red-600">{error}</p>}
      {!practice && !error && <p className="text-zinc-500">Preparing questions…</p>}
      {practice && (
        <>
          <div>
            <span className="text-sm text-zinc-500">{practice.unit}</span>
            <h1 className="text-2xl font-semibold">{practice.topic}</h1>
          </div>
          {practice.questions.length === 0 && (
            <p className="text-zinc-600">No questions yet: there are no official notes for this subject to write them from.</p>
          )}
          <ul className="flex flex-col gap-3">
            {practice.questions.map((q) => (
              <QuestionCard key={q.id} q={q} />
            ))}
          </ul>
        </>
      )}
    </main>
  );
}
