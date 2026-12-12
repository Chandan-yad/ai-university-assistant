"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api, isStaff, type Hit, type Resource, type User } from "../../lib/api";
import { Icon } from "../../ui";

const STATUS_STYLE: Record<Resource["status"], string> = {
  pending: "text-muted",
  processing: "text-warn",
  ready: "text-ok",
  failed: "text-bad",
};

export default function Resources({ subjectId }: { subjectId: number }) {
  const [me, setMe] = useState<User | null>(null);
  const [resources, setResources] = useState<Resource[]>([]);
  const [hits, setHits] = useState<Hit[] | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(
    () => api<Resource[]>(`/resources?subject_id=${subjectId}`).then(setResources, () => {}),
    [subjectId],
  );

  useEffect(() => {
    api<User>("/auth/me").then(setMe, () => {});
    load();
  }, [load]);

  // Uploads are processed in the background: keep refreshing while any is unfinished.
  const busy = resources.some((r) => r.status === "pending" || r.status === "processing");
  useEffect(() => {
    if (!busy) return;
    const timer = setInterval(load, 3000);
    return () => clearInterval(timer);
  }, [busy, load]);

  async function upload(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    f.set("visibility", isStaff(me) ? "official" : "private");
    f.set("subject_id", String(subjectId));
    setError("");
    try {
      await api("/resources", f);
      form.reset();
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    }
  }

  async function act(path: string, body: unknown, method?: string) {
    try {
      await api(path, body, method);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    }
  }

  async function search(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const q = new FormData(e.currentTarget).get("q");
    try {
      setHits(await api<Hit[]>(`/search?q=${encodeURIComponent(String(q))}&subject_id=${subjectId}`));
    } catch {
      setError("Search failed");
    }
  }

  const official = isStaff(me);

  return (
    <section className="flex flex-col gap-5">
      <form onSubmit={search} className="flex gap-2">
        <div className="relative flex-1">
          <Icon name="search" size={18} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-muted" />
          <input name="q" required placeholder="Search this subject's notes…" aria-label="Search this subject" className="input pl-10" />
        </div>
        <button className="btn">Search</button>
      </form>
      {hits && (
        <ul className="flex flex-col gap-2">
          {hits.length === 0 && <li className="card text-sm text-muted">Nothing found.</li>}
          {hits.map((h) => (
            <li key={h.chunk_id} className="card p-4 text-sm">
              <div className="mb-1 flex items-center gap-2 font-semibold">
                <Icon name="file" size={15} className="text-brand" />
                {h.title}
                {h.page && <span className="font-normal text-muted">page {h.page}</span>}
              </div>
              <p className="line-clamp-4 text-muted">{h.text}</p>
            </li>
          ))}
        </ul>
      )}

      <div className="flex flex-col gap-3">
        <h2 className="h2">Files</h2>
        {resources.length === 0 && (
          <div className="card flex flex-col items-center gap-2 py-10 text-center text-sm text-muted">
            <Icon name="file" size={28} />
            No files yet.{official ? " Upload the first notes below." : ""}
          </div>
        )}
        <ul className="flex flex-col gap-2">
          {resources.map((r) => (
            <li key={r.id} className="card flex flex-wrap items-center justify-between gap-3 p-4">
              <div className="flex min-w-0 items-center gap-3">
                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-soft text-brand">
                  <Icon name={r.kind === "pyq" ? "pen" : "file"} size={20} />
                </span>
                <div className="min-w-0">
                  <div className="truncate font-semibold">{r.title}</div>
                  <div className="flex flex-wrap items-center gap-x-2 text-xs text-muted">
                    <span className="capitalize">{r.kind === "pyq" ? "past paper" : r.kind}</span>
                    <span>·</span>
                    <span className="capitalize">{r.visibility}</span>
                    <span>·</span>
                    <span className={`font-semibold ${STATUS_STYLE[r.status]}`}>{r.status}</span>
                  </div>
                  {r.error && <div className="text-xs text-bad">{r.error}</div>}
                </div>
              </div>
              <div className="flex gap-2">
                {r.status === "ready" && (
                  <Link href={`/read/${r.id}`} className="btn-ghost">Open</Link>
                )}
                {r.mine && (
                  <>
                    {r.status === "failed" && (
                      <button onClick={() => act(`/resources/${r.id}/retry`, {})} className="btn-ghost"><Icon name="retry" size={15} /> Retry</button>
                    )}
                    <button onClick={() => act(`/resources/${r.id}`, undefined, "DELETE")} className="btn-ghost text-bad" aria-label={`Delete ${r.title}`}>
                      <Icon name="trash" size={15} />
                    </button>
                  </>
                )}
              </div>
            </li>
          ))}
        </ul>
      </div>

      <form onSubmit={upload} className="card flex flex-col gap-4">
        <div className="flex items-center gap-3">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-soft text-brand"><Icon name="upload" size={20} /></span>
          <div>
            <div className="font-semibold">{official ? "Upload official material" : "Upload a private file"}</div>
            <div className="text-xs text-muted">
              {official ? "Visible to every student of this subject." : "Only you can see it."} PDF, Word, PowerPoint or text.
            </div>
          </div>
        </div>
        <input name="file" type="file" accept=".pdf,.docx,.pptx,.txt" required aria-label="File to upload" className="input file:mr-3 file:rounded-lg file:border-0 file:bg-brand-soft file:px-3 file:py-1.5 file:font-semibold file:text-brand" />
        <select name="kind" aria-label="Kind of file" className="input">
          <option value="notes">Notes</option>
          <option value="pyq">Previous-year paper</option>
          <option value="syllabus">Syllabus</option>
        </select>
        {error && <p role="alert" className="error">{error}</p>}
        <button className="btn">Upload</button>
      </form>
    </section>
  );
}
