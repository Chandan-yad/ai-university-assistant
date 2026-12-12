"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, homeFor, ROLE_LABEL, type Role, type User } from "./lib/api";
import { Icon, type IconName } from "./ui";

const ROLE_STYLE: Record<string, string> = {
  student: "bg-sky-500/15 text-sky-600 dark:text-sky-300",
  teacher: "bg-emerald-500/15 text-emerald-600 dark:text-emerald-300",
  admin: "bg-violet-500/15 text-violet-600 dark:text-violet-300",
};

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

  // Every role has its own home; only students have Progress.
  const links: { href: string; label: string; icon: IconName }[] = [
    { href: homeFor(me?.role), label: me?.role === "student" ? "Subjects" : "Dashboard", icon: "home" },
    ...(me?.role === "student" ? [{ href: "/progress", label: "Progress", icon: "chart" as IconName }] : []),
  ];
  const active = (href: string) => pathname === href || pathname.startsWith(href + "/");

  return (
    <>
      <header className="sticky top-0 z-20 border-b bg-card/80 backdrop-blur-xl">
        <nav className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-2.5 sm:px-6">
          <Link href={me ? homeFor(me.role) : "/"} className="flex items-center gap-2.5 font-bold tracking-tight">
            <span className="grid h-8 w-8 place-items-center rounded-xl bg-gradient-to-br from-brand to-brand-2 text-xs font-extrabold text-brand-fg shadow-sm">
              AU
            </span>
            <span>
              AI University <span className="text-gradient">Assistant</span>
            </span>
          </Link>

          {me ? (
            <div className="flex items-center gap-1.5">
              <div className="mr-2 hidden items-center gap-1 md:flex">
                {links.map((l) => (
                  <Link
                    key={l.href}
                    href={l.href}
                    className={`flex items-center gap-1.5 rounded-xl px-3 py-2 text-sm font-medium transition ${
                      active(l.href) ? "bg-brand-soft text-brand" : "text-muted hover:text-foreground"
                    }`}
                  >
                    <Icon name={l.icon} size={17} />
                    {l.label}
                  </Link>
                ))}
              </div>
              <span className={`rounded-full px-2.5 py-1 text-xs font-bold ${ROLE_STYLE[me.role] ?? ROLE_STYLE.student}`} title="Your role">
                {ROLE_LABEL[me.role as Role] ?? me.role}
              </span>
              <span
                className="grid h-9 w-9 place-items-center rounded-full bg-brand-soft text-sm font-bold uppercase text-brand"
                title={me.email}
              >
                {me.email[0]}
              </span>
              <button onClick={logout} className="btn-ghost hidden md:inline-flex" aria-label="Log out">
                <Icon name="logout" size={16} /> Log out
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2 text-sm">
              <Link href="/login" className="btn-ghost">Log in</Link>
              <Link href="/register" className="btn">Sign up</Link>
            </div>
          )}
        </nav>
      </header>

      {me && (
        <nav className="fixed inset-x-0 bottom-0 z-20 flex border-t bg-card/90 backdrop-blur-xl md:hidden" aria-label="Main">
          {[...links, { href: "#logout", label: "Log out", icon: "logout" as IconName }].map((l) =>
            l.href === "#logout" ? (
              <button key={l.href} onClick={logout} className="flex flex-1 flex-col items-center gap-0.5 py-2.5 text-xs font-medium text-muted">
                <Icon name={l.icon} size={21} />
                {l.label}
              </button>
            ) : (
              <Link
                key={l.href}
                href={l.href}
                className={`flex flex-1 flex-col items-center gap-0.5 py-2.5 text-xs font-medium ${active(l.href) ? "text-brand" : "text-muted"}`}
              >
                <Icon name={l.icon} size={21} />
                {l.label}
              </Link>
            ),
          )}
        </nav>
      )}
    </>
  );
}
