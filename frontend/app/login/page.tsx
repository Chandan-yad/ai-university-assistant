"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "../lib/api";

export default function Login() {
  const router = useRouter();
  const [error, setError] = useState("");

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    try {
      await api("/auth/login", { email: f.get("email"), password: f.get("password") });
      router.push("/subjects");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    }
  }

  return (
    <main className="page page-center max-w-sm">
      <div>
        <h1 className="text-2xl font-bold">Welcome back</h1>
        <p className="text-sm text-muted">Log in to continue studying.</p>
      </div>
      <form onSubmit={submit} className="card flex flex-col gap-4">
        <label className="label">
          Email
          <input name="email" type="email" required autoComplete="email" className="input" />
        </label>
        <label className="label">
          Password
          <input name="password" type="password" required autoComplete="current-password" className="input" />
        </label>
        {error && <p role="alert" className="error">{error}</p>}
        <button className="btn">Log in</button>
      </form>
      <p className="text-sm text-muted">
        New here? <Link href="/register" className="link">Create an account</Link>
      </p>
    </main>
  );
}
