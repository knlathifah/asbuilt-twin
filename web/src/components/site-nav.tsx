"use client";

import { useEffect, useState } from "react";

const LINKS = [
  { href: "#problem", label: "Problem" },
  { href: "#pipeline", label: "Pipeline" },
  { href: "#twin", label: "Twin" },
  { href: "#delivery", label: "Delivery" },
];

export function SiteNav({ repoUrl }: { repoUrl: string }) {
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header
      className={`fixed inset-x-0 top-0 z-50 h-16 border-b transition-colors duration-150 ${
        scrolled ? "border-line bg-bg/85 backdrop-blur-md" : "border-transparent"
      }`}
    >
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:bg-supply focus:px-3 focus:py-2 focus:text-bg"
      >
        Skip to content
      </a>
      <nav aria-label="Primary" className="mx-auto flex h-full max-w-[1200px] items-center justify-between px-6 md:px-12 lg:px-16">
        <a href="#top" className="font-display text-base font-extrabold tracking-tight">
          AsBuilt<span className="text-supply">/</span>Twin
        </a>
        <ul className="hidden items-center gap-8 md:flex">
          {LINKS.map((l) => (
            <li key={l.href}>
              <a href={l.href} className="text-sm font-medium text-fg-2 transition-colors duration-150 hover:text-fg">
                {l.label}
              </a>
            </li>
          ))}
        </ul>
        <a
          href={repoUrl}
          className="font-mono text-xs text-fg-2 underline decoration-line underline-offset-4 transition-colors duration-150 hover:text-fg"
        >
          Source on GitHub
        </a>
      </nav>
    </header>
  );
}
