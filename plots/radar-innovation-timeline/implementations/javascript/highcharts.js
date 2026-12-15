// anyplot.ai
// radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
// Time horizon rings, innermost (near-term) to outermost (long-term).
const RINGS = ["Now", "Next 6 Months", "1-2 Years", "3+ Years"];
const SYMBOLS = ["circle", "diamond", "triangle", "square"];

// Columns: set these to your data's column names
const NAME = "Innovation"; // role: name
const RING = "Time horizon"; // role: ring
const SECTOR = "Sector"; // role: sector

// Data: replace this block with your own records, one object per row
const data = [
  { [NAME]: "Generative Search", [SECTOR]: "AI & ML", [RING]: "Now" },
  { [NAME]: "Multimodal Assistants", [SECTOR]: "AI & ML", [RING]: "Now" },
  { [NAME]: "On-device LLMs", [SECTOR]: "AI & ML", [RING]: "Next 6 Months" },
  { [NAME]: "Agentic Workflows", [SECTOR]: "AI & ML", [RING]: "Next 6 Months" },
  { [NAME]: "Neuromorphic Chips", [SECTOR]: "AI & ML", [RING]: "3+ Years" },
  { [NAME]: "Serverless GPU Pools", [SECTOR]: "Cloud Infrastructure", [RING]: "Now" },
  { [NAME]: "Edge Caching Mesh", [SECTOR]: "Cloud Infrastructure", [RING]: "Next 6 Months" },
  { [NAME]: "Confidential Computing", [SECTOR]: "Cloud Infrastructure", [RING]: "Next 6 Months" },
  { [NAME]: "WASM Microservices", [SECTOR]: "Cloud Infrastructure", [RING]: "1-2 Years" },
  { [NAME]: "Quantum Cloud APIs", [SECTOR]: "Cloud Infrastructure", [RING]: "3+ Years" },
  { [NAME]: "Passwordless Auth", [SECTOR]: "Cybersecurity", [RING]: "Now" },
  { [NAME]: "Zero Trust Mesh", [SECTOR]: "Cybersecurity", [RING]: "Now" },
  { [NAME]: "AI Threat Hunting", [SECTOR]: "Cybersecurity", [RING]: "Next 6 Months" },
  { [NAME]: "Post-Quantum Crypto", [SECTOR]: "Cybersecurity", [RING]: "3+ Years" },
  { [NAME]: "Homomorphic Encryption", [SECTOR]: "Cybersecurity", [RING]: "1-2 Years" },
  { [NAME]: "Green Data Centers", [SECTOR]: "Sustainability", [RING]: "Next 6 Months" },
  { [NAME]: "Circular Hardware", [SECTOR]: "Sustainability", [RING]: "1-2 Years" },
  { [NAME]: "Direct Air Capture Tech", [SECTOR]: "Sustainability", [RING]: "1-2 Years" },
  { [NAME]: "Fusion Power Grids", [SECTOR]: "Sustainability", [RING]: "3+ Years" },
  { [NAME]: "Carbon-aware Compute", [SECTOR]: "Sustainability", [RING]: "Now" },
];

// Plot: reads only data and the constants above
// Thematic sectors, in order of appearance, placed clockwise from the top gap.
const SECTORS = [...new Set(data.map((d) => d[SECTOR]))];

// --- Polar layout (three-quarter circle; the open top quarter holds the ring labels)
const GAP_DEG = 90;
const SECTOR_SPAN_DEG = (360 - GAP_DEG) / SECTORS.length;
const SECTOR_START_DEG = GAP_DEG / 2; // first sector begins just right of 12 o'clock
const RING_BOUNDS = [0, ...RINGS.map((_, i) => ((i + 1) * 0.96) / RINGS.length)]; // normalized radius per ring boundary
const MAX_R = RING_BOUNDS[RING_BOUNDS.length - 1];
const DEG2RAD = Math.PI / 180;

// angle 0 = 12 o'clock, increases clockwise (matches Highcharts pie/arc convention)
function toXY(radius, angleDeg) {
  const a = angleDeg * DEG2RAD;
  return [radius * Math.sin(a), radius * Math.cos(a)];
}

// Spread items evenly across their sector's angular span (8% inset each side)
// so consecutive items never share an angle, independent of ring assignment.
const seriesData = SECTORS.map((sectorName, sectorIndex) => {
  const items = data.filter((d) => d[SECTOR] === sectorName);
  const inset = SECTOR_SPAN_DEG * 0.08;
  const usableSpan = SECTOR_SPAN_DEG - 2 * inset;
  const sectorStart = SECTOR_START_DEG + sectorIndex * SECTOR_SPAN_DEG;
  const points = items.map((item, i) => {
    const angleDeg = sectorStart + inset + ((i + 0.5) / items.length) * usableSpan;
    const ring = RINGS.indexOf(item[RING]);
    // Vary the depth inside the ring cell so neighbours at close angles separate.
    const ringWidth = RING_BOUNDS[ring + 1] - RING_BOUNDS[ring];
    const ringMid = (RING_BOUNDS[ring] + RING_BOUNDS[ring + 1]) / 2 + ((i + ring) % 2 ? -0.3 : 0.3) * ringWidth;
    const [x, y] = toXY(ringMid, angleDeg);
    return {
      x,
      y,
      name: item[NAME],
      ring: item[RING],
      sector: sectorName,
      // Name sits right beside its own marker, on the side facing away from the centre line.
      dataLabels: { align: x >= 0 ? "left" : "right", verticalAlign: "middle", x: x >= 0 ? 6 : -6, y: 0 },
    };
  });
  return {
    name: sectorName,
    color: t.palette[sectorIndex],
    marker: { symbol: SYMBOLS[sectorIndex % SYMBOLS.length] },
    data: points,
  };
});

