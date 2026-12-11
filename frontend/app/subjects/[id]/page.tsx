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
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col gap-4 p-8">
      <Link href="/subjects" className="text-sm underline">← All subjects</Link>
      {error && <p className="text-red-600">{error}</p>}
      {subject && (
        <>
          <div>
            <span className="text-sm text-zinc-500">{subject.code}</span>
            <h1 className="text-2xl font-semibold">{subject.name}</h1>
          </div>
          {subject.units.map((u) => (
            <section key={u.id} className="rounded border p-4">
              <h2 className="font-medium">
                Unit {u.number}: {u.title}
              </h2>
              <ul className="mt-2 list-disc pl-5 text-zinc-700">
                {u.topics.map((t) => (
                  <li key={t.id}>
                    {t.title}{" "}
                    {t.badge && (
                      <span className="rounded border px-1 text-xs text-amber-600">
                        {t.badge === "frequent" ? "Frequently asked" : "Asked before"} · {t.pyq_count}
                      </span>
                    )}{" "}
                    <Link href={`/practice/${t.id}`} className="text-sm underline">
                      Practise
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          ))}
          {me?.role === "teacher" && (
            <Link href={`/review/${subject.id}`} className="underline">
              Review practice questions
            </Link>
          )}
          <AskPanel subjectId={subject.id} />
          <Resources subjectId={subject.id} />
        </>
      )}
    </main>
  );
}
