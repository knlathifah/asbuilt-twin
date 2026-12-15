"use client";

import dynamic from "next/dynamic";
import { useState } from "react";
import type { QaIssue } from "./twin-map";

const TwinMap = dynamic(() => import("./twin-map").then((m) => m.TwinMap), {
  ssr: false,
  loading: () => (
    <div className="grid min-h-[28rem] place-items-center bg-surface lg:min-h-[36rem]">
      <p className="font-mono text-sm text-fg-2">Loading ArcGIS map and pipeline output…</p>
    </div>
  ),
});

export function TwinSection({ issues }: { issues: QaIssue[] }) {
  const [focus, setFocus] = useState<QaIssue | null>(null);

  return (
    <div className="space-y-px">
      <TwinMap focus={focus} />
      <div className="relative overflow-x-auto bg-surface">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">QA issues found in the sample drawing</caption>
          <thead className="font-mono text-xs uppercase tracking-[0.1em] text-fg-3">
            <tr className="border-b border-line">
              <th scope="col" className="px-3 py-3 md:px-5 font-medium">Severity</th>
              <th scope="col" className="px-3 py-3 md:px-5 font-medium">Rule</th>
              <th scope="col" className="hidden px-3 py-3 md:px-5 font-medium md:table-cell">What the pipeline saw</th>
              <th scope="col" className="px-3 py-3 md:px-5 font-medium">
                <span className="sr-only">Locate</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {issues.map((issue) => (
              <tr key={issue.id} className="border-b border-line last:border-0">
                <td className="px-3 py-3 md:px-5">
                  <SeverityTag severity={issue.severity} />
                </td>
                <td className="px-3 py-3 md:px-5">
                  <span className="font-mono text-xs text-fg-2">{issue.rule}</span>
                  <span className="mt-1 block text-sm text-fg-2 [overflow-wrap:anywhere] md:hidden">{issue.message}</span>
                </td>
                <td className="hidden px-3 py-3 md:px-5 text-fg-2 md:table-cell">{issue.message}</td>
                <td className="px-3 py-3 md:px-5 text-right">
                  <button
                    type="button"
                    onClick={() => {
                      setFocus({ ...issue });
                      document.getElementById("twin")?.scrollIntoView({ block: "start" });
                    }}
                    className="min-h-11 px-3 font-mono text-xs text-supply transition-colors duration-150 hover:text-supply-hover"
                    aria-label={`Show ${issue.rule} issue on the map`}
                  >
                    Locate
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function SeverityTag({ severity }: { severity: QaIssue["severity"] }) {
  const error = severity === "error";
  return (
    <span className={`inline-flex items-center gap-2 font-mono text-xs ${error ? "text-qa-error" : "text-qa-warning"}`}>
      {error ? (
        <svg aria-hidden viewBox="0 0 10 10" className="size-2.5">
          <circle cx="5" cy="5" r="4" fill="none" stroke="currentColor" strokeWidth="2" />
        </svg>
      ) : (
        <svg aria-hidden viewBox="0 0 10 10" className="size-2.5">
          <path d="M5 1 9.5 9h-9z" fill="none" stroke="currentColor" strokeWidth="1.6" />
        </svg>
      )}
      {severity}
    </span>
  );
}
