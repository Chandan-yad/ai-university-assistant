"use client";

import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import AskPanel from "../../ask-panel";
import { api, ApiError, type Resource } from "../../lib/api";
import { Icon, Skeleton } from "../../ui";

function Reader() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [resource, setResource] = useState<Resource | null>(null);
  const [error, setError] = useState("");
  const [page, setPage] = useState(Number(useSearchParams().get("page")) || 1);

  useEffect(() => {
    api<Resource>(`/resources/${id}`)
      .then(setResource)
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) router.replace("/login");
        else if (err instanceof ApiError && err.status === 404) setError("File not found");
        else setError("Could not load this file");
      });
  }, [id, router]);

  const isPdf = resource?.filename.toLowerCase().endsWith(".pdf");
  // browsers cannot show Word or PowerPoint files inline; the assistant still answers from their text
  const canPreview = isPdf || resource?.filename.toLowerCase().endsWith(".txt");

  return (
    <main className="page page-wide">
      <Link href="/subjects" className="back"><Icon name="left" size={16} /> All subjects</Link>
      {error && <p role="alert" className="error">{error}</p>}
      {!resource && !error && <Skeleton className="h-[60vh]" />}
      {resource && (
        <>
          <h1 className="h1 flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-soft text-brand"><Icon name="file" size={22} /></span>{resource.title}</h1>
          <div className="grid gap-4 lg:grid-cols-[1fr_22rem]">
            <div className="flex flex-col gap-2">
              {isPdf && (
                <label className="text-sm">
                  Go to page{" "}
                  <input
                    type="number"
                    min={1}
                    value={page}
                    onChange={(e) => setPage(Math.max(1, Number(e.target.value) || 1))}
                    className="input w-20 py-1"
                  />
                </label>
              )}
              {canPreview ? (
                /* key forces a reload, because changing only #page does not move an open viewer */
                <iframe
                  key={page}
                  src={`/api/resources/${id}/file${isPdf ? `#page=${page}` : ""}`}
                  title={resource.title}
                  className="h-[70vh] w-full rounded-xl border bg-card lg:h-[80vh]"
                />
              ) : (
                <div className="card text-sm">
                  <p className="mb-2 text-muted">This file type has no in-browser preview. You can still ask questions about it.</p>
                  <a href={`/api/resources/${id}/file`} className="link">Download {resource.filename}</a>
                </div>
              )}
            </div>
            <AskPanel
              documentId={resource.id}
              page={isPdf ? page : undefined}
              onCite={(c) => c.resource_id === resource.id && c.page && setPage(c.page)}
            />
          </div>
        </>
      )}
    </main>
  );
}

export default function ReadPage() {
  return (
    <Suspense>
      <Reader />
    </Suspense>
  );
}
