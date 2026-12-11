"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ApiError, type Subject, type User } from "../lib/api";

export default function Subjects() {
  const router = useRouter();
  const [subjects, setSubjects] = useState<Subject[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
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
        <button onClick={logout} className="text-sm underline">Log out</button>
      </div>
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
