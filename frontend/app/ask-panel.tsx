"use client";

import Link from "next/link";
import { useState } from "react";
import { api, type Answer, type Citation } from "./lib/api";

type Props = {
  subjectId?: number;
  documentId?: number; // set inside the reader: answers come from this file only
  page?: number; // the page the student is looking at
  onCite?: (c: Citation) => void; // reader: jump in place instead of navigating
};

export default function AskPanel({ subjectId, documentId, page, onCite }: Props) {
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [rating, setRating] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function ask(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const question = String(new FormData(e.currentTarget).get("question")).trim();
    if (!question) return;
    setBusy(true);
    setError("");
    setAnswer(null);
    setRating(0);
    try {
      setAnswer(
        await api<Answer>("/ai/ask", {
          question,
          subject_id: subjectId,
          document_id: documentId,
          page: documentId ? page : undefined,
        }),
      );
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
        <button onClick={() => onCite(c)} className="link">
          Open page {c.page}
        </button>
      )
    ) : (
      <Link href={`/read/${c.resource_id}${c.page ? `?page=${c.page}` : ""}`} className="link">
        Open{c.page ? ` page ${c.page}` : ""}
      </Link>
    );

  return (
    <section className="card flex flex-col gap-3">
      <h2 className="font-semibold">Ask about {documentId ? "this file" : "this subject"}</h2>
      <form onSubmit={ask} className="flex flex-col gap-2">
        <textarea
          name="question"
          required
          maxLength={1000}
          rows={2}
          placeholder="e.g. Explain how a binary search tree works"
          className="input"
        />
        <button disabled={busy} className="btn">
          {busy ? "Thinking…" : "Ask"}
        </button>
      </form>
      {error && <p role="alert" className="error">{error}</p>}
      {answer && (
        <div className="flex flex-col gap-3 text-sm">
          <p className={`whitespace-pre-wrap ${answer.grounded ? "" : "text-muted"}`}>{answer.answer}</p>
          {answer.suggestions.length > 0 && (
            <p className="text-muted">Maybe check: {answer.suggestions.join(", ")}</p>
          )}
          {answer.citations.length > 0 && (
            <ul className="flex flex-col gap-2">
              {answer.citations.map((c) => (
                <li key={c.n} className="rounded-lg border bg-brand-soft/50 p-2">
                  <div className="font-medium">
                    [{c.n}] {c.title}
                    {c.page && <span className="text-muted"> · page {c.page}</span>}
                    {cite(c) && <> · {cite(c)}</>}
                  </div>
                  <p className="mt-1 text-muted">{c.text}</p>
                </li>
              ))}
            </ul>
          )}
          {answer.grounded && (
            <div className="flex gap-2">
              <button onClick={() => rate(1)} aria-label="Helpful" className={`btn-ghost px-2 py-1 ${rating === 1 ? "border-brand bg-brand-soft" : ""}`}>
                👍
              </button>
              <button onClick={() => rate(-1)} aria-label="Not helpful" className={`btn-ghost px-2 py-1 ${rating === -1 ? "border-brand bg-brand-soft" : ""}`}>
                👎
              </button>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
