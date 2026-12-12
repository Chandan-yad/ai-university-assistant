"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ApiError, type Progress, type Subject, type User } from "../lib/api";

export default function Subjects() {
  const router = useRouter();
  const [subjects, setSubjects] = useState<Subject[] | null>(null);
  const [error, setError] = useState("");
  const [progress, setProgress] = useState<Progress | null>(null);

  useEffect(() => {
    api<Progress>("/progress").then(setProgress, () => {});
    api<User>("/auth/me")
      .then((me) => api<Subject[]>(me.role === "teacher" ? "/teacher/subjects" : "/subjects"))
      .then(setSubjects)
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) router.replace("/login");
        else setError("Could not load subjects");
      });
  }, [router]);

  return (
    <main className="page">
      <div>
        <h1 className="text-2xl font-bold">Your subjects</h1>
        <p className="text-sm text-muted">Pick a subject to read notes, ask questions and practise.</p>
      </div>
      {progress && progress.asked === 0 && progress.attempts === 0 && (
        <section className="card border-brand/30 bg-brand-soft text-sm">
          <div className="mb-1 font-semibold">Get started</div>
          <ol className="list-decimal space-y-0.5 pl-5 text-muted">
            <li>Open a subject. Topics asked in past papers are marked.</li>
            <li>Ask the assistant a question: every answer shows the page it came from.</li>
            <li>Press Practise on a topic and get your answer graded.</li>
          </ol>
        </section>
      )}
      {error && <p role="alert" className="error">{error}</p>}
      {!subjects && !error && <p className="text-muted">Loading subjects…</p>}
      {subjects?.length === 0 && <p className="text-muted">No subjects for your account yet.</p>}
      <ul className="grid gap-3 sm:grid-cols-2">
        {subjects?.map((s) => (
          <li key={s.id}>
            <Link href={`/subjects/${s.id}`} className="card flex h-full flex-col gap-2 transition hover:border-brand hover:shadow-md">
              <span className="chip self-start">{s.code}</span>
              <span className="font-semibold">{s.name}</span>
              <span className="mt-auto text-sm text-brand">Open →</span>
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
