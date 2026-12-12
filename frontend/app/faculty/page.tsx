"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { StaffSubjects, Stat, usePending } from "../dashboard-parts";
import { api, ApiError, homeFor, type Subject, type User } from "../lib/api";

export default function FacultyHome() {
  const router = useRouter();
  const [me, setMe] = useState<User | null>(null);
  const [subjects, setSubjects] = useState<Subject[] | null>(null);
  const [error, setError] = useState("");
  const pending = usePending(subjects);

  useEffect(() => {
    api<User>("/auth/me")
      .then(async (user) => {
        if (user.role !== "teacher") return router.replace(homeFor(user.role)); // students and admins have their own home
        setMe(user);
        setSubjects(await api<Subject[]>("/teacher/subjects"));
      })
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) router.replace("/login");
        else setError("Could not load your subjects");
      });
  }, [router]);

  const waiting = Object.values(pending).reduce((a, b) => a + b, 0);
  return (
    <main className="page">
      <div>
        <p className="eyebrow">Faculty dashboard</p>
        <h1 className="h1 capitalize">{me ? `Hi, ${me.email.split("@")[0].replace(/[._-]+/g, " ")}` : "Your subjects"}</h1>
        <p className="mt-1 text-sm text-muted">Upload notes and past papers for your subjects and review practice questions before students see them as approved.</p>
      </div>
      {error && <p role="alert" className="error">{error}</p>}
      <div className="grid gap-4 sm:grid-cols-2">
        <Stat label="Subjects you teach" value={subjects ? subjects.length : "…"} icon="book" />
        <Stat label="Questions waiting for review" value={subjects ? waiting : "…"} icon="review" />
      </div>
      <h2 className="h2">Your subjects</h2>
      <StaffSubjects subjects={subjects} pending={pending} />
    </main>
  );
}
