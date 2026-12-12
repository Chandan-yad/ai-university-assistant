"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ApiError, type AttemptResult, type Practice, type Question } from "../../lib/api";
import { Icon, Ring, Skeleton } from "../../ui";

function QuestionCard({ q, n }: { q: Question; n: number }) {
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

  const percent = result && result.max_score ? (result.score / result.max_score) * 100 : 0;

  return (
    <li className="card flex flex-col gap-4">
      <div className="flex items-start gap-3">
        <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-brand-soft text-sm font-bold text-brand">{n}</span>
        <div className="flex-1">
          <div className="mb-1.5 flex flex-wrap items-center gap-1.5 text-xs">
            <span className="chip">
              {q.source === "pyq" ? `Past paper${q.exam ? `: ${q.exam}` : ""}${q.number ? ` Q${q.number}` : ""}` : "AI-generated"}
            </span>
            {q.marks ? <span className="rounded-full border px-2 py-0.5 font-semibold text-muted">{q.marks} marks</span> : null}
            {q.status === "pending" && <span className="rounded-full bg-warn/15 px-2 py-0.5 font-semibold text-warn">Not reviewed by a teacher yet</span>}
          </div>
          <p className="font-medium leading-relaxed">{q.text}</p>
        </div>
      </div>
      <form onSubmit={submit} className="flex flex-col gap-3">
        <textarea name="answer" required maxLength={5000} rows={4} aria-label={`Your answer to question ${n}`} placeholder="Write your answer…" className="input" />
        <button disabled={busy} className="btn self-start">
          {busy ? "Grading…" : result ? "Try again" : "Submit for grading"}
        </button>
      </form>
      {error && <p role="alert" className="error">{error}</p>}
      {result && (
        <div className="flex flex-col gap-3 rounded-xl border bg-brand-soft/40 p-4 text-sm">
          <div className="flex items-center gap-4">
            <Ring percent={percent} label={`${result.score}/${result.max_score}`} />
            <div>
              <div className="text-base font-bold">Score: {result.score} / {result.max_score}</div>
              <p className="mt-0.5 text-muted">{result.feedback}</p>
            </div>
          </div>
          {result.model_answer && (
            <details className="group">
              <summary className="link flex cursor-pointer list-none items-center gap-1 font-semibold [&::-webkit-details-marker]:hidden">
                <Icon name="right" size={16} className="transition group-open:rotate-90" />
                Model answer (AI-written, not reviewed)
              </summary>
              <p className="mt-2 whitespace-pre-wrap leading-relaxed text-muted">{result.model_answer}</p>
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
    <main className="page page-narrow">
      <Link href={practice ? `/subjects/${practice.subject_id}` : "/subjects"} className="back">
        <Icon name="left" size={16} /> Back to subject
      </Link>
      {error && <p role="alert" className="error">{error}</p>}
      {!practice && !error && (
        <div className="flex flex-col gap-3">
          <p className="text-sm text-muted">Preparing questions… the first time can take a few seconds.</p>
          <Skeleton className="h-40" />
          <Skeleton className="h-40" />
        </div>
      )}
      {practice && (
        <>
          <div>
            <span className="chip">{practice.unit}</span>
            <h1 className="h1 mt-2">{practice.topic}</h1>
          </div>
          {practice.questions.length === 0 && (
            <p className="card text-sm text-muted">No questions yet: there are no official notes for this subject to write them from.</p>
          )}
          <ul className="flex flex-col gap-4">
            {practice.questions.map((q, i) => (
              <QuestionCard key={q.id} q={q} n={i + 1} />
            ))}
          </ul>
        </>
      )}
    </main>
  );
}
