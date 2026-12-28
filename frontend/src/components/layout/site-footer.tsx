"use client";

import { useState } from "react";
import Image from "next/image";
import { ChevronDown, Mail, MapPin, Phone } from "lucide-react";
import { LegalDialog, type LegalDocument } from "@/components/layout/legal-dialog";
import { cn } from "@/lib/utils";

// Datos de contacto (C-10, PA-43): pendientes de definir por el equipo. Mientras no existan se
// muestra el marcador del diseño; se definen en las variables NEXT_PUBLIC_CONTACT_*.
const CONTACT = {
  email: process.env.NEXT_PUBLIC_CONTACT_EMAIL,
  phone: process.env.NEXT_PUBLIC_CONTACT_PHONE,
  address: process.env.NEXT_PUBLIC_CONTACT_ADDRESS,
};

function LogoSlot({ className }: { className?: string }) {
  return (
    <div
      className={cn(
        "flex h-12 items-center justify-center rounded-xl border border-dashed border-field bg-canvas px-3 text-center text-xs leading-4 text-ink-soft",
        className,
      )}
    >
      Espacio para logo
    </div>
  );
}

function ContactList() {
  return (
    <ul className="space-y-2 text-sm leading-5 text-on-dark">
      <li className="flex items-center gap-2">
        <Mail size={16} aria-hidden="true" />
        {CONTACT.email ? (
          <a className="underline" href={`mailto:${CONTACT.email}`}>
            {CONTACT.email}
          </a>
        ) : (
          "[Correo por definir]"
        )}
      </li>
      <li className="flex items-center gap-2">
        <Phone size={16} aria-hidden="true" />
        {CONTACT.phone ?? "[Teléfono por definir]"}
      </li>
      <li className="flex items-center gap-2">
        <MapPin size={16} aria-hidden="true" />
        {CONTACT.address ?? "[Dirección por definir]"}
      </li>
    </ul>
  );
}

function LegalLinks({ onOpen }: { onOpen: (doc: LegalDocument) => void }) {
  const link =
    "min-h-7 py-1 text-sm leading-5 text-white underline underline-offset-2 hover:text-on-dark focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-accent";
  return (
    <>
      <button type="button" className={link} onClick={() => onOpen("terms")}>
        Términos de uso
      </button>
      <button type="button" className={link} onClick={() => onOpen("privacy")}>
        Política de datos
      </button>
    </>
  );
}

function UcoLogo({ className }: { className?: string }) {
  return (
    <Image
      src="/brand/uco-vigilada.png"
      alt="Universidad Católica de Oriente, vigilada Mineducación"
      width={480}
      height={241}
      unoptimized
      className={cn("object-contain", className)}
    />
  );
}

/** Pie de página: logos institucionales, mensaje, contacto y documentos legales. */
export function SiteFooter() {
  const [legal, setLegal] = useState<LegalDocument | null>(null);
  const [open, setOpen] = useState(false);
  const year = new Date().getFullYear();

  return (
    <footer>
      {/* Escritorio */}
      <div className="hidden md:block">
        <div className="flex items-center gap-4 border-t border-line bg-surface px-8 py-3">
          <p className="w-[139px] shrink-0 pr-2 text-sm leading-5 text-ink-soft">
            Logos institucionales
          </p>
          <LogoSlot className="w-[132px]" />
          <LogoSlot className="w-[132px]" />
          <LogoSlot className="w-[132px]" />
          <LogoSlot className="w-[132px]" />
        </div>
        <div className="flex items-center gap-10 bg-brand-dark px-8 py-5">
          <div className="min-w-0 flex-1 space-y-2">
            <p className="text-lg font-bold leading-6 text-white">
              ORIENTA UCO: conectando el territorio, la ciencia y el conocimiento ambiental.
            </p>
            <div className="h-[3px] w-12 bg-accent" aria-hidden="true" />
            <p className="text-sm leading-5 text-on-dark">
              © {year} ORIENTA · Universidad Católica de Oriente
            </p>
          </div>
          <ContactList />
          <div className="flex flex-col items-start gap-1">
            <LegalLinks onOpen={setLegal} />
          </div>
          <UcoLogo className="h-16 w-auto shrink-0 rounded-[10px] bg-white" />
        </div>
      </div>

      {/* Celular: barra compacta que se despliega con «Contacto y políticas» */}
      <div className="bg-brand-dark md:hidden">
        <div className="flex items-center gap-3 px-4 py-1.5">
          <UcoLogo className="h-11 w-auto shrink-0 rounded-[10px] bg-white" />
          <button
            type="button"
            aria-expanded={open}
            aria-controls="footer-detalle"
            onClick={() => setOpen((value) => !value)}
            className="flex min-h-11 flex-1 items-center justify-end gap-2 rounded-xl py-2 pl-3 text-sm leading-5 text-white focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-accent"
          >
            Contacto y políticas
            <ChevronDown
              size={20}
              aria-hidden="true"
              className={cn("transition-transform", open && "rotate-180")}
            />
          </button>
        </div>
        {open && (
          <div id="footer-detalle" className="flex flex-col gap-3.5 px-4 pb-5 pt-2">
            <p className="text-sm leading-5 text-white">
              © {year} ORIENTA · Universidad Católica de Oriente
            </p>
            <ContactList />
            <div className="flex gap-5">
              <LegalLinks onOpen={setLegal} />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <LogoSlot />
              <LogoSlot />
              <LogoSlot />
              <LogoSlot />
            </div>
          </div>
        )}
      </div>

      <LegalDialog document={legal} onClose={() => setLegal(null)} />
    </footer>
  );
}
