"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, type User } from "./lib/api";

export default function Nav() {
  const pathname = usePathname();
  const router = useRouter();
  const [me, setMe] = useState<User | null>(null);

  // Asked again on every page change, so the links follow login and logout.
  useEffect(() => {
    api<User>("/auth/me").then(setMe, () => setMe(null));
  }, [pathname]);

  async function logout() {
    await api("/auth/logout", {});
    setMe(null);
    router.replace("/login");
  }

  return (
    <header className="sticky top-0 z-10 border-b bg-card/90 backdrop-blur">
      <nav className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-4 gap-y-1 px-4 py-2.5 sm:px-6">
        <Link href={me ? "/subjects" : "/"} className="flex items-center gap-2 font-semibold">
          <span className="grid h-7 w-7 place-items-center rounded-lg bg-brand text-xs font-bold text-brand-fg">AU</span>
          <span className="hidden sm:inline">AI University Assistant</span>
        </Link>
        <div className="flex items-center gap-1 text-sm">
          {me ? (
            <>
              {me.role !== "student" && <span className="chip mr-1 capitalize">{me.role}</span>}
              <Link href="/subjects" className="btn-ghost border-transparent bg-transparent">Subjects</Link>
              <Link href="/progress" className="btn-ghost border-transparent bg-transparent">Progress</Link>
              <button onClick={logout} className="btn-ghost">Log out</button>
            </>
          ) : (
            <>
              <Link href="/login" className="btn-ghost border-transparent bg-transparent">Log in</Link>
              <Link href="/register" className="btn">Sign up</Link>
            </>
          )}
        </div>
      </nav>
    </header>
  );
}
