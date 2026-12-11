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
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col gap-4 p-8">
      <Link href="/subjects" className="text-sm underline">← All subjects</Link>
      <h1 className="text-2xl font-semibold">My progress</h1>
      {error && <p className="text-red-600">{error}</p>}
      {progress && (
        <>
          <div className="flex gap-6 text-sm">
            <div><div className="text-2xl font-semibold">{progress.asked}</div>questions asked</div>
            <div><div className="text-2xl font-semibold">{progress.attempts}</div>practice answers</div>
          </div>

          <section className="rounded border p-3 text-sm">
            <div className="mb-1">AI use today: {used}% of your daily limit</div>
            <div className="h-2 rounded bg-zinc-500/30">
              <div className="h-2 rounded bg-green-600" style={{ width: `${used}%` }} />
            </div>
            <p className="mt-1 text-zinc-500">The limit resets at midnight UTC.</p>
          </section>

          <section className="flex flex-col gap-2">
            <h2 className="text-lg font-semibold">Topics, weakest first</h2>
            {progress.topics.length === 0 && (
              <p className="text-zinc-600">Nothing yet. Open a subject and press Practise on a topic.</p>
            )}
            <ul className="flex flex-col gap-2">
              {progress.topics.map((t) => (
                <li key={t.topic_id} className="flex items-center justify-between gap-2 rounded border p-3">
                  <div>
                    <div className="font-medium">{t.topic}</div>
                    <div className="text-sm text-zinc-500">
                      {t.subject_code} · {t.attempts} {t.attempts === 1 ? "answer" : "answers"} · average {t.average_percent}% · best {t.best_percent}%
                    </div>
                  </div>
                  <Link href={`/practice/${t.topic_id}`} className="text-sm underline">Practise</Link>
                </li>
              ))}
            </ul>
          </section>

          {progress.recent.length > 0 && (
            <section className="flex flex-col gap-2">
              <h2 className="text-lg font-semibold">Recent answers</h2>
              <ul className="flex flex-col gap-2 text-sm">
                {progress.recent.map((r, i) => (
                  <li key={i} className="flex justify-between gap-2 rounded border p-3">
                    <span>{r.question}</span>
                    <span className="whitespace-nowrap font-medium">{r.score} / {r.max_score}</span>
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
