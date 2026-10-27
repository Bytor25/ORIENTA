import type { HTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export function Card({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn("rounded-2xl border border-emerald-950/5 bg-white p-5 shadow-card", className)}
      {...props}
    />
  );
}
