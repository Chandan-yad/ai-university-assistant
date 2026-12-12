"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { StaffSubjects, Stat, usePending } from "../dashboard-parts";
import { api, ApiError, homeFor, ROLE_LABEL, type AdminUser, type Overview, type Role, type Subject, type User } from "../lib/api";
import { Icon, Skeleton } from "../ui";

const TABS = [
  { id: "overview", label: "Overview", icon: "chart" },
  { id: "people", label: "People", icon: "user" },
  { id: "subjects", label: "Subjects", icon: "book" },
] as const;
type Tab = (typeof TABS)[number]["id"];

function SubjectPicker({ subjects, value, onChange }: { subjects: Subject[]; value: number[]; onChange: (ids: number[]) => void }) {
  return (
    <div className="flex flex-wrap gap-2">
      {subjects.map((s) => {
        const on = value.includes(s.id);
        return (
          <button
            type="button"
            key={s.id}
            aria-pressed={on}
            onClick={() => onChange(on ? value.filter((i) => i !== s.id) : [...value, s.id])}
            className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${on ? "border-brand bg-brand-soft text-brand" : "text-muted hover:text-foreground"}`}
          >
            {s.code}
          </button>
        );
      })}
    </div>
  );
}

function randomPassword() {
  const alphabet = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  return Array.from(crypto.getRandomValues(new Uint8Array(12)), (b) => alphabet[b % alphabet.length]).join("");
}

function NewAccount({ subjects, onDone }: { subjects: Subject[]; onDone: (msg: string) => void }) {
  const [role, setRole] = useState<"teacher" | "admin">("teacher");
  const [ids, setIds] = useState<number[]>([]);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget; // React clears currentTarget after the first await
    const email = String(new FormData(form).get("email"));
    setError("");
    try {
      await api("/admin/users", { email, password, role, subject_ids: role === "teacher" ? ids : [] });
      onDone(`${ROLE_LABEL[role]} account created for ${email}. Share the password with them; they log in from the ${ROLE_LABEL[role]} tab.`);
      form.reset();
      setPassword("");
      setIds([]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create the account");
    }
  }

  return (
    <form onSubmit={submit} className="card flex flex-col gap-4">
      <div className="flex items-center gap-3">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-soft text-brand"><Icon name="user" size={20} /></span>
        <div>
          <h2 className="font-semibold">Add faculty or admin</h2>
          <p className="text-xs text-muted">They sign in from their own login tab with this email and password.</p>
        </div>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="label">
          Email
          <input name="email" type="email" required className="input" />
        </label>
        <label className="label">
          Password (8+ characters)
          <span className="flex gap-2">
            <input value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} className="input" />
            <button type="button" className="btn-ghost shrink-0" onClick={() => setPassword(randomPassword())}>Generate</button>
          </span>
        </label>
      </div>
      <label className="label sm:max-w-xs">
        Role
        <select value={role} onChange={(e) => setRole(e.target.value as "teacher" | "admin")} className="input">
          <option value="teacher">Faculty (only the subjects below)</option>
          <option value="admin">Admin (everything)</option>
        </select>
      </label>
      {role === "teacher" && (
        <div className="flex flex-col gap-2">
          <span className="label">Subjects they teach</span>
          <SubjectPicker subjects={subjects} value={ids} onChange={setIds} />
        </div>
      )}
      {error && <p role="alert" className="error">{error}</p>}
      <button className="btn self-start">Create account</button>
    </form>
  );
}

function PersonRow({ u, me, subjects, subjectIds, onSaved }: { u: AdminUser; me: User; subjects: Subject[]; subjectIds: number[]; onSaved: (msg: string) => void }) {
  const [ids, setIds] = useState(subjectIds);
  const [role, setRole] = useState<"teacher" | "admin">(u.role === "admin" ? "admin" : "teacher");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const editable = u.role !== "student";

  async function save() {
    setError("");
    try {
      await api(`/admin/users/${u.id}`, { role, subject_ids: role === "teacher" ? ids : undefined, password: password || undefined });
      setPassword("");
      onSaved(`Saved ${u.email}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save");
    }
  }

  return (
    <details className="card group p-0">
      <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-3 p-4 [&::-webkit-details-marker]:hidden">
        <span className="flex min-w-0 items-center gap-3">
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-brand-soft text-sm font-bold uppercase text-brand">{u.email[0]}</span>
          <span className="min-w-0">
            <span className="block truncate font-semibold">{u.email}{u.id === me.id && <span className="ml-2 text-xs font-normal text-muted">(you)</span>}</span>
            <span className="text-xs text-muted">
              {ROLE_LABEL[u.role]}
              {u.role === "teacher" && ` · ${u.subjects.length ? u.subjects.join(", ") : "no subjects yet"}`}
              {u.role === "student" && u.semester ? ` · semester ${u.semester}` : ""}
            </span>
          </span>
        </span>
        {editable && <Icon name="down" size={18} className="text-muted transition group-open:rotate-180" />}
      </summary>
      {editable && (
        <div className="flex flex-col gap-4 border-t p-4">
          <label className="label sm:max-w-xs">
            Role
            <select value={role} disabled={u.id === me.id} onChange={(e) => setRole(e.target.value as "teacher" | "admin")} className="input">
              <option value="teacher">Faculty</option>
              <option value="admin">Admin</option>
            </select>
          </label>
          {role === "teacher" && (
            <div className="flex flex-col gap-2">
              <span className="label">Subjects they teach</span>
              <SubjectPicker subjects={subjects} value={ids} onChange={setIds} />
            </div>
          )}
          <label className="label sm:max-w-xs">
            New password (leave empty to keep it)
            <span className="flex gap-2">
              <input value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} className="input" />
              <button type="button" className="btn-ghost shrink-0" onClick={() => setPassword(randomPassword())}>Generate</button>
            </span>
          </label>
          {error && <p role="alert" className="error">{error}</p>}
          <button onClick={save} className="btn self-start">Save changes</button>
        </div>
      )}
    </details>
  );
}

export default function AdminHome() {
  const router = useRouter();
  const [me, setMe] = useState<User | null>(null);
  const [tab, setTab] = useState<Tab>("overview");
  const [overview, setOverview] = useState<Overview | null>(null);
  const [people, setPeople] = useState<AdminUser[] | null>(null);
  const [subjects, setSubjects] = useState<Subject[] | null>(null);
  const [filter, setFilter] = useState<Role>("teacher");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const pending = usePending(subjects);

  const load = useCallback(() => {
    api<Overview>("/admin/overview").then(setOverview);
    api<AdminUser[]>("/admin/users").then(setPeople);
  }, []);

  useEffect(() => {
    api<User>("/auth/me")
      .then(async (user) => {
        if (user.role !== "admin") return router.replace(homeFor(user.role)); // only admins belong here
        setMe(user);
        setSubjects(await api<Subject[]>("/teacher/subjects"));
        load();
      })
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) router.replace("/login");
        else setError("Could not load the admin dashboard");
      });
  }, [router, load]);

  const done = (msg: string) => {
    setNote(msg);
    load();
  };
  const shown = people?.filter((p) => p.role === filter) ?? [];
  const idsOf = (u: AdminUser) => subjects?.filter((s) => u.subjects.includes(s.code)).map((s) => s.id) ?? [];

  return (
    <main className="page">
      <div>
        <p className="eyebrow">Admin dashboard</p>
        <h1 className="h1">Manage the platform</h1>
        <p className="mt-1 text-sm text-muted">Create faculty accounts, choose their subjects, and see how the system is doing.</p>
      </div>
      {error && <p role="alert" className="error">{error}</p>}

      <div role="tablist" className="flex gap-1 rounded-2xl border bg-card p-1 shadow-soft">
        {TABS.map((t) => (
          <button
            key={t.id}
            role="tab"
            aria-selected={tab === t.id}
            onClick={() => setTab(t.id)}
            className={`flex flex-1 items-center justify-center gap-2 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${tab === t.id ? "bg-gradient-to-br from-brand to-brand-2 text-brand-fg shadow-sm" : "text-muted hover:text-foreground"}`}
          >
            <Icon name={t.icon} size={17} /> {t.label}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {!overview && [0, 1, 2, 3, 4, 5].map((i) => <Skeleton key={i} className="h-24" />)}
          {overview && (
            <>
              <Stat label="Students" value={overview.students} icon="user" />
              <Stat label="Faculty" value={overview.teachers} icon="book" />
              <Stat label="Admins" value={overview.admins} icon="shield" />
              <Stat label="Subjects" value={overview.subjects} icon="grid" />
              <Stat label="Files (notes and papers)" value={overview.files} icon="file" />
              <Stat label="Questions waiting for review" value={overview.questions_pending} icon="review" />
              {overview.files_failed > 0 && <Stat label="Files that failed to index" value={overview.files_failed} icon="retry" />}
            </>
          )}
        </div>
      )}

      {tab === "people" && me && subjects && (
        <>
          {note && <p role="status" className="card border-brand text-sm font-medium">{note}</p>}
          <NewAccount subjects={subjects} onDone={done} />
          <div className="flex gap-2">
            {(["teacher", "admin", "student"] as Role[]).map((r) => (
              <button key={r} onClick={() => setFilter(r)} aria-pressed={filter === r} className={`btn-ghost ${filter === r ? "border-brand bg-brand-soft text-brand" : ""}`}>
                {ROLE_LABEL[r]}{r === "teacher" ? "" : "s"} {people ? `(${people.filter((p) => p.role === r).length})` : ""}
              </button>
            ))}
          </div>
          <div className="flex flex-col gap-3">
            {!people && <Skeleton className="h-16" />}
            {people && shown.length === 0 && <p className="card text-sm text-muted">Nobody here yet.</p>}
            {shown.map((u) => (
              <PersonRow key={`${u.id}-${u.subjects.join()}-${u.role}`} u={u} me={me} subjects={subjects} subjectIds={idsOf(u)} onSaved={done} />
            ))}
          </div>
        </>
      )}

      {tab === "subjects" && <StaffSubjects subjects={subjects} pending={pending} />}
    </main>
  );
}
