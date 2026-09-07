import { Check, Circle, Loader2, X } from "lucide-react";

const terminalFailures = new Set([
  "WRONG_ANSWER",
  "BUILD_ERROR",
  "PROGRAMMING_ERROR",
  "UART_TIMEOUT",
  "HARDWARE_ERROR",
  "SECURITY_REJECTED",
  "INTERNAL_ERROR"
]);

export function PipelineTimeline({
  stages,
  status,
  failedStage
}: {
  stages: string[];
  status: string;
  failedStage?: string | null;
}) {
  const activeIndex = stages.indexOf(status);
  const accepted = status === "ACCEPTED";
  const failed = terminalFailures.has(status);
  const failedIndex = failedStage ? stages.indexOf(failedStage) : -1;

  return (
    <div className="space-y-1">
      {stages.map((stage, index) => {
        const isActive = index === activeIndex;
        const isDone = accepted || (activeIndex > index && !failed) || (failed && failedIndex > index);
        const isFailed = failed && (stage === failedStage || (failedIndex < 0 && index === stages.length - 1));
        return (
          <div key={stage} className="grid grid-cols-[24px_1fr] gap-2">
            <div className="relative flex justify-center">
              {index < stages.length - 1 ? <div className="absolute top-6 h-[calc(100%-4px)] w-px bg-border" /> : null}
              <div className="z-10 flex h-6 w-6 items-center justify-center rounded-full border border-border bg-panel">
                {isFailed ? (
                  <X size={14} className="text-danger" />
                ) : isDone ? (
                  <Check size={14} className="text-success" />
                ) : isActive ? (
                  <Loader2 size={14} className="animate-spin text-accent" />
                ) : (
                  <Circle size={10} className="text-muted" />
                )}
              </div>
            </div>
            <div className="min-h-10 pb-2">
              <div className="flex items-center justify-between gap-3">
                <span className="text-sm font-medium text-foreground">{stage.replaceAll("_", " ")}</span>
                <span className="text-xs text-muted">
                  {isFailed ? "failed" : isDone ? "done" : isActive ? "running" : "pending"}
                </span>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
