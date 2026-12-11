"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "../lib/api";

type Program = { id: number; university: string; name: string };

export default function Register() {
  const router = useRouter();
  const [programs, setPrograms] = useState<Program[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Program[]>("/programs").then(setPrograms, () => setError("Could not load programs"));
  }, []);

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    try {
      await api("/auth/register", {
        email: f.get("email"),
        password: f.get("password"),
        program_id: Number(f.get("program")),
        semester: Number(f.get("semester")),
      });
      router.push("/subjects");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-sm flex-col justify-center gap-4 p-8">
      <h1 className="text-2xl font-semibold">Create account</h1>
      <form onSubmit={submit} className="flex flex-col gap-3">
        <input name="email" type="email" required placeholder="Email" className="rounded border p-2" />
        <input
          name="password"
          type="password"
          required
          minLength={8}
          placeholder="Password (8+ characters)"
          className="rounded border p-2"
        />
        <select name="program" required className="rounded border p-2">
          {programs.map((p) => (
            <option key={p.id} value={p.id}>
              {p.university} {p.name}
            </option>
          ))}
        </select>
        <select name="semester" required defaultValue="3" className="rounded border p-2">
          {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => (
            <option key={s} value={s}>
              Semester {s}
            </option>
          ))}
        </select>
        {error && <p className="text-sm text-red-600">{error}</p>}
        <button className="rounded bg-black p-2 text-white">Sign up</button>
      </form>
      <p className="text-sm">
        Have an account? <Link href="/login" className="underline">Log in</Link>
      </p>
    </main>
  );
}
