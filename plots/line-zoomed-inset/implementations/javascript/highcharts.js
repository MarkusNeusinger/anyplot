// anyplot.ai
// line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F"; // Imprint muted anchor: frame, connectors, inset border

// Constants
const WINDOW_SHARE = 0.14; // the window covers this last share of the x range
const INSET = { left: 0.05, top: 0.07, width: 0.4, height: 0.38 }; // inset box, as fractions of the plot area
const INSET_GAP = 0.08; // free room between the inset and the lines below it, as a share of the y range
// a round 1-2-5 step close to span / 4
const niceStep = (span) => {
  const raw = span / 4;
  const mag = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= raw);
};

// Columns: set these to your data's column names
const DAY = "Days after flowering"; // role: x
const KERNEL_WEIGHT = "Kernel dry weight (mg)"; // role: y
const VARIETY = "Wheat variety"; // role: series

// Data: replace this block with your own records, one object per row
let seed = 20261224;
const lcg = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
};
const varieties = [
  { name: "Halden", wMax: 45.1, rate: 0.26, mid: 21 },
  { name: "Torvik", wMax: 45.5, rate: 0.22, mid: 23 },
  { name: "Mirabel", wMax: 46.0, rate: 0.15, mid: 26 },
];
const data = varieties.flatMap((v) =>
  Array.from({ length: 301 }, (_, i) => {
    const day = i * 0.2;
    const noise = (lcg() + lcg() + lcg() - 1.5) * 0.06;
    return {
      [DAY]: Math.round(day * 10) / 10,
      [KERNEL_WEIGHT]: Math.round((v.wMax / (1 + Math.exp(-v.rate * (day - v.mid))) + noise) * 1000) / 1000,
      [VARIETY]: v.name,
    };
  }),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DAY] != null && d[KERNEL_WEIGHT] != null);
const groups = [...new Set(data.map((d) => d[VARIETY]))];
const xs = rows.map((d) => d[DAY]);
const ys = rows.map((d) => d[KERNEL_WEIGHT]);
const [xLo, xHi] = [Math.min(...xs), Math.max(...xs)];
const [yLo, yHi] = [Math.min(...ys), Math.max(...ys)];

// The magnified window: its four sides, derived from the last share of the x range
const xStep = niceStep(WINDOW_SHARE * (xHi - xLo));
const winX0 = Math.floor((xHi - WINDOW_SHARE * (xHi - xLo)) / xStep) * xStep;
const winX1 = xHi;
const inWindow = ys.filter((_, i) => xs[i] >= winX0);
const [wLo, wHi] = [Math.min(...inWindow), Math.max(...inWindow)];
const yStep = niceStep((wHi - wLo) * 1.3);
const winY0 = Math.floor((wLo - 0.15 * (wHi - wLo)) / yStep) * yStep;
const winY1 = Math.ceil((wHi + 0.15 * (wHi - wLo)) / yStep) * yStep;

// Main axis range: a margin beyond the data, and enough room on top for the inset to clear every line
const xMin = xLo;
const xMax = xHi + 0.03 * (xHi - xLo);
const yMin = yLo - 0.03 * (yHi - yLo);
const insetX1 = xMin + (INSET.left + INSET.width) * (xMax - xMin);
// the inset clears the lines below it and the frame, so the lower connector runs down to the frame
const underInset = Math.max(winY1, ...ys.filter((_, i) => xs[i] <= insetX1));
const insetBottomShare = INSET.top + INSET.height;
const yMax = Math.max(
  yHi + 0.05 * (yHi - yLo),
  yMin + (underInset - yMin) / (1 - insetBottomShare - INSET_GAP),
);

// The inset box in main-axis units, for its background, its border and the connectors
const box = {
  x0: xMin + INSET.left * (xMax - xMin),
  x1: insetX1,
  y1: yMax - INSET.top * (yMax - yMin),
  y0: yMax - insetBottomShare * (yMax - yMin),
};
const pct = (v) => `${v * 100}%`;
const lineOf = (name) =>
  rows.filter((d) => d[VARIETY] === name).sort((a, b) => a[DAY] - b[DAY]).map((d) => [d[DAY], d[KERNEL_WEIGHT]]);
