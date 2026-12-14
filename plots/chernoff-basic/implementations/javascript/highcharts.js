// anyplot.ai
// chernoff-basic: Chernoff Faces for Multivariate Data
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COMPANY = "Company"; // role: observation_id
const SECTOR = "Sector";
const VARIABLES = ["Revenue growth", "Market share", "Customer satisfaction", "Employee engagement", "Debt ratio", "Innovation index", "Profit margin", "Operating efficiency"]; // role: variable_
const [REVENUE, SHARE, SATISFACTION, ENGAGEMENT, DEBT, INNOVATION, MARGIN, EFFICIENCY] = VARIABLES;

// Data: eight financial-health metrics per company, each normalized to 0-1
const data = [
  { [COMPANY]: "Nova Systems", [SECTOR]: "Tech", [REVENUE]: 0.9, [SHARE]: 0.55, [MARGIN]: 0.78, [SATISFACTION]: 0.72, [DEBT]: 0.22, [INNOVATION]: 0.95, [ENGAGEMENT]: 0.8, [EFFICIENCY]: 0.7 },
  { [COMPANY]: "Pixel Forge", [SECTOR]: "Tech", [REVENUE]: 0.62, [SHARE]: 0.32, [MARGIN]: 0.48, [SATISFACTION]: 0.58, [DEBT]: 0.38, [INNOVATION]: 0.78, [ENGAGEMENT]: 0.6, [EFFICIENCY]: 0.55 },
  { [COMPANY]: "Quantum Byte", [SECTOR]: "Tech", [REVENUE]: 0.35, [SHARE]: 0.18, [MARGIN]: 0.22, [SATISFACTION]: 0.45, [DEBT]: 0.6, [INNOVATION]: 0.58, [ENGAGEMENT]: 0.4, [EFFICIENCY]: 0.35 },
  { [COMPANY]: "Urban Mart", [SECTOR]: "Retail", [REVENUE]: 0.5, [SHARE]: 0.72, [MARGIN]: 0.34, [SATISFACTION]: 0.75, [DEBT]: 0.48, [INNOVATION]: 0.28, [ENGAGEMENT]: 0.65, [EFFICIENCY]: 0.6 },
  { [COMPANY]: "Green Grocer", [SECTOR]: "Retail", [REVENUE]: 0.3, [SHARE]: 0.45, [MARGIN]: 0.18, [SATISFACTION]: 0.68, [DEBT]: 0.62, [INNOVATION]: 0.18, [ENGAGEMENT]: 0.5, [EFFICIENCY]: 0.4 },
  { [COMPANY]: "Trend Outlet", [SECTOR]: "Retail", [REVENUE]: 0.7, [SHARE]: 0.38, [MARGIN]: 0.52, [SATISFACTION]: 0.55, [DEBT]: 0.33, [INNOVATION]: 0.42, [ENGAGEMENT]: 0.58, [EFFICIENCY]: 0.62 },
  { [COMPANY]: "Harbor Capital", [SECTOR]: "Finance", [REVENUE]: 0.28, [SHARE]: 0.58, [MARGIN]: 0.85, [SATISFACTION]: 0.48, [DEBT]: 0.14, [INNOVATION]: 0.35, [ENGAGEMENT]: 0.7, [EFFICIENCY]: 0.8 },
  { [COMPANY]: "Anchor Trust", [SECTOR]: "Finance", [REVENUE]: 0.18, [SHARE]: 0.4, [MARGIN]: 0.63, [SATISFACTION]: 0.55, [DEBT]: 0.26, [INNOVATION]: 0.24, [ENGAGEMENT]: 0.55, [EFFICIENCY]: 0.68 },
  { [COMPANY]: "Ledger Union", [SECTOR]: "Finance", [REVENUE]: 0.48, [SHARE]: 0.25, [MARGIN]: 0.7, [SATISFACTION]: 0.4, [DEBT]: 0.42, [INNOVATION]: 0.46, [ENGAGEMENT]: 0.48, [EFFICIENCY]: 0.58 },
];

// Plot: reads only data and the constants above
const sectors = [...new Set(data.map((d) => d[SECTOR]))];
const sectorColor = Object.fromEntries(sectors.map((s, i) => [s, t.palette[i % t.palette.length]]));

// Facial feature each column drives, in key order
const featureKey = [
  [REVENUE, "face width"],
  [SHARE, "face height"],
  [SATISFACTION, "eye size"],
  [ENGAGEMENT, "eye spacing"],
  [DEBT, "eyebrow slant"],
  [INNOVATION, "nose length"],
  [MARGIN, "mouth curve"],
  [EFFICIENCY, "mouth width"],
];
const half = Math.ceil(featureKey.length / 2);
const keyLines = [featureKey.slice(0, half), featureKey.slice(half)].map((line) =>
  line.map(([col, feature]) => `${feature}: ${col}`).join("   ·   "),
);

