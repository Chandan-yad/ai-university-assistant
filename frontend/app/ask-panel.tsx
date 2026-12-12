"use client";

import Link from "next/link";
import { useState } from "react";
import { api, type Answer, type Citation } from "./lib/api";
import { Icon } from "./ui";

type Props = {
  subjectId?: number;
  documentId?: number; // set inside the reader: answers come from this file only
  page?: number; // the page the student is looking at
  onCite?: (c: Citation) => void; // reader: jump in place instead of navigating
};

export default function AskPanel({ subjectId, documentId, page, onCite }: Props) {
  const [asked, setAsked] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [rating, setRating] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function ask(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const question = String(new FormData(form).get("question")).trim();
    if (!question) return;
    setBusy(true);
    setError("");
    setAnswer(null);
    setRating(0);
    setAsked(question);
    try {
      setAnswer(
        await api<Answer>("/ai/ask", {
          question,
          subject_id: subjectId,
          document_id: documentId,
          page: documentId ? page : undefined,
        }),
      );
      form.reset();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  async function rate(value: 1 | -1) {
    if (!answer) return;
    setRating(value);
    await api(`/ai/messages/${answer.message_id}/feedback`, { rating: value }).catch(() => setRating(0));
  }

  // Inside the reader a page-less citation (plain text file) has nowhere to jump to.
  const cite = (c: Citation) =>
    onCite ? (
      c.page && (
        <button onClick={() => onCite(c)} className="link font-semibold">
          Open page {c.page}
        </button>
      )
    ) : (
      <Link href={`/read/${c.resource_id}${c.page ? `?page=${c.page}` : ""}`} className="link font-semibold">
        Open{c.page ? ` page ${c.page}` : ""}
      </Link>
    );

  return (
    <section className="card flex flex-col gap-4">
      <div className="flex items-center gap-2.5">
        <span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-brand to-brand-2 text-brand-fg">
          <Icon name="sparkles" size={18} />
        </span>
        <div>
          <h2 className="font-semibold leading-tight">Ask about {documentId ? "this file" : "this subject"}</h2>
          <p className="text-xs text-muted">Answers come from your notes and show their source.</p>
        </div>
      </div>

      {(asked || busy) && (
        <div className="flex flex-col gap-3 text-sm">
          <div className="max-w-[90%] self-end rounded-2xl rounded-br-md bg-gradient-to-br from-brand to-brand-2 px-4 py-2.5 font-medium text-brand-fg">
            {asked}
          </div>
          {busy && (
            <div className="flex items-center gap-1.5 self-start rounded-2xl rounded-bl-md border bg-background px-4 py-3 text-muted" role="status" aria-label="Thinking">
              <span className="h-2 w-2 animate-bounce rounded-full bg-brand" />
              <span className="h-2 w-2 animate-bounce rounded-full bg-brand [animation-delay:120ms]" />
              <span className="h-2 w-2 animate-bounce rounded-full bg-brand [animation-delay:240ms]" />
            </div>
          )}
          {answer && (
            <div className="flex flex-col gap-3">
              <p className={`whitespace-pre-wrap rounded-2xl rounded-bl-md border bg-background px-4 py-3 leading-relaxed ${answer.grounded ? "" : "text-muted"}`}>
                {answer.answer}
              </p>
              {answer.suggestions.length > 0 && (
                <p className="text-muted">Maybe check: {answer.suggestions.join(", ")}</p>
              )}
              {answer.citations.length > 0 && (
                <ul className="flex flex-col gap-2">
                  {answer.citations.map((c) => (
                    <li key={c.n} className="rounded-xl border bg-brand-soft/50 p-3">
                      <div className="flex flex-wrap items-center gap-x-2 text-xs font-semibold">
                        <Icon name="file" size={14} className="text-brand" />
                        <span>[{c.n}] {c.title}</span>
                        {c.page && <span className="font-normal text-muted">page {c.page}</span>}
                        {cite(c)}
                      </div>
                      <p className="mt-1.5 line-clamp-3 text-xs leading-relaxed text-muted">{c.text}</p>
                    </li>
                  ))}
                </ul>
              )}
              {answer.grounded && (
                <div className="flex items-center gap-2 text-xs text-muted">
                  Was this helpful?
                  <button onClick={() => rate(1)} aria-label="Helpful" className={`btn-ghost px-2 py-1 ${rating === 1 ? "border-brand bg-brand-soft text-brand" : ""}`}>
                    <Icon name="thumbup" size={15} />
                  </button>
                  <button onClick={() => rate(-1)} aria-label="Not helpful" className={`btn-ghost px-2 py-1 ${rating === -1 ? "border-brand bg-brand-soft text-brand" : ""}`}>
                    <Icon name="thumbdown" size={15} />
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      )}
      {error && <p role="alert" className="error">{error}</p>}

      <form onSubmit={ask} className="flex items-end gap-2">
        <textarea
          name="question"
          required
          maxLength={1000}
          rows={2}
          aria-label="Your question"
          placeholder="e.g. Explain how a binary search tree works"
          className="input resize-none"
        />
        <button disabled={busy} className="btn h-11 w-11 shrink-0 p-0" aria-label="Ask">
          <Icon name="send" size={18} />
        </button>
      </form>
    </section>
  );
}
