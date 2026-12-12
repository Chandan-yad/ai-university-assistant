"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import AuthShell from "../auth-shell";
import { api, homeFor, ROLE_LABEL, type Role, type User } from "../lib/api";
import { Icon, type IconName } from "../ui";

const PORTALS: { role: Role; icon: IconName; subtitle: string }[] = [
  { role: "student", icon: "user", subtitle: "Log in to continue studying." },
  { role: "teacher", icon: "book", subtitle: "Upload notes and review questions for your subjects." },
  { role: "admin", icon: "shield", subtitle: "Manage faculty, subjects and study material." },
];

function LoginForm() {
  const router = useRouter();
  const start = useSearchParams().get("role");
  const [role, setRole] = useState<Role>(PORTALS.some((p) => p.role === start) ? (start as Role) : "student");
  const [error, setError] = useState("");
  const portal = PORTALS.find((p) => p.role === role)!;

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    try {
      // The server checks that the account really has this role, so each tab only admits its own people.
      const user = await api<User>("/auth/login", { email: f.get("email"), password: f.get("password"), portal: role });
      router.push(homeFor(user.role));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    }
  }

  return (
    <AuthShell title={`${ROLE_LABEL[role]} login`} subtitle={portal.subtitle}>
      <div role="tablist" aria-label="Who is logging in" className="grid grid-cols-3 gap-1 rounded-2xl border bg-card p-1 shadow-soft">
        {PORTALS.map((p) => (
          <button
            key={p.role}
            role="tab"
            type="button"
            aria-selected={role === p.role}
            onClick={() => {
              setRole(p.role);
              setError("");
            }}
            className={`flex flex-col items-center gap-1 rounded-xl px-2 py-2.5 text-xs font-semibold transition sm:flex-row sm:justify-center sm:gap-2 sm:text-sm ${
              role === p.role ? "bg-gradient-to-br from-brand to-brand-2 text-brand-fg shadow-sm" : "text-muted hover:text-foreground"
            }`}
          >
            <Icon name={p.icon} size={17} />
            {ROLE_LABEL[p.role]}
          </button>
        ))}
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
        <button className="btn">Log in as {ROLE_LABEL[role].toLowerCase()}</button>
      </form>
      {role === "student" ? (
        <p className="text-sm text-muted">
          New here? <Link href="/register" className="link font-semibold">Create a student account</Link>
        </p>
      ) : (
        <p className="text-sm text-muted">
          {role === "teacher" ? "Faculty" : "Admin"} accounts are created by an admin. No account yet? Ask your admin.
        </p>
      )}
    </AuthShell>
  );
}

export default function Login() {
  return (
    <Suspense>
      <LoginForm />
    </Suspense>
  );
}
