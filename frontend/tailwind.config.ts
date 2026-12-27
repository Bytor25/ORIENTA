import type { Config } from "tailwindcss";

// Estilos del mockup aprobado en Figma (hoja «Color y tipografía»). Los valores están escritos
// tal cual en el diseño: no hay variables de Figma de las que leerlos.
export default {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        // Marca
        brand: { dark: "#024426", DEFAULT: "#008b50", pressed: "#01321c" },
        // Solo como acento: nunca texto sobre fondo claro.
        accent: "#ffca00",
        ink: { DEFAULT: "#1a1a1a", soft: "#3d4a43" },
        "on-dark": "#c9ddd2",
        cream: "#f9ead4",
        // Neutros de interfaz (derivados propuestos en el diseño)
        surface: "#ffffff",
        canvas: "#f4f7f5",
        tint: "#e6f1eb",
        line: "#d5ded9",
        field: "#75857c",
        disabled: { DEFAULT: "#e3e9e6", ink: "#56635c" },
        // Estados: siempre se muestran con ícono y texto además del color.
        status: {
          ok: "#10b981",
          info: "#2563eb",
          warn: "#d97706",
          crit: "#dc2626",
          nodata: "#9ca3af",
          inactive: "#6b7280",
          hidden: "#cccccc",
          pending: "#7c3aed",
          off: "#4b5563",
        },
      },
      fontFamily: {
        sans: ["var(--font-arimo)", "Arial", "system-ui", "sans-serif"],
      },
      // El diseño usa radio de 10 px en tarjetas, campos y botones.
      borderRadius: { xl: "10px", "2xl": "10px", "3xl": "10px" },
      // Sin sombra dentro de la página.
      boxShadow: { card: "none" },
    },
  },
  plugins: [],
} satisfies Config;
