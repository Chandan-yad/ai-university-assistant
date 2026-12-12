"use client";

import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { api, ApiError, homeFor, isStaff, type SubjectDetail, type User } from "../../lib/api";
import AskPanel from "../../ask-panel";
import { Icon, Skeleton, subjectLook } from "../../ui";
import Resources from "./resources";

const TABS = [
  { id: "syllabus", label: "Syllabus", icon: "book" },
  { id: "ask", label: "Ask AI", icon: "sparkles" },
  { id: "notes", label: "Notes & papers", icon: "file" },
] as const;
type Tab = (typeof TABS)[number]["id"];

function SubjectView() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const start = useSearchParams().get("tab");
  const [tab, setTab] = useState<Tab>(TABS.some((t) => t.id === start) ? (start as Tab) : "syllabus");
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

  const look = subject ? subjectLook(subject.name) : null;
  const topics = subject?.units.reduce((n, u) => n + u.topics.length, 0) ?? 0;
  const asked = subject?.units.reduce((n, u) => n + u.topics.filter((t) => t.badge).length, 0) ?? 0;

  return (
    <main className="page">
      <Link href={homeFor(me?.role)} className="back"><Icon name="left" size={16} /> {isStaff(me) ? "Dashboard" : "All subjects"}</Link>
      {error && <p role="alert" className="error">{error}</p>}
      {!subject && !error && <Skeleton className="h-36" />}
      {subject && look && (
        <>
          <section className={`card hero-gradient relative overflow-hidden ${look.tone}`}>
            <span className="tone-bar absolute inset-y-0 left-0 w-1.5" />
            <div className="flex flex-wrap items-center justify-between gap-4 pl-2">
              <div className="flex items-center gap-4">
                <span className="tone-tile h-14 w-14"><Icon name={look.icon} size={28} /></span>
                <div>
                  <span className="eyebrow">{subject.code}</span>
                  <h1 className="h1">{subject.name}</h1>
                  <p className="mt-1 text-sm text-muted">
                    {subject.units.length} {subject.units.length === 1 ? "unit" : "units"} · {topics} topics
                    {asked > 0 && <> · {asked} asked in past papers</>}
                  </p>
                </div>
              </div>
              {isStaff(me) && (
                <Link href={`/review/${subject.id}`} className="btn-ghost"><Icon name="review" size={16} /> Review questions</Link>
              )}
            </div>
          </section>

          <div role="tablist" className="flex gap-1 rounded-2xl border bg-card p-1 shadow-soft">
            {TABS.map((t) => (
              <button
                key={t.id}
                role="tab"
                aria-selected={tab === t.id}
                onClick={() => setTab(t.id)}
                className={`flex flex-1 items-center justify-center gap-2 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${
                  tab === t.id ? "bg-gradient-to-br from-brand to-brand-2 text-brand-fg shadow-sm" : "text-muted hover:text-foreground"
                }`}
              >
                <Icon name={t.icon} size={17} />
                <span className="hidden sm:inline">{t.label}</span>
                <span className="sm:hidden">{t.id === "notes" ? "Notes" : t.id === "ask" ? "Ask" : "Syllabus"}</span>
              </button>
            ))}
          </div>

          {tab === "syllabus" && (
            <div className={`flex flex-col gap-3 ${look.tone}`}>
              {subject.units.map((u, i) => (
                <details key={u.id} open={i === 0} className="card group p-0">
                  <summary className="flex cursor-pointer list-none items-center justify-between gap-3 p-4 sm:p-5 [&::-webkit-details-marker]:hidden">
                    <span className="flex items-center gap-3">
                      <span className="tone-tile h-9 w-9 text-sm font-bold">{u.number}</span>
                      <span className="font-semibold">{u.title}</span>
                    </span>
                    <span className="flex items-center gap-2 text-xs text-muted">
                      {u.topics.length} topics
                      <Icon name="down" size={18} className="transition group-open:rotate-180" />
                    </span>
                  </summary>
                  <ul className="divide-y border-t px-4 sm:px-5">
                    {u.topics.map((t) => (
                      <li key={t.id} className="flex items-center justify-between gap-3 py-3">
                        <span className="min-w-0 flex-1 text-sm">
                          {t.title}
                          {t.badge && (
                            <span className="ml-2 inline-flex items-center gap-1 rounded-full bg-warn/15 px-2 py-0.5 text-xs font-semibold text-warn">
                              <Icon name="bolt" size={11} />
                              {t.badge === "frequent" ? "Frequently asked" : "Asked before"} · {t.pyq_count}
                            </span>
                          )}
                        </span>
                        <Link href={`/practice/${t.id}`} className="btn-ghost shrink-0 py-1.5">
                          <Icon name="pen" size={14} /> Practise
                        </Link>
                      </li>
                    ))}
                  </ul>
                </details>
              ))}
            </div>
          )}
          {tab === "ask" && <AskPanel subjectId={subject.id} />}
          {tab === "notes" && <Resources subjectId={subject.id} />}
        </>
      )}
    </main>
  );
}

export default function SubjectPage() {
  return (
    <Suspense>
      <SubjectView />
    </Suspense>
  );
}
