import { CloudOff, Inbox, LoaderCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

function StateCard({
  icon,
  title,
  text,
  children,
  role,
}: {
  icon: React.ReactNode;
  title: string;
  text?: string;
  children?: React.ReactNode;
  role?: "status" | "alert";
}) {
  return (
    <div
      role={role}
      className="flex min-h-56 flex-col items-center justify-center gap-2 rounded-xl border border-line bg-surface p-5 text-center"
    >
      <span className="text-brand" aria-hidden="true">
        {icon}
      </span>
      <p className="pt-1 text-lg font-bold leading-6 text-ink">{title}</p>
      {text && <p className="max-w-sm text-sm leading-5 text-ink-soft">{text}</p>}
      {children}
    </div>
  );
}

export function LoadingState({ label = "Cargando datos" }: { label?: string }) {
  return (
    <StateCard
      role="status"
      icon={<LoaderCircle size={32} className="animate-spin" />}
      title={label}
      text="Esto puede tardar unos segundos."
    />
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <StateCard
      role="alert"
      icon={<CloudOff size={32} />}
      title="No pudimos cargar los datos"
      text={message}
    >
      {onRetry && (
        <div className="pt-2">
          <Button variant="secondary" onClick={onRetry}>
            <RefreshCw size={20} aria-hidden="true" />
            Reintentar
          </Button>
        </div>
      )}
    </StateCard>
  );
}

export function EmptyState({ message, title }: { message: string; title?: string }) {
  return title ? (
    <StateCard icon={<Inbox size={32} />} title={title} text={message} />
  ) : (
    <StateCard icon={<Inbox size={32} />} title={message} />
  );
}
