"use client";

import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import AskPanel from "../../ask-panel";
import { api, ApiError, type Resource } from "../../lib/api";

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

  return (
    <main className="mx-auto flex min-h-screen max-w-6xl flex-col gap-4 p-6">
      <Link href="/subjects" className="text-sm underline">← All subjects</Link>
      {error && <p className="text-red-600">{error}</p>}
      {resource && (
        <>
          <h1 className="text-xl font-semibold">{resource.title}</h1>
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
                    className="w-20 rounded border p-1"
                  />
                </label>
              )}
              {/* key forces a reload, because changing only #page does not move an open viewer */}
              <iframe
                key={page}
                src={`/api/resources/${id}/file${isPdf ? `#page=${page}` : ""}`}
                title={resource.title}
                className="h-[80vh] w-full rounded border"
              />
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
