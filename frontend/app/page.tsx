import Link from "next/link";

const FEATURES = [
  {
    title: "Answers with sources",
    text: "Ask anything about a subject. Every answer shows the page of your notes it came from, and says so when the notes do not cover it.",
  },
  {
    title: "Practice that gets graded",
    text: "Past-paper and teacher-approved questions for each topic. Write your answer and get a score with feedback.",
  },
  {
    title: "Know what to revise",
    text: "Topics that appeared in past papers are marked, and your progress page lists the weakest topics first.",
  },
];

export default function Home() {
  return (
    <main className="page page-center gap-10 py-12 sm:py-20">
      <section className="flex flex-col gap-5">
        <span className="chip self-start">AKTU B.Tech CSE · Semester 3</span>
        <h1 className="text-3xl font-bold leading-tight tracking-tight sm:text-5xl">
          Exam prep that stays inside your syllabus.
        </h1>
        <p className="max-w-xl text-lg text-muted">
          Ask questions about your notes, practise past-paper topics and see where you are weak. Built for the subjects you
          are actually studying, not the whole internet.
        </p>
        <div className="flex flex-wrap gap-3">
          <Link href="/register" className="btn px-5 py-2.5">Create an account</Link>
          <Link href="/login" className="btn-ghost px-5 py-2.5">Log in</Link>
        </div>
      </section>

      <section className="grid gap-4 sm:grid-cols-3">
        {FEATURES.map((f) => (
          <div key={f.title} className="card flex flex-col gap-2">
            <h2 className="font-semibold">{f.title}</h2>
            <p className="text-sm text-muted">{f.text}</p>
          </div>
        ))}
      </section>

      <p className="text-sm text-muted">
        Answers are written by an AI from your uploaded notes. Check anything important against your textbook.
      </p>
    </main>
  );
}
