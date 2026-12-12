import type { ReactNode } from "react";
import { Icon, type IconName } from "./ui";

const POINTS: { icon: IconName; text: string }[] = [
  { icon: "quote", text: "Answers that show the page of your notes they came from" },
  { icon: "pen", text: "Practice questions with instant, honest grading" },
  { icon: "target", text: "See which topics to revise first" },
];

// Two columns on a laptop: a brand panel and the form. On a phone only the form is shown.
export default function AuthShell({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <main className="mx-auto grid w-full max-w-5xl flex-1 items-center gap-10 px-4 py-8 sm:px-6 lg:grid-cols-2 lg:py-14">
      <section className="hero-gradient relative hidden overflow-hidden rounded-3xl border p-10 lg:block">
        <span className="chip">AKTU B.Tech CSE</span>
        <h2 className="mt-4 text-3xl font-extrabold leading-tight tracking-tight">
          Study smarter, <span className="text-gradient">inside your syllabus.</span>
        </h2>
        <ul className="mt-8 flex flex-col gap-4">
          {POINTS.map((p) => (
            <li key={p.text} className="flex items-start gap-3">
              <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-card text-brand shadow-soft">
                <Icon name={p.icon} size={18} />
              </span>
              <span className="pt-1.5 text-sm text-muted">{p.text}</span>
            </li>
          ))}
        </ul>
      </section>
      <section className="mx-auto flex w-full max-w-sm flex-col gap-6">
        <div>
          <h1 className="h1">{title}</h1>
          <p className="mt-1 text-sm text-muted">{subtitle}</p>
        </div>
        {children}
      </section>
    </main>
  );
}
