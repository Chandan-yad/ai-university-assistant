import Link from "next/link";
import { Icon, type IconName } from "./ui";

const PORTALS: { role: string; href: string; icon: IconName; title: string; text: string; cta: string }[] = [
  { role: "student", href: "/login", icon: "user", title: "Student", text: "Ask questions, practise past-paper topics and track your progress.", cta: "Student login" },
  { role: "teacher", href: "/login?role=teacher", icon: "book", title: "Faculty", text: "Upload notes and papers for your subjects and review practice questions.", cta: "Faculty login" },
  { role: "admin", href: "/login?role=admin", icon: "shield", title: "Admin", text: "Create faculty accounts, assign subjects and watch the whole system.", cta: "Admin login" },
];

const FEATURES: { icon: IconName; title: string; text: string }[] = [
  { icon: "quote", title: "Answers with sources", text: "Every answer shows the page of your notes it came from. If the notes do not cover it, the assistant says so instead of guessing." },
  { icon: "pen", title: "Practice that gets graded", text: "Past-paper and teacher-approved questions for every topic. Write your answer and get a score with feedback." },
  { icon: "target", title: "Know what to revise", text: "Topics that appeared in past papers are marked, and your progress page lists the weakest topics first." },
];

const STEPS = [
  "Pick your subject and open a unit",
  "Ask a question, read the cited answer",
  "Practise the topic and check your score",
];

const SUBJECTS = ["Data Structure", "Computer Organization", "Discrete Structures", "Python", "Labs"];

export default function Home() {
  return (
    <main className="flex-1">
      <section className="hero-gradient border-b">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-14 sm:px-6 sm:py-20 lg:grid-cols-[1.1fr_0.9fr]">
          <div className="flex flex-col gap-6">
            <span className="chip self-start">
              <Icon name="bolt" size={13} /> AKTU B.Tech CSE · Semester 3
            </span>
            <h1 className="text-4xl font-extrabold leading-[1.1] tracking-tight sm:text-6xl">
              Exam prep that stays <span className="text-gradient">inside your syllabus.</span>
            </h1>
            <p className="max-w-xl text-lg text-muted">
              Ask questions about your notes, practise past-paper topics and see exactly where you are weak. Built for the
              subjects you are studying, not the whole internet.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link href="/register" className="btn px-6 py-3 text-base">Get started</Link>
              <Link href="/login" className="btn-ghost px-6 py-3 text-base">Log in</Link>
            </div>
            <div className="flex flex-wrap gap-2 pt-2">
              {SUBJECTS.map((s) => (
                <span key={s} className="rounded-full border bg-card px-3 py-1 text-xs font-medium text-muted">{s}</span>
              ))}
            </div>
          </div>

          {/* A made-up example, so visitors see what an answer looks like. */}
          <div className="card flex flex-col gap-3 p-5 sm:p-6" aria-hidden="true">
            <div className="flex items-center gap-2 text-xs font-semibold text-muted">
              <Icon name="sparkles" size={15} className="text-brand" /> Example
            </div>
            <div className="self-end rounded-2xl rounded-br-md bg-gradient-to-br from-brand to-brand-2 px-4 py-2.5 text-sm font-medium text-brand-fg">
              What is a circular queue?
            </div>
            <div className="rounded-2xl rounded-bl-md border bg-background px-4 py-3 text-sm">
              A circular queue wraps the rear index back to the start with modulo arithmetic, so freed slots at the front are
              reused. <span className="font-bold text-brand">[1]</span>
            </div>
            <div className="flex items-center gap-2 rounded-xl border bg-brand-soft/60 px-3 py-2 text-xs">
              <Icon name="file" size={15} className="text-brand" />
              <span className="font-semibold">[1] Data Structure notes</span>
              <span className="text-muted">· page 12</span>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 pt-14 sm:px-6">
        <h2 className="h2 mb-4">Choose your login</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {PORTALS.map((p) => (
            <Link key={p.role} href={p.href} className="card card-hover flex flex-col gap-3">
              <span className="grid h-11 w-11 place-items-center rounded-xl bg-brand-soft text-brand">
                <Icon name={p.icon} size={22} />
              </span>
              <h3 className="font-semibold">{p.title}</h3>
              <p className="text-sm leading-relaxed text-muted">{p.text}</p>
              <span className="mt-auto flex items-center gap-1 text-sm font-semibold text-brand">
                {p.cta} <Icon name="right" size={16} />
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-4 px-4 py-14 sm:px-6 md:grid-cols-3">
        {FEATURES.map((f) => (
          <div key={f.title} className="card card-hover flex flex-col gap-3">
            <span className="grid h-11 w-11 place-items-center rounded-xl bg-brand-soft text-brand">
              <Icon name={f.icon} size={22} />
            </span>
            <h2 className="h2">{f.title}</h2>
            <p className="text-sm leading-relaxed text-muted">{f.text}</p>
          </div>
        ))}
      </section>

      <section className="mx-auto max-w-6xl px-4 pb-16 sm:px-6">
        <div className="card flex flex-col gap-6 p-6 sm:p-8">
          <h2 className="h2">How it works</h2>
          <ol className="grid gap-4 md:grid-cols-3">
            {STEPS.map((s, i) => (
              <li key={s} className="flex items-center gap-3">
                <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-gradient-to-br from-brand to-brand-2 text-sm font-bold text-brand-fg">
                  {i + 1}
                </span>
                <span className="text-sm font-medium">{s}</span>
              </li>
            ))}
          </ol>
        </div>
        <p className="mt-6 text-center text-sm text-muted">
          Answers are written by an AI from your uploaded notes. Check anything important against your textbook.
        </p>
      </section>
    </main>
  );
}
