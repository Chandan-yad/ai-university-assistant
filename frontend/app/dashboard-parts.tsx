"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type Subject } from "./lib/api";
import { Icon, Skeleton, subjectLook } from "./ui";

export function SubjectCard({ s, footer }: { s: Subject; footer?: React.ReactNode }) {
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

export function Stat({ label, value, icon }: { label: string; value: React.ReactNode; icon: React.ComponentProps<typeof Icon>["name"] }) {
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

export function Grid({ children }: { children: React.ReactNode }) {
  return <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{children}</div>;
}


// Pending practice questions per subject. shortcut: one request per subject, fine for a few dozen subjects.
export function usePending(subjects: Subject[] | null) {
  const [pending, setPending] = useState<Record<number, number>>({});
  useEffect(() => {
    if (!subjects) return;
    Promise.all(
      subjects.map((s) =>
        api<unknown[]>(`/teacher/questions?subject_id=${s.id}&status=pending`).then((q) => [s.id, q.length] as const, () => [s.id, 0] as const),
      ),
    ).then((rows) => setPending(Object.fromEntries(rows)));
  }, [subjects]);
  return pending;
}

// Subject cards with Review and Upload shortcuts: the faculty home and the admin's Subjects tab.
export function StaffSubjects({ subjects, pending }: { subjects: Subject[] | null; pending: Record<number, number> }) {
  if (!subjects) return <Grid>{[0, 1, 2].map((i) => <Skeleton key={i} className="h-32" />)}</Grid>;
  if (subjects.length === 0) return <p className="card text-sm text-muted">No subjects assigned yet. Ask an admin to assign some.</p>;
  return (
    <Grid>
      {subjects.map((s) => (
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
  );
}
