import { ChevronDown, ChevronUp, Search, Terminal } from "lucide-react";
import { useMemo, useState } from "react";

import type { LogEvent } from "@/lib/types";

export function LogViewer({
  logs,
  collapsed,
  onCollapsedChange,
}: {
  logs: LogEvent[];
  collapsed: boolean;
  onCollapsedChange: (collapsed: boolean) => void;
}) {
  const [query, setQuery] = useState("");
  const [stage, setStage] = useState("ALL");
  const stages = useMemo(() => ["ALL", ...Array.from(new Set(logs.map((log) => log.stage)))], [logs]);
  const filtered = logs.filter((log) => {
    const haystack = `${log.stage} ${log.level} ${log.message}`.toLowerCase();
    return (stage === "ALL" || log.stage === stage) && haystack.includes(query.toLowerCase());
  });

  return (
    <section className={`flex shrink-0 flex-col border-t border-border bg-panel ${collapsed ? "h-11" : "h-72"}`}>
      <div className="flex h-11 shrink-0 items-center justify-between gap-3 px-4">
        <button
          type="button"
          onClick={() => onCollapsedChange(!collapsed)}
          className="flex min-w-0 items-center gap-2 text-sm font-medium text-foreground"
          title={collapsed ? "Open logs" : "Collapse logs"}
        >
          <Terminal size={16} className="text-accent" />
          <span>Logs</span>
          <span className="rounded-md border border-border bg-black/20 px-2 py-0.5 text-xs text-muted">
            {filtered.length}/{logs.length}
          </span>
        </button>
        <div className="flex min-w-0 flex-1 items-center justify-end gap-2">
          {!collapsed ? (
            <>
              <label className="relative w-full max-w-xl">
                <Search className="pointer-events-none absolute left-2 top-2.5 text-muted" size={15} />
                <input
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  className="h-8 w-full rounded-md border border-border bg-black/25 pl-8 pr-3 text-sm text-foreground outline-none focus:border-accent"
                  placeholder="Search logs"
                />
              </label>
              <select
                value={stage}
                onChange={(event) => setStage(event.target.value)}
                className="h-8 rounded-md border border-border bg-black/25 px-2 text-sm outline-none focus:border-accent"
              >
                {stages.map((item) => (
                  <option key={item}>{item}</option>
                ))}
              </select>
            </>
          ) : null}
          <button
            type="button"
            onClick={() => onCollapsedChange(!collapsed)}
            className="flex h-8 w-8 items-center justify-center rounded-md border border-border bg-black/20 text-muted hover:text-foreground"
            title={collapsed ? "Open logs" : "Collapse logs"}
          >
            {collapsed ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>
        </div>
      </div>
      {!collapsed ? (
        <div className="scrollbar-thin min-h-0 flex-1 overflow-auto border-t border-border bg-black/25 font-mono text-xs">
          {filtered.length === 0 ? (
            <div className="p-4 text-muted">No log lines yet.</div>
          ) : (
            filtered.map((log, index) => {
              const isVivadoError = /ERROR:|CRITICAL WARNING:/i.test(log.message) || log.level === "error";
              return (
                <div
                  key={`${log.ts}-${index}`}
                  className="grid grid-cols-[104px_132px_minmax(0,1fr)] gap-3 border-b border-white/5 px-4 py-1.5"
                >
                  <span className="text-muted">{new Date(log.ts).toLocaleTimeString()}</span>
                  <span className={isVivadoError ? "text-danger" : "text-accent"}>{log.stage}</span>
                  <span className={isVivadoError ? "break-words text-red-100" : "break-words text-slate-200"}>
                    {log.message}
                  </span>
                </div>
              );
            })
          )}
        </div>
      ) : null}
    </section>
  );
}