// The plot area is a square of 3 x 3 unit cells (one face per cell), so faces stay undistorted
const COLS = 3;
const ROWS = Math.ceil(data.length / COLS);
const CANVAS = 1200;
const MARGIN_TOP = 110;
const MARGIN_BOTTOM = 150;
const plotPx = CANVAS - MARGIN_TOP - MARGIN_BOTTOM;
const pxPerUnit = plotPx / COLS;
const FACE = 0.72;

const ellipse = (cx, cy, rx, ry) =>
  Array.from({ length: 73 }, (_, k) => [cx + rx * Math.cos((k / 72) * 2 * Math.PI), cy + ry * Math.sin((k / 72) * 2 * Math.PI)]);

const outlines = Object.fromEntries(sectors.map((s) => [s, []]));
const eyes = [];
const brows = [];
const noses = [];
const mouths = [];
const labels = [];

data.forEach((d, i) => {
  const cx = (i % COLS) + 0.5;
  const cy = Math.floor(i / COLS) + 0.5;
  const faceRx = FACE * (0.32 + 0.14 * d[REVENUE]);
  const faceRy = FACE * (0.36 + 0.14 * d[SHARE]);
  const eyeR = FACE * (0.035 + 0.045 * d[SATISFACTION]);
  const eyeDx = faceRx * (0.34 + 0.16 * d[ENGAGEMENT]);
  const eyeY = cy - faceRy * 0.12;
  const browSlant = (d[DEBT] - 0.5) * faceRx * 0.5;
  const noseLen = FACE * (0.06 + 0.14 * d[INNOVATION]);
  const mouthCurve = (d[MARGIN] - 0.5) * FACE * 0.36;
  const mouthHalfW = faceRx * (0.38 + 0.22 * d[EFFICIENCY]);
  const mouthY = cy + faceRy * 0.55;

  outlines[d[SECTOR]].push(...ellipse(cx, cy, faceRx, faceRy), null);
  [-1, 1].forEach((side) => {
    eyes.push({ x: cx + side * eyeDx, y: eyeY, marker: { radius: eyeR * pxPerUnit } });
    const by = eyeY - eyeR * 2.2;
    const slant = side * browSlant * 0.3;
    brows.push([cx + side * eyeDx - eyeR * 1.3, by + slant], [cx + side * eyeDx + eyeR * 1.3, by - slant], null);
  });
  noses.push([cx, cy - faceRy * 0.05], [cx - noseLen * 0.3, cy + noseLen], [cx + noseLen * 0.3, cy + noseLen], null);
  // A quadratic curve whose control point sits below the mouth ends for a high margin: a smile
  mouths.push(
    ...Array.from({ length: 21 }, (_, k) => {
      const u = k / 20;
      return [cx - mouthHalfW + 2 * mouthHalfW * u, mouthY + 2 * u * (1 - u) * mouthCurve];
    }),
    null,
  );
  labels.push({ x: cx, y: cy + faceRy + 0.14, name: d[COMPANY] });
});

const inkLine = (name, points, width) => ({
  type: "line",
  name,
  data: points,
  color: t.ink,
  lineWidth: width,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
});

Highcharts.chart("container", {
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: MARGIN_TOP,
    marginBottom: MARGIN_BOTTOM,
    marginLeft: (CANVAS - plotPx) / 2,
    marginRight: (CANVAS - plotPx) / 2,
    events: {
      load: function () {
        window.__anyplotReady = true;
      },
    },
  },
  title: {
    text: "chernoff-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Company financial-health profiles — 8 metrics mapped to facial features, grouped by sector",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  caption: {
    text: keyLines.join("<br/>"),
    align: "center",
    verticalAlign: "bottom",
    y: -55,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  credits: { enabled: false },
  xAxis: { visible: false, min: 0, max: COLS, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: 0, max: ROWS, reversed: true, startOnTick: false, endOnTick: false },
  legend: {
    align: "center",
    verticalAlign: "bottom",
    y: 10,
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "400" },
    itemHoverStyle: { color: t.ink },
    symbolWidth: 22,
  },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false, turboThreshold: 0, states: { inactive: { enabled: false } } } },
  series: [
    ...sectors.map((s) => ({
      type: "line",
      name: s,
      data: outlines[s],
      color: sectorColor[s],
      lineWidth: 3,
      marker: { enabled: false },
      enableMouseTracking: false,
    })),
    {
      type: "scatter",
      name: "Eyes",
      data: eyes,
      color: t.ink,
      marker: { symbol: "circle", lineWidth: 0 },
      enableMouseTracking: false,
      showInLegend: false,
    },
    inkLine("Eyebrows", brows, 3),
    inkLine("Noses", noses, 3.5),
    inkLine("Mouths", mouths, 3.5),
    {
      type: "scatter",
      name: "Companies",
      data: labels,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" },
      },
    },
  ],
});
