"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api, type Hit, type Resource, type User } from "../../lib/api";

const STATUS_STYLE: Record<Resource["status"], string> = {
  pending: "text-zinc-500",
  processing: "text-amber-600",
  ready: "text-green-600",
  failed: "text-red-600",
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
    f.set("visibility", me?.role === "teacher" ? "official" : "private");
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

  const official = me?.role === "teacher";

  return (
    <section className="flex flex-col gap-4">
      <h2 className="text-xl font-semibold">Notes and papers</h2>

      <form onSubmit={search} className="flex gap-2">
        <input name="q" required placeholder="Search this subject…" className="flex-1 rounded border p-2" />
        <button className="rounded bg-black px-4 text-white">Search</button>
      </form>
      {hits && (
        <ul className="flex flex-col gap-2">
          {hits.length === 0 && <li className="text-zinc-600">Nothing found.</li>}
          {hits.map((h) => (
            <li key={h.chunk_id} className="rounded border p-3 text-sm">
              <div className="mb-1 font-medium">
                {h.title}
                {h.page && <span className="text-zinc-500"> · page {h.page}</span>}
              </div>
              <p className="text-zinc-700">{h.text}</p>
            </li>
          ))}
        </ul>
      )}

      <ul className="flex flex-col gap-2">
        {resources.length === 0 && <li className="text-zinc-600">No files yet.</li>}
        {resources.map((r) => (
          <li key={r.id} className="flex items-center justify-between gap-2 rounded border p-3">
            <div>
              <div className="font-medium">{r.title}</div>
              <div className="text-sm text-zinc-500">
                {r.kind} · {r.visibility} ·{" "}
                <span className={STATUS_STYLE[r.status]}>{r.status}</span>
              </div>
              {r.error && <div className="text-sm text-red-600">{r.error}</div>}
            </div>
            <div className="flex gap-3 text-sm">
              {r.status === "ready" && (
                <Link href={`/read/${r.id}`} className="underline">
                  Open
                </Link>
              )}
              {r.mine && (
                <>
                {r.status === "failed" && (
                  <button onClick={() => act(`/resources/${r.id}/retry`, {})} className="underline">
                    Retry
                  </button>
                )}
                <button onClick={() => act(`/resources/${r.id}`, undefined, "DELETE")} className="underline">
                  Delete
                </button>
                </>
              )}
            </div>
          </li>
        ))}
      </ul>

      <form onSubmit={upload} className="flex flex-col gap-2 rounded border p-3">
        <div className="font-medium">
          {official ? "Upload official material" : "Upload a private file (only you can see it)"}
        </div>
        <input name="file" type="file" accept=".pdf,.docx,.pptx,.txt" required />
        <select name="kind" className="rounded border p-2">
          <option value="notes">Notes</option>
          <option value="pyq">Previous-year paper</option>
          <option value="syllabus">Syllabus</option>
        </select>
        {error && <p className="text-sm text-red-600">{error}</p>}
        <button className="rounded bg-black p-2 text-white">Upload</button>
      </form>
    </section>
  );
}
