/** Estilo único de las gráficas: paleta, colores de ejes, rejilla y zona horaria. Sin importar ECharts. */

/** Paleta de series; la serie número N usa el color N (se reinicia al pasar de 8). */
export const COLORS = [
  "#008b50",
  "#2563eb",
  "#d97706",
  "#7c3aed",
  "#dc2626",
  "#0e7490",
  "#6b7a1f",
  "#a8326b",
];

export const AXIS_TEXT = "#3d4a43";
export const GRID_LINE = "#e3e9e6";
export const TOOLTIP_BORDER = "#d5ded9";

/** Las horas se muestran en la zona de la plataforma, no en la del navegador. */
export const TIME_ZONE = "America/Bogota";

export function seriesColor(index: number, explicit?: string): string {
  return explicit ?? COLORS[index % COLORS.length];
}
