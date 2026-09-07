import { clsx } from "clsx";
import type { ButtonHTMLAttributes } from "react";

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "ghost" | "danger";
};

export function Button({ className, variant = "secondary", ...props }: ButtonProps) {
  const variants = {
    primary: "bg-accent text-slate-950 hover:bg-cyan-300 border-transparent",
    secondary: "bg-white/[0.06] text-foreground hover:bg-white/10 border-border",
    ghost: "bg-transparent text-muted hover:text-foreground hover:bg-white/[0.06] border-transparent",
    danger: "bg-danger/[0.18] text-red-100 hover:bg-danger/[0.28] border-danger/30"
  };

  return (
    <button
      className={clsx(
        "inline-flex h-9 items-center justify-center gap-2 rounded-md border px-3 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-45",
        variants[variant],
        className
      )}
      {...props}
    />
  );
}
