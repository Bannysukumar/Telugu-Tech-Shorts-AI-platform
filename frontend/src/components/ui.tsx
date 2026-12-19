import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import { cn } from "../utils/cn";

export function Button({
  className,
  variant = "primary",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "danger" | "ghost" }) {
  const styles = {
    primary: "bg-accent-blue text-navy-950 hover:brightness-110 font-semibold",
    secondary: "bg-navy-700/80 hover:bg-navy-600 text-ink-100 border border-white/10",
    danger: "bg-accent-coral/90 hover:bg-accent-coral text-white",
    ghost: "bg-transparent hover:bg-white/5 text-ink-100",
  }[variant];
  return (
    <button
      className={cn(
        "focus-ring inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition disabled:opacity-50",
        styles,
        className
      )}
      {...props}
    />
  );
}

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      {...props}
      className={cn(
        "focus-ring w-full rounded-xl border border-white/10 bg-navy-900/80 px-3 py-2.5 text-sm text-ink-50 placeholder:text-ink-500",
        props.className
      )}
    />
  );
}

export function Textarea(props: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      {...props}
      className={cn(
        "focus-ring w-full rounded-xl border border-white/10 bg-navy-900/80 px-3 py-2.5 text-sm text-ink-50 placeholder:text-ink-500",
        props.className
      )}
    />
  );
}

export function Select(props: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      {...props}
      className={cn(
        "focus-ring w-full rounded-xl border border-white/10 bg-navy-900/80 px-3 py-2.5 text-sm text-ink-50",
        props.className
      )}
    />
  );
}

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cn("rounded-2xl border border-white/10 bg-navy-800/70 p-5 shadow-panel backdrop-blur-sm", className)}>
      {children}
    </div>
  );
}

export function Badge({ children, tone = "slate" }: { children: ReactNode; tone?: "slate" | "green" | "amber" | "rose" | "blue" }) {
  const map = {
    slate: "bg-white/10 text-ink-100",
    green: "bg-accent-mint/15 text-accent-mint",
    amber: "bg-amber-500/15 text-amber-200",
    rose: "bg-accent-coral/15 text-rose-200",
    blue: "bg-accent-blue/15 text-accent-blue",
  }[tone];
  return <span className={cn("inline-flex items-center rounded-lg px-2.5 py-1 text-xs font-medium", map)}>{children}</span>;
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-xl bg-white/10", className)} />;
}

export function EmptyState({ title, body }: { title: string; body: string }) {
  return (
    <Card className="text-center">
      <h3 className="font-display text-lg font-semibold">{title}</h3>
      <p className="mt-2 text-sm text-ink-400">{body}</p>
    </Card>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <Card className="border-accent-coral/30">
      <p className="text-rose-200">{message}</p>
    </Card>
  );
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
      <div className="min-w-0">
        <h1 className="font-display text-2xl font-semibold tracking-tight text-ink-50 md:text-3xl">{title}</h1>
        {subtitle ? <p className="mt-1 max-w-2xl text-sm leading-relaxed text-ink-400">{subtitle}</p> : null}
      </div>
      {actions}
    </div>
  );
}

export function statusTone(status?: string) {
  if (!status) return "slate" as const;
  if (["completed", "published", "idle"].includes(status)) return "green" as const;
  if (["failed"].includes(status)) return "rose" as const;
  if (["pending", "processing", "scheduled", "uploading", "busy"].includes(status)) return "amber" as const;
  return "blue" as const;
}