const guide = { type: "line", color: MUTED, enableMouseTracking: false, showInLegend: false, marker: { enabled: false },
                states: { inactive: { opacity: 1 } }, zIndex: 6 };
const axisLabels = (size) => ({ style: { color: t.inkSoft, fontSize: size } });
const title = "Wheat Grain Fill · line-zoomed-inset · javascript · highcharts · anyplot.ai";

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" },
           spacing: [24, 36, 20, 20] },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: title, style: { color: t.ink, fontSize: `${Math.round(22 * Math.min(1, 67 / title.length))}px`,
                                 fontWeight: "600" } },
  tooltip: { valueDecimals: 2 },
  xAxis: [
    { min: xMin, max: xMax, startOnTick: false, endOnTick: false, lineColor: t.inkSoft, tickColor: t.inkSoft,
      title: { text: DAY, style: { color: t.inkSoft, fontSize: "16px" } }, labels: axisLabels("14px") },
    { left: pct(INSET.left), width: pct(INSET.width), top: pct(INSET.top), height: pct(INSET.height), min: winX0, max: winX1, startOnTick: false, endOnTick: false,
      tickInterval: xStep, lineWidth: 0, tickLength: 0, offset: 0, title: { text: null },
      opposite: true, labels: { ...axisLabels("13px"), y: 6, reserveSpace: false } }, // on top: the lower connector leaves the bottom
  ],
  yAxis: [
    { min: yMin, max: yMax, startOnTick: false, endOnTick: false, gridLineColor: t.grid, lineWidth: 0,
      title: { text: KERNEL_WEIGHT, style: { color: t.inkSoft, fontSize: "16px" } }, labels: axisLabels("14px") },
    { left: pct(INSET.left), width: pct(INSET.width), top: pct(INSET.top), height: pct(INSET.height),
      min: winY0, max: winY1, startOnTick: false, endOnTick: false, tickInterval: yStep, gridLineColor: t.grid, gridZIndex: 3.5,
      lineWidth: 0, offset: 0, title: { text: null },
      labels: { ...axisLabels("13px"), format: `{value:.${Math.max(0, -Math.floor(Math.log10(yStep)))}f}` } },
  ],
  legend: { title: { text: VARIETY, style: { color: t.ink, fontSize: "14px", fontWeight: "600" } },
            enabled: groups.length > 1, layout: "vertical", align: "right", verticalAlign: "bottom",
            floating: true, x: -24, y: -80, itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "400" },
            itemHoverStyle: { color: t.ink }, symbolWidth: 28 },
  plotOptions: { series: { animation: false, lineWidth: 2.5, marker: { enabled: false },
                           states: { hover: { lineWidthPlus: 0 } } } },
  series: [
    ...groups.map((name, i) => ({ type: "line", name, id: name, color: t.palette[i], data: lineOf(name), zIndex: 2 })),
    // Inset: an opaque elevated background, then the same rows on the inset axes, clipped at its border
    { type: "area", data: [[box.x0, box.y1], [box.x1, box.y1]], threshold: box.y0, fillColor: t.elevatedBg,
      fillOpacity: 1, lineWidth: 0, enableMouseTracking: false, showInLegend: false, zIndex: 3 },
    ...groups.map((name, i) => ({ type: "line", name, linkedTo: name, color: t.palette[i], data: lineOf(name),
                                  xAxis: 1, yAxis: 1, zIndex: 4 })),
    // Frame around the window, the inset border and the two connectors, all in the muted anchor
    { ...guide, lineWidth: 1.6, data: [[winX0, winY0], [winX1, winY0], [winX1, winY1], [winX0, winY1], [winX0, winY0]] },
    { ...guide, lineWidth: 1.6,
      data: [[box.x0, box.y0], [box.x1, box.y0], [box.x1, box.y1], [box.x0, box.y1], [box.x0, box.y0]] },
    { ...guide, lineWidth: 1.1, data: [[box.x1, box.y1], [winX1, winY1]] },
    { ...guide, lineWidth: 1.1, data: [[box.x0, box.y0], [winX0, winY0]] },
  ],
});
