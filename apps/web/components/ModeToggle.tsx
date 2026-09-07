import { Cpu, FlaskConical } from "lucide-react";

import { Button } from "./ui/button";

export function ModeToggle({
  mode,
  onModeChange
}: {
  mode: "dry-run" | "real";
  onModeChange: (mode: "dry-run" | "real") => void;
}) {
  return (
    <div className="grid grid-cols-2 rounded-md border border-border bg-black/20 p-1">
      <Button
        type="button"
        variant={mode === "dry-run" ? "primary" : "ghost"}
        className="h-8"
        onClick={() => onModeChange("dry-run")}
        title="Use mocked Vivado, board programming, and UART"
      >
        <FlaskConical size={16} />
        Dry
      </Button>
      <Button
        type="button"
        variant={mode === "real" ? "primary" : "ghost"}
        className="h-8"
        onClick={() => onModeChange("real")}
        title="Use real Vivado, board, and UART"
      >
        <Cpu size={16} />
        Real
      </Button>
    </div>
  );
}
