"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ApiError, type SubjectDetail, type User } from "../../lib/api";
import AskPanel from "../../ask-panel";
import Resources from "./resources";

export default function SubjectPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [subject, setSubject] = useState<SubjectDetail | null>(null);
  const [error, setError] = useState("");
  const [me, setMe] = useState<User | null>(null);

  useEffect(() => {
    api<User>("/auth/me").then(setMe, () => {});
    api<SubjectDetail>(`/subjects/${id}`)
      .then(setSubject)
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) router.replace("/login");
        else if (err instanceof ApiError && err.status === 404) setError("Subject not found");
        else setError("Could not load this subject");
      });
  }, [id, router]);

  return (
    <main className="page">
      <Link href="/subjects" className="back">← All subjects</Link>
      {error && <p role="alert" className="error">{error}</p>}
      {!subject && !error && <p className="text-muted">Loading…</p>}
      {subject && (
        <>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <span className="chip">{subject.code}</span>
              <h1 className="mt-1 text-2xl font-bold">{subject.name}</h1>
            </div>
            {me?.role === "teacher" && (
              <Link href={`/review/${subject.id}`} className="btn-ghost">
                Review practice questions
              </Link>
            )}
          </div>
          <AskPanel subjectId={subject.id} />
          <h2 className="text-lg font-semibold">Syllabus</h2>
          {subject.units.map((u) => (
            <section key={u.id} className="card flex flex-col gap-1">
              <h3 className="font-semibold">
                <span className="text-muted">Unit {u.number}</span> · {u.title}
              </h3>
              <ul className="divide-y">
                {u.topics.map((t) => (
                  <li key={t.id} className="flex items-center justify-between gap-3 py-2">
                    <span className="min-w-0 flex-1 text-sm">
                      {t.title}{" "}
                      {t.badge && (
                        <span className="ml-1 rounded-full bg-warn/15 px-2 py-0.5 text-xs font-medium text-warn">
                          {t.badge === "frequent" ? "Frequently asked" : "Asked before"} · {t.pyq_count}
                        </span>
                      )}
                    </span>
                    <Link href={`/practice/${t.id}`} className="btn-ghost py-1">
                      Practise
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          ))}
          <Resources subjectId={subject.id} />
        </>
      )}
    </main>
  );
}
