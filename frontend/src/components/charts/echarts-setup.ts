/**
 * Único lugar que importa ECharts (junto con EChart.tsx, solo por tipos). Se registran solo los
 * módulos que usan las gráficas: así el paquete incluye únicamente lo necesario. Este módulo se
 * carga de forma diferida desde EChart.tsx, para que ECharts no cuente en el JS inicial de la página.
 */
import { BarChart, LineChart, ScatterChart } from "echarts/charts";
import {
  DataZoomComponent,
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent,
} from "echarts/components";
import { init, registerTheme, use as registerModules } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { AXIS_TEXT, COLORS, GRID_LINE, TOOLTIP_BORDER } from "@/components/charts/theme";

export const THEME_NAME = "orienta";

registerModules([
  BarChart,
  LineChart,
  ScatterChart,
  DataZoomComponent,
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent,
  CanvasRenderer,
]);

const axis = {
  axisLine: { show: false },
  axisTick: { show: false },
  axisLabel: { color: AXIS_TEXT, fontSize: 11 },
  splitLine: { show: false },
};

registerTheme(THEME_NAME, {
  color: COLORS,
  textStyle: { fontFamily: "inherit" },
  categoryAxis: axis,
  timeAxis: axis,
  valueAxis: {
    ...axis,
    splitLine: { show: true, lineStyle: { color: GRID_LINE, type: "dashed" } },
  },
  legend: { textStyle: { color: "#475569", fontSize: 12 }, itemWidth: 14, itemHeight: 8 },
  tooltip: {
    backgroundColor: "#ffffff",
    borderColor: TOOLTIP_BORDER,
    borderWidth: 1,
    padding: [8, 12],
    textStyle: { color: "#0f172a", fontSize: 12 },
    extraCssText: "border-radius:12px;box-shadow:0 8px 24px rgba(17,34,34,0.13);",
  },
});

export { init };
