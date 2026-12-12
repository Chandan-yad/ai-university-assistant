"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ApiError, isStaff, type Progress, type Subject, type User } from "../lib/api";
import { Icon, Ring, Skeleton, subjectLook } from "../ui";

function SubjectCard({ s, footer }: { s: Subject; footer?: React.ReactNode }) {
  const { icon, tone } = subjectLook(s.name);
  return (
    <div className={`card card-hover flex flex-col gap-4 ${tone}`}>
      <Link href={`/subjects/${s.id}`} className="flex items-start gap-3">
        <span className="tone-tile h-12 w-12"><Icon name={icon} size={24} /></span>
        <span className="min-w-0">
          <span className="eyebrow block">{s.code}</span>
          <span className="block font-semibold leading-snug">{s.name}</span>
        </span>
      </Link>
      {footer ?? (
        <Link href={`/subjects/${s.id}`} className="mt-auto flex items-center gap-1 text-sm font-semibold text-brand">
          Open <Icon name="right" size={16} />
        </Link>
      )}
    </div>
  );
}

function Stat({ label, value, icon }: { label: string; value: React.ReactNode; icon: React.ComponentProps<typeof Icon>["name"] }) {
  return (
    <div className="card flex items-center gap-4 p-4 sm:p-5">
      <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-brand-soft text-brand"><Icon name={icon} size={22} /></span>
      <div>
        <div className="text-2xl font-bold leading-none">{value}</div>
        <div className="mt-1 text-sm text-muted">{label}</div>
      </div>
    </div>
  );
}

function Grid({ children }: { children: React.ReactNode }) {
  return <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{children}</div>;
}

export default function Subjects() {
  const router = useRouter();
  const [me, setMe] = useState<User | null>(null);
  const [subjects, setSubjects] = useState<Subject[] | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [pending, setPending] = useState<Record<number, number>>({});
  const [error, setError] = useState("");

  useEffect(() => {
    api<User>("/auth/me")
      .then(async (user) => {
        setMe(user);
        const staff = isStaff(user);
        if (!staff) api<Progress>("/progress").then(setProgress, () => {});
        const list = await api<Subject[]>(staff ? "/teacher/subjects" : "/subjects");
        setSubjects(list);
        if (staff) {
          // One request per subject is fine for a few dozen subjects.
          const counts = await Promise.all(
            list.map((s) =>
              api<unknown[]>(`/teacher/questions?subject_id=${s.id}&status=pending`).then((q) => [s.id, q.length] as const, () => [s.id, 0] as const),
            ),
          );
          setPending(Object.fromEntries(counts));
        }
      })
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) router.replace("/login");
        else setError("Could not load subjects");
      });
  }, [router]);

  const name = me ? me.email.split("@")[0].replace(/[._-]+/g, " ") : "";
  const staff = isStaff(me);
  const labs = subjects?.filter((s) => /lab/i.test(s.name)) ?? [];
  const theory = subjects?.filter((s) => !/lab/i.test(s.name)) ?? [];
  const avg = progress && progress.topics.length
    ? Math.round(progress.topics.reduce((a, t) => a + t.average_percent, 0) / progress.topics.length)
    : null;
  const totalPending = Object.values(pending).reduce((a, b) => a + b, 0);

  return (
    <main className="page">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="eyebrow">{staff ? `${me?.role} dashboard` : me?.semester ? `Semester ${me.semester}` : "Dashboard"}</p>
          <h1 className="h1 capitalize">{me ? `Hi, ${name}` : "Your subjects"}</h1>
          <p className="mt-1 text-sm text-muted">
            {staff ? "Review practice questions and manage notes for your subjects." : "Pick a subject to read notes, ask questions and practise."}
          </p>
        </div>
      </div>

      {error && <p role="alert" className="error">{error}</p>}

      {staff ? (
        <div className="grid gap-4 sm:grid-cols-2">
          <Stat label="Subjects you manage" value={subjects ? subjects.length : "…"} icon="book" />
          <Stat label="Questions waiting for review" value={subjects ? totalPending : "…"} icon="review" />
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-3">
          <Stat label="Questions asked" value={progress ? progress.asked : "…"} icon="sparkles" />
          <Stat label="Practice answers" value={progress ? progress.attempts : "…"} icon="pen" />
          <div className="card flex items-center gap-4 p-4 sm:p-5">
            <Ring percent={avg ?? 0} label={avg === null ? "–" : `${avg}%`} size={56} />
            <div>
              <div className="font-semibold">Average score</div>
              <div className="text-sm text-muted">{avg === null ? "Practise to see it" : "across practised topics"}</div>
            </div>
          </div>
        </div>
      )}

      {!staff && progress && progress.asked === 0 && progress.attempts === 0 && (
        <section className="card hero-gradient flex flex-col gap-3">
          <h2 className="h2">Get started in three steps</h2>
          <ol className="grid gap-3 text-sm sm:grid-cols-3">
            {["Open a subject. Topics asked in past papers are marked.", "Ask the assistant a question. Every answer shows its source page.", "Press Practise on a topic and get your answer graded."].map((t, i) => (
              <li key={t} className="flex items-start gap-3">
                <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-gradient-to-br from-brand to-brand-2 text-xs font-bold text-brand-fg">{i + 1}</span>
                <span className="text-muted">{t}</span>
              </li>
            ))}
          </ol>
        </section>
      )}

      {!staff && progress && progress.topics.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className="h2">Revise next</h2>
          <div className="grid gap-3 sm:grid-cols-3">
            {progress.topics.slice(0, 3).map((t) => (
              <Link key={t.topic_id} href={`/practice/${t.topic_id}`} className="card card-hover flex items-center gap-3 p-4">
                <Ring percent={t.average_percent} size={48} />
                <span className="min-w-0">
                  <span className="block truncate text-sm font-semibold">{t.topic}</span>
                  <span className="text-xs text-muted">{t.subject_code} · practise now</span>
                </span>
              </Link>
            ))}
          </div>
        </section>
      )}

      {!subjects && !error && (
        <Grid>{[0, 1, 2, 3, 4, 5].map((i) => <Skeleton key={i} className="h-32" />)}</Grid>
      )}
      {subjects?.length === 0 && <p className="text-muted">No subjects for your account yet.</p>}

      {staff ? (
        <Grid>
          {subjects?.map((s) => (
            <SubjectCard
              key={s.id}
              s={s}
              footer={
                <div className="mt-auto flex flex-wrap gap-2 text-sm">
                  <Link href={`/review/${s.id}`} className="btn-ghost">
                    <Icon name="review" size={15} /> Review
                    {pending[s.id] ? <span className="rounded-full bg-warn/20 px-1.5 text-xs font-bold text-warn">{pending[s.id]}</span> : null}
                  </Link>
                  <Link href={`/subjects/${s.id}?tab=notes`} className="btn-ghost"><Icon name="upload" size={15} /> Upload</Link>
                </div>
              }
            />
          ))}
        </Grid>
      ) : (
        <>
          {theory.length > 0 && (
            <section className="flex flex-col gap-3">
              <h2 className="h2">Subjects</h2>
              <Grid>{theory.map((s) => <SubjectCard key={s.id} s={s} />)}</Grid>
            </section>
          )}
          {labs.length > 0 && (
            <section className="flex flex-col gap-3">
              <h2 className="h2">Labs</h2>
              <Grid>{labs.map((s) => <SubjectCard key={s.id} s={s} />)}</Grid>
            </section>
          )}
        </>
      )}
    </main>
  );
}
