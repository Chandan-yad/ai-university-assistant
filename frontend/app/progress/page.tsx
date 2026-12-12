"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ApiError, type Progress } from "../lib/api";
import { Icon, Ring, Skeleton } from "../ui";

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
    <main className="page page-narrow">
      <div>
        <p className="eyebrow">Your study</p>
        <h1 className="h1">My progress</h1>
      </div>
      {error && <p role="alert" className="error">{error}</p>}
      {!progress && !error && <div className="grid gap-3"><Skeleton className="h-24" /><Skeleton className="h-40" /></div>}
      {progress && (
        <>
          <div className="grid grid-cols-2 gap-4">
            <div className="card flex items-center gap-4">
              <span className="grid h-11 w-11 place-items-center rounded-xl bg-brand-soft text-brand"><Icon name="sparkles" size={22} /></span>
              <div><div className="text-3xl font-bold leading-none">{progress.asked}</div><div className="mt-1 text-sm text-muted">questions asked</div></div>
            </div>
            <div className="card flex items-center gap-4">
              <span className="grid h-11 w-11 place-items-center rounded-xl bg-brand-soft text-brand"><Icon name="pen" size={22} /></span>
              <div><div className="text-3xl font-bold leading-none">{progress.attempts}</div><div className="mt-1 text-sm text-muted">practice answers</div></div>
            </div>
          </div>

          <section className="card flex items-center gap-5">
            <Ring percent={used} size={80} color={used >= 90 ? "var(--bad)" : "var(--brand)"} />
            <div className="text-sm">
              <div className="font-semibold">AI use today</div>
              <p className="text-muted">
                {used}% of your daily limit.
                {used >= 90 && " You are almost out; it resets at midnight UTC."}
                {used < 90 && " The limit resets at midnight UTC."}
              </p>
              <div
                role="progressbar"
                aria-valuenow={used}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label="Share of today's AI limit used"
                className="sr-only"
              />
            </div>
          </section>

          <section className="flex flex-col gap-3">
            <h2 className="h2">Topics, weakest first</h2>
            {progress.topics.length === 0 && (
              <div className="card flex flex-col items-center gap-2 py-10 text-center text-sm text-muted">
                <Icon name="target" size={28} />
                Nothing yet. Open a subject and press Practise on a topic.
              </div>
            )}
            <ul className="flex flex-col gap-3">
              {progress.topics.map((t) => (
                <li key={t.topic_id} className="card flex items-center gap-4 p-4">
                  <Ring percent={t.average_percent} size={56} />
                  <div className="min-w-0 flex-1">
                    <div className="truncate font-semibold">{t.topic}</div>
                    <div className="text-xs text-muted">
                      {t.subject_code} · {t.attempts} {t.attempts === 1 ? "answer" : "answers"} · best {t.best_percent}%
                    </div>
                  </div>
                  <Link href={`/practice/${t.topic_id}`} className="btn-ghost">Practise</Link>
                </li>
              ))}
            </ul>
          </section>

          {progress.recent.length > 0 && (
            <section className="flex flex-col gap-3">
              <h2 className="h2">Recent answers</h2>
              <ul className="card flex flex-col divide-y p-0 text-sm">
                {progress.recent.map((r, i) => (
                  <li key={i} className="flex items-center justify-between gap-3 px-5 py-3.5">
                    <span>{r.question}</span>
                    <span className="whitespace-nowrap rounded-full bg-brand-soft px-2.5 py-0.5 font-bold text-brand">{r.score} / {r.max_score}</span>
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
