"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ApiError, type Progress } from "../lib/api";

export default function ProgressPage() {
  const router = useRouter();
  const [progress, setProgress] = useState<Progress | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Progress>("/progress")
      .then(setProgress)
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) router.replace("/login");
        else setError("Could not load your progress");
      });
  }, [router]);

  const used = progress ? Math.min(100, Math.round((progress.tokens_used_today / progress.daily_token_limit) * 100)) : 0;

  return (
    <main className="page">
      <Link href="/subjects" className="back">← All subjects</Link>
      <h1 className="text-2xl font-bold">My progress</h1>
      {error && <p role="alert" className="error">{error}</p>}
      {!progress && !error && <p className="text-muted">Loading…</p>}
      {progress && (
        <>
          <div className="grid grid-cols-2 gap-3">
            <div className="card"><div className="text-3xl font-bold">{progress.asked}</div><div className="text-sm text-muted">questions asked</div></div>
            <div className="card"><div className="text-3xl font-bold">{progress.attempts}</div><div className="text-sm text-muted">practice answers</div></div>
          </div>

          <section className="card text-sm">
            <div className="mb-2 font-medium">AI use today: {used}% of your daily limit</div>
            <div
              role="progressbar"
              aria-valuenow={used}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-label="Share of today's AI limit used"
              className="h-2 rounded-full bg-line"
            >
              <div className={`h-2 rounded-full ${used >= 90 ? "bg-bad" : "bg-brand"}`} style={{ width: `${used}%` }} />
            </div>
            <p className="mt-2 text-muted">The limit resets at midnight UTC.</p>
          </section>

          <section className="flex flex-col gap-2">
            <h2 className="text-lg font-semibold">Topics, weakest first</h2>
            {progress.topics.length === 0 && (
              <p className="text-muted">Nothing yet. Open a subject and press Practise on a topic.</p>
            )}
            <ul className="flex flex-col gap-2">
              {progress.topics.map((t) => (
                <li key={t.topic_id} className="card flex flex-wrap items-center justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="font-medium">{t.topic}</div>
                    <div className="text-sm text-muted">
                      {t.subject_code} · {t.attempts} {t.attempts === 1 ? "answer" : "answers"} · best {t.best_percent}%
                    </div>
                    <div className="mt-2 h-1.5 rounded-full bg-line" title={`Average ${t.average_percent}%`}>
                      <div
                        className={`h-1.5 rounded-full ${t.average_percent < 40 ? "bg-bad" : t.average_percent < 70 ? "bg-warn" : "bg-ok"}`}
                        style={{ width: `${t.average_percent}%` }}
                      />
                    </div>
                    <div className="mt-1 text-xs text-muted">average {t.average_percent}%</div>
                  </div>
                  <Link href={`/practice/${t.topic_id}`} className="btn-ghost">Practise</Link>
                </li>
              ))}
            </ul>
          </section>

          {progress.recent.length > 0 && (
            <section className="flex flex-col gap-2">
              <h2 className="text-lg font-semibold">Recent answers</h2>
              <ul className="flex flex-col gap-2 text-sm">
                {progress.recent.map((r, i) => (
                  <li key={i} className="card flex justify-between gap-3 py-3">
                    <span>{r.question}</span>
                    <span className="whitespace-nowrap font-semibold">{r.score} / {r.max_score}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </main>
  );
}
