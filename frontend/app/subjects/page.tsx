"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Grid, Stat, SubjectCard } from "../dashboard-parts";
import { api, ApiError, homeFor, type Progress, type Subject, type User } from "../lib/api";
import { Ring, Skeleton } from "../ui";

export default function Subjects() {
  const router = useRouter();
  const [me, setMe] = useState<User | null>(null);
  const [subjects, setSubjects] = useState<Subject[] | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<User>("/auth/me")
      .then(async (user) => {
        if (user.role !== "student") return router.replace(homeFor(user.role)); // faculty and admin have their own home
        setMe(user);
        api<Progress>("/progress").then(setProgress, () => {});
        setSubjects(await api<Subject[]>("/subjects"));
      })
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) router.replace("/login");
        else setError("Could not load subjects");
      });
  }, [router]);

  const name = me ? me.email.split("@")[0].replace(/[._-]+/g, " ") : "";
  const labs = subjects?.filter((s) => /lab/i.test(s.name)) ?? [];
  const theory = subjects?.filter((s) => !/lab/i.test(s.name)) ?? [];
  const avg = progress && progress.topics.length
    ? Math.round(progress.topics.reduce((a, t) => a + t.average_percent, 0) / progress.topics.length)
    : null;

  return (
    <main className="page">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="eyebrow">{me?.semester ? `Semester ${me.semester}` : "Student dashboard"}</p>
          <h1 className="h1 capitalize">{me ? `Hi, ${name}` : "Your subjects"}</h1>
          <p className="mt-1 text-sm text-muted">Pick a subject to read notes, ask questions and practise.</p>
        </div>
      </div>

      {error && <p role="alert" className="error">{error}</p>}

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Questions asked" value={progress ? progress.asked : "…"} icon="sparkles" />
        <Stat label="Practice answers" value={progress ? progress.attempts : "…"} icon="pen" />
        <div className="card flex items-center gap-4 p-4 sm:p-5">
          <Ring percent={avg ?? 0} label={avg === null ? "–" : `${avg}%`} size={56} />
          <div>
            <div className="font-semibold">Average score</div>
            <div className="text-sm text-muted">{avg === null ? "Practise to see it" : "across practised topics"}</div>
          </div>
        </div>
      </div>

      {progress && progress.asked === 0 && progress.attempts === 0 && (
        <section className="card hero-gradient flex flex-col gap-3">
          <h2 className="h2">Get started in three steps</h2>
          <ol className="grid gap-3 text-sm sm:grid-cols-3">
            {["Open a subject. Topics asked in past papers are marked.", "Ask the assistant a question. Every answer shows its source page.", "Press Practise on a topic and get your answer graded."].map((t, i) => (
              <li key={t} className="flex items-start gap-3">
                <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-gradient-to-br from-brand to-brand-2 text-xs font-bold text-brand-fg">{i + 1}</span>
                <span className="text-muted">{t}</span>
              </li>
            ))}
          </ol>
        </section>
      )}

      {progress && progress.topics.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className="h2">Revise next</h2>
          <div className="grid gap-3 sm:grid-cols-3">
            {progress.topics.slice(0, 3).map((t) => (
              <Link key={t.topic_id} href={`/practice/${t.topic_id}`} className="card card-hover flex items-center gap-3 p-4">
                <Ring percent={t.average_percent} size={48} />
                <span className="min-w-0">
                  <span className="block truncate text-sm font-semibold">{t.topic}</span>
                  <span className="text-xs text-muted">{t.subject_code} · practise now</span>
                </span>
              </Link>
            ))}
          </div>
        </section>
      )}

      {!subjects && !error && (
        <Grid>{[0, 1, 2, 3, 4, 5].map((i) => <Skeleton key={i} className="h-32" />)}</Grid>
      )}
      {subjects?.length === 0 && <p className="text-muted">No subjects for your account yet.</p>}

      {theory.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className="h2">Subjects</h2>
          <Grid>{theory.map((s) => <SubjectCard key={s.id} s={s} />)}</Grid>
        </section>
      )}
      {labs.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className="h2">Labs</h2>
          <Grid>{labs.map((s) => <SubjectCard key={s.id} s={s} />)}</Grid>
        </section>
      )}
    </main>
  );
}
