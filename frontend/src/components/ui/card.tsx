import type { HTMLAttributes } from "react";
import { cn } from "@/lib/utils";

// Radio de 10 px, borde de 1 px y sin sombra dentro de la página.
export function Card({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cn("rounded-xl border border-line bg-surface p-5", className)} {...props} />
  );
}
