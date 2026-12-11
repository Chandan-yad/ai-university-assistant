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

  async function logout() {
    await api("/auth/logout", {});
    router.replace("/login");
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col gap-4 p-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Your subjects</h1>
        <div className="flex gap-4 text-sm">
          <Link href="/progress" className="underline">My progress</Link>
          <button onClick={logout} className="underline">Log out</button>
        </div>
      </div>
      {progress && progress.asked === 0 && progress.attempts === 0 && (
        <section className="rounded border p-4 text-sm">
          <div className="mb-1 font-medium">Get started</div>
          <ol className="list-decimal pl-5 text-zinc-600">
            <li>Open a subject. Topics asked in past papers are marked.</li>
            <li>Ask the assistant a question: every answer shows the page it came from.</li>
            <li>Press Practise on a topic and get your answer graded.</li>
          </ol>
        </section>
      )}
      {error && <p className="text-red-600">{error}</p>}
      {subjects?.length === 0 && <p className="text-zinc-600">No subjects for your account yet.</p>}
      <ul className="flex flex-col gap-2">
        {subjects?.map((s) => (
          <li key={s.id}>
            <Link href={`/subjects/${s.id}`} className="block rounded border p-4 hover:bg-zinc-50">
              <span className="text-sm text-zinc-500">{s.code}</span>
              <div className="font-medium">{s.name}</div>
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
