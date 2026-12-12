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
    <main className="page page-center max-w-sm">
      <div>
        <h1 className="text-2xl font-bold">Create your account</h1>
        <p className="text-sm text-muted">Use your college email if one is required.</p>
      </div>
      <form onSubmit={submit} className="card flex flex-col gap-4">
        <label className="label">
          Email
          <input name="email" type="email" required autoComplete="email" className="input" />
        </label>
        <label className="label">
          Password
          <input
            name="password"
            type="password"
            required
            minLength={8}
            autoComplete="new-password"
            placeholder="8+ characters"
            className="input"
          />
        </label>
        <label className="label">
          Program
          <select name="program" required className="input">
            {programs.map((p) => (
              <option key={p.id} value={p.id}>
                {p.university} {p.name}
              </option>
            ))}
          </select>
        </label>
        <label className="label">
          Semester
          <select name="semester" required defaultValue="3" className="input">
            {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => (
              <option key={s} value={s}>
                Semester {s}
              </option>
            ))}
          </select>
        </label>
        {error && <p role="alert" className="error">{error}</p>}
        <button className="btn">Sign up</button>
      </form>
      <p className="text-sm text-muted">
        Have an account? <Link href="/login" className="link">Log in</Link>
      </p>
    </main>
  );
}
