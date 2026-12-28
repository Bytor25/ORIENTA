"use client";

import { FileText, X } from "lucide-react";
import { Button, IconButton } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";

export type LegalDocument = "terms" | "privacy";

const documents: Record<LegalDocument, { title: string }> = {
  terms: { title: "Términos de uso" },
  privacy: { title: "Política de datos" },
};

// El texto lo entrega la Universidad Católica de Oriente: hasta entonces se muestra el marcador
// del diseño aprobado, sin inventar contenido legal.
const SECTIONS = [1, 2, 3, 4, 5];

export function LegalDialog({
  document,
  onClose,
}: {
  document: LegalDocument | null;
  onClose: () => void;
}) {
  const current = document ? documents[document] : null;
  return (
    <Dialog
      open={current !== null}
      onClose={onClose}
      label={current?.title ?? "Documento legal"}
      className="m-0 h-dvh max-h-none w-full max-w-none bg-transparent md:m-auto md:h-auto md:max-h-[85dvh] md:w-[760px] md:max-w-[calc(100vw-32px)]"
    >
      <div className="flex h-dvh flex-col overflow-hidden bg-surface shadow-[0_8px_32px_rgba(2,68,38,0.35)] md:h-auto md:max-h-[85dvh] md:rounded-xl">
        <header className="flex items-start justify-between gap-4 border-b border-line py-4 pl-5 pr-3 md:pb-[18px] md:pl-8 md:pr-5 md:pt-5">
          <div>
            <h2 className="text-2xl font-bold leading-[30px] text-brand">{current?.title}</h2>
            <p className="pt-1 text-sm leading-5 text-ink-soft">
              Versión [por definir] · Vigente desde [fecha por definir]
            </p>
          </div>
          <IconButton aria-label="Cerrar" onClick={onClose}>
            <X size={24} aria-hidden="true" />
          </IconButton>
        </header>
        <div className="flex-1 space-y-[22px] overflow-y-auto px-5 py-6 md:px-8">
          {SECTIONS.map((n) => (
            <section key={n} className="space-y-1.5">
              <h3 className="text-lg font-bold leading-6 text-ink">{n}. [Título de la sección]</h3>
              <p className="text-base leading-6 text-ink">
                [Texto por definir por la Universidad Católica de Oriente.]
              </p>
            </section>
          ))}
        </div>
        <footer className="flex flex-wrap justify-end gap-3 border-t border-line px-5 py-4 md:px-8">
          <Button
            variant="secondary"
            disabled
            title="Disponible cuando la Universidad entregue el documento"
          >
            <FileText size={20} aria-hidden="true" />
            Descargar PDF
          </Button>
          <Button onClick={onClose}>Cerrar</Button>
        </footer>
      </div>
    </Dialog>
  );
}
