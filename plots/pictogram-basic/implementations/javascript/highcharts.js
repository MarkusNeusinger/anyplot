// anyplot.ai
// pictogram-basic: Pictogram Chart (Isotype Visualization)
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-20

const t = window.ANYPLOT_TOKENS;

// Constants
const UNIT = 5; // thousand tons represented by one icon
const RADIUS = 24; // icon radius in CSS px

// Columns: set these to your data's column names
const FRUIT = "Fruit"; // role: category
const PRODUCTION = "Production (thousand tons)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [FRUIT]: "Apples", [PRODUCTION]: 47 },
  { [FRUIT]: "Bananas", [PRODUCTION]: 38 },
  { [FRUIT]: "Oranges", [PRODUCTION]: 29 },
  { [FRUIT]: "Grapes", [PRODUCTION]: 21 },
  { [FRUIT]: "Strawberries", [PRODUCTION]: 14 },
];

// Plot: reads only data and the constants above
// A circle cut at a fraction of its width, so a remainder reads as part of an icon.
const symbols = Highcharts.SVGRenderer.prototype.symbols;
const cutSymbol = (fraction) => (x, y, w, h) => {
  const r = w / 2;
  const cy = y + h / 2;
  const cutX = x + fraction * w;
  const half = Math.sqrt(Math.max(r * r - (cutX - (x + r)) ** 2, 0));
  return ["M", cutX, cy - half, "A", r, r, 0, fraction > 0.5 ? 1 : 0, 0, cutX, cy + half, "Z"];
};

const points = data.flatMap((d, row) => {
  const icons = d[PRODUCTION] / UNIT;
  const full = Math.floor(icons + 1e-9);
  const fraction = icons - full;
  const whole = Array.from({ length: full }, (_, x) => ({ x, y: row }));
  if (fraction < 0.02) return whole;
  const name = `cut-${row}`;
  symbols[name] = cutSymbol(fraction);
  return [...whole, { x: full, y: row, marker: { symbol: name } }];
});
const maxIcons = Math.max(...data.map((d) => Math.ceil(d[PRODUCTION] / UNIT - 1e-9)));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacingBottom: 24,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "pictogram-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    min: -0.6,
    max: maxIcons - 0.4,
    gridLineWidth: 0,
    lineWidth: 0,
    tickLength: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  yAxis: {
    categories: data.map((d) => `${d[FRUIT]} — ${d[PRODUCTION]}k t`),
    reversed: true,
    min: -0.5,
    max: data.length - 0.5,
    tickPositions: data.map((_, i) => i),
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    lineWidth: 0,
    tickLength: 0,
    title: { text: null },
    labels: { style: { color: t.inkSoft, fontSize: "18px" } },
  },
  legend: {
    enabled: true,
    align: "left",
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "16px", fontWeight: "normal" },
    itemHoverStyle: { color: t.inkSoft },
    symbolRadius: RADIUS / 2,
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
    scatter: {
      marker: { enabled: true, symbol: "circle", radius: RADIUS, lineWidth: 0 },
    },
  },
  series: [
    {
      name: `1 icon = ${UNIT},000 tons of annual production`,
      color: t.palette[0],
      data: points,
    },
  ],
});
