const API_URL = process.env.API_URL ?? "http://localhost:8000";

async function apiStatus(): Promise<boolean> {
  try {
    const res = await fetch(`${API_URL}/health`, { cache: "no-store" });
    return res.ok;
  } catch {
    return false;
  }
}

export const dynamic = "force-dynamic";

export default async function Home() {
  const up = await apiStatus();
  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col justify-center gap-4 p-8">
      <h1 className="text-3xl font-semibold">AI University Assistant</h1>
      <p className="text-zinc-600">
        Syllabus and PYQ-aware exam prep with cited answers.
      </p>
      <p>
        API:{" "}
        <span className={up ? "text-green-600" : "text-red-600"}>
          {up ? "connected" : "unreachable"}
        </span>
      </p>
    </main>
  );
}
