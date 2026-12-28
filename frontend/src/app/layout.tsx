import type { Metadata } from "next";
import { Arimo } from "next/font/google";
import "./globals.css";
import { MainLayout } from "@/app/layout/MainLayout";

// Arimo es el sustituto web provisional de Nimbus Sans que define el diseño.
const arimo = Arimo({ subsets: ["latin"], weight: ["400", "700"], variable: "--font-arimo" });

export const metadata: Metadata = {
  title: "ORIENTA",
  description: "Interfaz institucional para la consulta y visualización de datos ambientales",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="es">
      <body className={`${arimo.variable} ${arimo.className}`}>
        <MainLayout>{children}</MainLayout>
      </body>
    </html>
  );
}
