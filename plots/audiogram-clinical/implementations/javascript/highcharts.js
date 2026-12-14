// anyplot.ai
// audiogram-clinical: Clinical Audiogram
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Semantic color exception: clinical convention — red = right ear, blue = left ear (Imprint palette)
const RIGHT_COLOR = "#AE3030"; // Imprint slot 5 (matte red)
const LEFT_COLOR = "#4467A3"; // Imprint slot 3 (blue)

// Custom X-shaped marker symbol for the left ear (two diagonal strokes)
Highcharts.SVGRenderer.prototype.symbols.xcross = function (x, y, w, h) {
  return ["M", x, y, "L", x + w, y + h, "M", x + w, y, "L", x, y + h];
};

// Constants: the audiogram's standard hearing-level range and severity bands (dB HL)
const HL_MIN = -10;
const HL_MAX = 120;
const BANDS = [
  { name: "Normal", from: HL_MIN, to: 25, rgb: "0,158,115", extra: 0 },
  { name: "Mild", from: 25, to: 40, rgb: "221,204,119", extra: 0.03 },
  { name: "Moderate", from: 40, to: 55, rgb: "189,130,51", extra: 0.04 },
  { name: "Mod. Severe", from: 55, to: 70, rgb: "189,130,51", extra: 0.08 },
  { name: "Severe", from: 70, to: 90, rgb: "174,48,48", extra: 0.09 },
  { name: "Profound", from: 90, to: HL_MAX, rgb: "174,48,48", extra: 0.17 },
];

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency
const RIGHT = "Right Ear (O)"; // role: threshold_right
const LEFT = "Left Ear (X)"; // role: threshold_left
const LEVEL = "Hearing Level (dB HL)"; // role: extra

// Data: replace this block with your own records, one object per test frequency
// High-frequency sensorineural notch — typical noise-induced hearing loss pattern
const data = [
  { [FREQUENCY]: 125, [RIGHT]: 10, [LEFT]: 5 },
  { [FREQUENCY]: 250, [RIGHT]: 10, [LEFT]: 10 },
  { [FREQUENCY]: 500, [RIGHT]: 15, [LEFT]: 15 },
  { [FREQUENCY]: 1000, [RIGHT]: 20, [LEFT]: 25 },
  { [FREQUENCY]: 2000, [RIGHT]: 30, [LEFT]: 35 },
  { [FREQUENCY]: 4000, [RIGHT]: 65, [LEFT]: 70 },
  { [FREQUENCY]: 8000, [RIGHT]: 75, [LEFT]: 95 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[FREQUENCY] != null).sort((a, b) => a[FREQUENCY] - b[FREQUENCY]);
const frequencies = rows.map((d) => d[FREQUENCY]);
const earSeries = (name, key, color, symbol, dashStyle) => ({
  name,
  type: "line",
  data: rows.filter((d) => d[key] != null).map((d) => [d[FREQUENCY], d[key]]),
  color,
  dashStyle,
  lineWidth: 2,
  marker: {
    enabled: true,
    symbol,
    radius: 8,
    lineWidth: 2.5,
    lineColor: color,
    fillColor: "transparent",
  },
});

// Severity band fill — lighter on dark theme to avoid heavy banding on near-black bg
const a = t.theme === "dark" ? 0.07 : 0.09;
const bandStyle = { color: t.inkSoft, fontSize: "13px", fontStyle: "italic" };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [20, 20, 20, 20],
    plotBorderWidth: 0,
  },
  credits: { enabled: false },
  colors: t.palette,

  title: {
    text: "audiogram-clinical · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },

  xAxis: {
    type: "logarithmic",
    // Highcharts 13 keeps a logarithmic axis in log10 space: tickPositions take log10 values,
    // and the limits get a hair of slack so the first and last tick are not dropped by rounding.
    min: Math.min(...frequencies) * (1 - 1e-6),
    max: Math.max(...frequencies) * (1 + 1e-6),
    tickPositions: frequencies.map(Math.log10),
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    title: { text: FREQUENCY, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        const v = this.value;
        return v >= 1000 ? v / 1000 + "k" : String(v);
      },
    },
  },

  yAxis: {
    reversed: true,
    min: HL_MIN,
    max: HL_MAX,
    tickInterval: 10,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    title: { text: LEVEL, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value}" },
    plotBands: BANDS.map((b) => ({
      from: b.from,
      to: b.to,
      color: `rgba(${b.rgb},${a + b.extra})`,
      label: { text: b.name, align: "right", x: -8, y: 14, style: bandStyle },
    })),
  },

  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },

  tooltip: { enabled: false },

  plotOptions: { series: { animation: false } },

  series: [
    earSeries(RIGHT, RIGHT, RIGHT_COLOR, "circle", "Solid"),
    earSeries(LEFT, LEFT, LEFT_COLOR, "xcross", "Dash"),
  ],
});