// --- Chart -------------------------------------------------------------------
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "radar-innovation-timeline · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: { min: -1.18, max: 1.18, visible: false },
  yAxis: { min: -1.18, max: 1.18, visible: false, title: { text: null } },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "",
    pointFormat: "<b>{point.name}</b><br/>{point.sector} · {point.ring}",
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { radius: 9, lineColor: t.pageBg, lineWidth: 1.5 },
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        style: {
          color: t.inkSoft,
          fontSize: "13px",
          fontWeight: "normal",
          textOutline: "none",
        },
        formatter() {
          return this.point.name;
        },
      },
    },
  },
  series: seriesData.map((s) => ({ type: "scatter", ...s })),
});

// --- Radar chrome -------------------------------------------------------------
// The core bundle has no polar support (highcharts-more is not loaded), so the
// ring bands, boundaries, spokes and labels are drawn with the SVG renderer and
// kept in lockstep with the scatter series through the axes' pixel conversion.
const renderer = chart.renderer;
const cx = chart.xAxis[0].toPixels(0);
const cy = chart.yAxis[0].toPixels(0);
const pxPerUnitX = chart.xAxis[0].toPixels(1) - cx;
const pxPerUnitY = cy - chart.yAxis[0].toPixels(1);

function toPx(x, y) {
  return [cx + x * pxPerUnitX, cy - y * pxPerUnitY];
}

// renderer.arc() only draws true circles and x/y pixel scales may differ, so
// rings are polygons sampled every 3° through toPx().
function arcPoints(radius, fromDeg, toDeg) {
  const steps = Math.ceil((toDeg - fromDeg) / 3);
  return Array.from({ length: steps + 1 }, (_, s) => toPx(...toXY(radius, fromDeg + ((toDeg - fromDeg) * s) / steps)));
}

function pathFromPoints(pts, closed) {
  const cmds = pts.flatMap(([x, y], i) => [i === 0 ? "M" : "L", x, y]);
  return closed ? [...cmds, "Z"] : cmds;
}

const ringStart = SECTOR_START_DEG;
const ringEnd = SECTOR_START_DEG + (360 - GAP_DEG);
const chrome = renderer.g("radar-chrome").attr({ zIndex: 1 }).add();

// Alternating ring bands: only every other ring gets the elevated tone.
RING_BOUNDS.slice(0, -1).forEach((inner, i) => {
  if (i % 2 !== 0) return;
  const outline = [
    ...arcPoints(RING_BOUNDS[i + 1], ringStart, ringEnd),
    ...arcPoints(inner, ringStart, ringEnd).reverse(),
  ];
  renderer.path(pathFromPoints(outline, true)).attr({ fill: t.elevatedBg }).add(chrome);
});

// Ring boundary lines.
RING_BOUNDS.slice(1).forEach((radius) => {
  renderer
    .path(pathFromPoints(arcPoints(radius, ringStart, ringEnd), false))
    .attr({ stroke: t.grid, "stroke-width": 1.5, fill: "none" })
    .add(chrome);
});

// Sector divider spokes.
for (let i = 0; i <= SECTORS.length; i++) {
  const [px, py] = toPx(...toXY(MAX_R, SECTOR_START_DEG + i * SECTOR_SPAN_DEG));
  renderer.path(["M", cx, cy, "L", px, py]).attr({ stroke: t.grid, "stroke-width": 1.5 }).add(chrome);
}

// Sector headers along the outer edge.
SECTORS.forEach((name, i) => {
  const [x, y] = toXY(MAX_R + 0.05, SECTOR_START_DEG + (i + 0.5) * SECTOR_SPAN_DEG);
  const [px, py] = toPx(x, y);
  const anchor = x > 0.15 ? "start" : x < -0.15 ? "end" : "middle";
  renderer
    .text(name, px, py + 5)
    .attr({ align: anchor === "start" ? "left" : anchor === "end" ? "right" : "center", "text-anchor": anchor })
    .css({ color: t.ink, fontSize: "15px", fontWeight: "600" })
    .add(chrome);
});

// Ring labels stacked in the open top quarter (angle 0).
RINGS.forEach((label, i) => {
  const [, py] = toPx(0, (RING_BOUNDS[i] + RING_BOUNDS[i + 1]) / 2);
  renderer
    .text(label, cx, py + 4)
    .attr({ align: "center", "text-anchor": "middle" })
    .css({ color: t.inkSoft, fontSize: "13px" })
    .add(chrome);
});
