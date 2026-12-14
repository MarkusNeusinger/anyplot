// anyplot.ai
// chernoff-basic: Chernoff Faces for Multivariate Data
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02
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

function ellipsePath(cx, cy, rx, ry) {
  return ["M", cx - rx, cy, "A", rx, ry, 0, 1, 0, cx + rx, cy, "A", rx, ry, 0, 1, 0, cx - rx, cy, "Z"];
}

function drawFace(renderer, cx, cy, size, d) {
  const faceRx = size * (0.32 + 0.14 * d[REVENUE]);
  const faceRy = size * (0.36 + 0.14 * d[SHARE]);
  const eyeR = size * (0.035 + 0.045 * d[SATISFACTION]);
  const eyeDx = faceRx * (0.34 + 0.16 * d[ENGAGEMENT]);
  const eyeDy = -faceRy * 0.12;
  const browSlant = (d[DEBT] - 0.5) * faceRx * 0.5;
  const noseLen = size * (0.06 + 0.14 * d[INNOVATION]);
  const mouthCurve = (d[MARGIN] - 0.5) * size * 0.36;
  const mouthHalfW = faceRx * (0.38 + 0.22 * d[EFFICIENCY]);
  const color = sectorColor[d[SECTOR]];
  const g = renderer.g().add();

  renderer
    .path(ellipsePath(cx, cy, faceRx, faceRy))
    .attr({ fill: t.elevatedBg, stroke: color, "stroke-width": 3 })
    .add(g);

  [-1, 1].forEach((side) => {
    renderer.circle(cx + side * eyeDx, cy + eyeDy, eyeR).attr({ fill: t.ink }).add(g);
  });

  [-1, 1].forEach((side) => {
    const bx = cx + side * eyeDx;
    const by = cy + eyeDy - eyeR * 2.2;
    const slant = side * browSlant * 0.3;
    renderer
      .path(["M", bx - eyeR * 1.3, by + slant, "L", bx + eyeR * 1.3, by - slant])
      .attr({ stroke: t.ink, "stroke-width": 3, "stroke-linecap": "round" })
      .add(g);
  });

  renderer
    .path(["M", cx, cy - faceRy * 0.05, "L", cx - noseLen * 0.3, cy + noseLen, "L", cx + noseLen * 0.3, cy + noseLen])
    .attr({ stroke: t.ink, "stroke-width": 3.5, fill: "none", "stroke-linejoin": "round", "stroke-linecap": "round" })
    .add(g);

  // The control point sits below the mouth ends for a high margin: a smile
  const mouthY = cy + faceRy * 0.55;
  renderer
    .path(["M", cx - mouthHalfW, mouthY, "Q", cx, mouthY + mouthCurve, cx + mouthHalfW, mouthY])
    .attr({ stroke: t.ink, "stroke-width": 3.5, fill: "none", "stroke-linecap": "round" })
    .add(g);

  renderer
    .text(d[COMPANY], cx, cy + faceRy + 32)
    .attr({ align: "center" })
    .css({ color: t.inkSoft, fontSize: "14px" })
    .add(g);
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load: function () {
        const renderer = this.renderer;
        const cols = 3;
        const rows = Math.ceil(data.length / cols);
        const areaTop = 130;
        const bottomArea = 170;
        const cellW = this.chartWidth / cols;
        const cellH = (this.chartHeight - areaTop - bottomArea) / rows;
        const faceSize = Math.min(cellW, cellH) * 0.72;

        data.forEach((d, i) => {
          const cx = cellW * ((i % cols) + 0.5);
          const cy = areaTop + cellH * (Math.floor(i / cols) + 0.5);
          drawFace(renderer, cx, cy, faceSize, d);
        });

        // Key: which column drives which facial feature, in two rows of four
        const keyY = this.chartHeight - bottomArea + 40;
        const half = Math.ceil(featureKey.length / 2);
        [featureKey.slice(0, half), featureKey.slice(half)].forEach((line, r) => {
          renderer
            .text(line.map(([col, feature]) => `${feature}: ${col}`).join("   ·   "), this.chartWidth / 2, keyY + r * 24)
            .attr({ align: "center" })
            .css({ color: t.inkSoft, fontSize: "14px" })
            .add();
        });

        // Legend: sector colors
        const legendY = this.chartHeight - 40;
        let lx = this.chartWidth / 2 - (sectors.length * 140) / 2;
        sectors.forEach((s) => {
          renderer.circle(lx + 8, legendY, 8).attr({ fill: sectorColor[s] }).add();
          renderer.text(s, lx + 24, legendY + 5).css({ color: t.inkSoft, fontSize: "14px" }).add();
          lx += 140;
        });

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
    y: 55,
  },
  credits: { enabled: false },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});
