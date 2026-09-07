import { ArrowDownLeft, ArrowUpRight } from "lucide-react";

import type { UartTranscript as Row } from "@/lib/types";

export function UartTranscript({ rows }: { rows: Row[] }) {
  return (
    <div className="scrollbar-thin max-h-64 overflow-auto border-t border-border bg-black/20">
      {rows.length === 0 ? (
        <div className="p-4 text-sm text-muted">No UART transcript yet.</div>
      ) : (
        rows.map((row, index) => (
          <div key={`${row.case}-${index}`} className="grid grid-cols-[96px_32px_1fr] gap-2 border-b border-white/5 px-4 py-2 text-sm">
            <span className="truncate text-muted" title={row.case}>
              {row.case}
            </span>
            {row.direction === "host" ? (
              <ArrowUpRight size={16} className="text-warning" />
            ) : (
              <ArrowDownLeft size={16} className="text-success" />
            )}
            <code className="truncate font-mono text-slate-100">{row.data}</code>
          </div>
        ))
      )}
    </div>
  );
}
