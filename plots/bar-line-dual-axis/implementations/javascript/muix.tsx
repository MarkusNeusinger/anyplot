// anyplot.ai
// bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { ChartsAxisHighlight } from "@mui/x-charts/ChartsAxisHighlight";
import { BarPlot } from "@mui/x-charts/BarChart";
import { LinePlot, MarkPlot } from "@mui/x-charts/LineChart";

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: period
const NET_SALES = "Net sales (thousand EUR)"; // role: bar_value
const CONVERSION = "Shopper conversion rate (%)"; // role: line_value

// Data: replace this block with your own records, one object per row
const data = [
  { [MONTH]: "2025-01", [NET_SALES]: 612, [CONVERSION]: 21.4 },
  { [MONTH]: "2025-02", [NET_SALES]: 574, [CONVERSION]: 20.8 },
  { [MONTH]: "2025-03", [NET_SALES]: 648, [CONVERSION]: 22.1 },
  { [MONTH]: "2025-04", [NET_SALES]: 671, [CONVERSION]: 22.9 },
  { [MONTH]: "2025-05", [NET_SALES]: 705, [CONVERSION]: 23.6 },
  { [MONTH]: "2025-06", [NET_SALES]: 689, [CONVERSION]: 22.7 },
  { [MONTH]: "2025-07", [NET_SALES]: 733, [CONVERSION]: 21.9 },
  { [MONTH]: "2025-08", [NET_SALES]: 718, [CONVERSION]: 21.2 },
  { [MONTH]: "2025-09", [NET_SALES]: 662, [CONVERSION]: 22.4 },
  { [MONTH]: "2025-10", [NET_SALES]: 694, [CONVERSION]: 23.8 },
  { [MONTH]: "2025-11", [NET_SALES]: 842, [CONVERSION]: 26.3 },
  { [MONTH]: "2025-12", [NET_SALES]: 1016, [CONVERSION]: 28.5 },
];

// Plot: reads only data and the constants above
const periods = data.map((d) => d[MONTH]);
const BAR_COLOR = t.palette[0];
const LINE_COLOR = t.palette[1];
const TITLE = "bar-line-dual-axis · javascript · muix · anyplot.ai";
const TITLE_H = 64;
const FONT =
  '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const chartH = height - TITLE_H - 44; // room below the title for the HTML legend

  return (
    <div
      style={{
        width,
        height,
        background: t.pageBg,
        display: "flex",
        flexDirection: "column",
        fontFamily: FONT,
      }}
    >
      <div
        style={{
          height: TITLE_H,
          display: "flex",
          alignItems: "flex-end",
          justifyContent: "center",
          fontSize: 22,
          fontWeight: 600,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <ChartsDataProvider
        width={width}
        height={chartH}
        margin={{ top: 16, right: 32, bottom: 12, left: 32 }}
        skipAnimation
        series={[
          {
            type: "bar",
            id: "bars",
            yAxisId: "left",
            label: NET_SALES,
            color: BAR_COLOR,
            data: data.map((d) => d[NET_SALES]),
          },
          {
            type: "line",
            id: "line",
            yAxisId: "right",
            label: CONVERSION,
            color: LINE_COLOR,
            data: data.map((d) => d[CONVERSION]),
            showMark: true,
            shape: "circle",
            curve: "linear",
            connectNulls: false,
          },
        ]}
        xAxis={[
          {
            id: "x",
            scaleType: "band",
            data: periods,
            categoryGapRatio: 0.32,
            label: MONTH,
            height: 64,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            id: "left",
            position: "left",
            min: 0,
            label: NET_SALES,
            width: 92,
            labelStyle: { fontSize: 16, fill: BAR_COLOR, fontWeight: 600 },
            tickLabelStyle: { fontSize: 14, fill: BAR_COLOR },
          },
          {
            id: "right",
            position: "right",
            domainLimit: "nice",
            tickNumber: 8,
            label: CONVERSION,
            width: 92,
            valueFormatter: (v: number | null) => (v == null ? "" : `${v}%`),
            labelStyle: { fontSize: 16, fill: LINE_COLOR, fontWeight: 600 },
            tickLabelStyle: { fontSize: 14, fill: LINE_COLOR },
          },
        ]}
      >
        <ChartsWrapper
          legendPosition={{ vertical: "top", horizontal: "center" }}
          legendDirection="horizontal"
        >
          <ChartsLegend sx={{ fontSize: 15, color: t.inkSoft }} />
          <ChartsSurface
            sx={{
              "& .MuiChartsAxis-line": { stroke: t.inkSoft },
              "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
              "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
              "& .MuiLineChart-line": { strokeWidth: 3.5 },
              "& .MuiLineChart-mark": { strokeWidth: 2.5, fill: t.pageBg },
            }}
          >
            <ChartsGrid horizontal />
            <BarPlot borderRadius={3} />
            <ChartsAxisHighlight x="band" />
            <LinePlot />
            <MarkPlot />
            <ChartsXAxis axisId="x" />
            <ChartsYAxis axisId="left" />
            <ChartsYAxis axisId="right" />
          </ChartsSurface>
          <ChartsTooltip trigger="axis" />
        </ChartsWrapper>
      </ChartsDataProvider>
    </div>
  );
}
