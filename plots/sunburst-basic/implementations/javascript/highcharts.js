// anyplot.ai
// sunburst-basic: Basic Sunburst Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-07-26

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CATEGORY = "Category"; // role: level_1
const SERVICE = "Service"; // role: level_2
const ENVIRONMENT = "Environment"; // role: level_3
const SPEND = "Spend (USD thousands/year)"; // role: value

// Data: one row per deepest segment; only Compute goes a level deeper
const data = [
  { [CATEGORY]: "Compute", [SERVICE]: "Web Servers", [ENVIRONMENT]: "Prod", [SPEND]: 300 },
  { [CATEGORY]: "Compute", [SERVICE]: "Web Servers", [ENVIRONMENT]: "Staging", [SPEND]: 120 },
  { [CATEGORY]: "Compute", [SERVICE]: "Batch Jobs", [ENVIRONMENT]: "Scheduled", [SPEND]: 180 },
  { [CATEGORY]: "Compute", [SERVICE]: "Batch Jobs", [ENVIRONMENT]: "Ad-hoc", [SPEND]: 80 },
  { [CATEGORY]: "Compute", [SERVICE]: "ML Training", [ENVIRONMENT]: "Training", [SPEND]: 130 },
  { [CATEGORY]: "Compute", [SERVICE]: "ML Training", [ENVIRONMENT]: "Inference", [SPEND]: 50 },
  { [CATEGORY]: "Compute", [SERVICE]: "CI/CD Runners", [ENVIRONMENT]: "Linux", [SPEND]: 60 },
  { [CATEGORY]: "Compute", [SERVICE]: "CI/CD Runners", [ENVIRONMENT]: "Windows", [SPEND]: 30 },
  { [CATEGORY]: "Storage", [SERVICE]: "Object Storage", [ENVIRONMENT]: null, [SPEND]: 310 },
  { [CATEGORY]: "Storage", [SERVICE]: "Block Volumes", [ENVIRONMENT]: null, [SPEND]: 150 },
  { [CATEGORY]: "Storage", [SERVICE]: "Backups", [ENVIRONMENT]: null, [SPEND]: 95 },
  { [CATEGORY]: "Networking", [SERVICE]: "Load Balancers", [ENVIRONMENT]: null, [SPEND]: 140 },
  { [CATEGORY]: "Networking", [SERVICE]: "CDN", [ENVIRONMENT]: null, [SPEND]: 120 },
  { [CATEGORY]: "Networking", [SERVICE]: "VPN Gateways", [ENVIRONMENT]: null, [SPEND]: 55 },
  { [CATEGORY]: "Databases", [SERVICE]: "Relational", [ENVIRONMENT]: null, [SPEND]: 260 },
  { [CATEGORY]: "Databases", [SERVICE]: "Analytics Warehouse", [ENVIRONMENT]: null, [SPEND]: 175 },
  { [CATEGORY]: "Databases", [SERVICE]: "Cache", [ENVIRONMENT]: null, [SPEND]: 70 },
  { [CATEGORY]: "Databases", [SERVICE]: "Search Index", [ENVIRONMENT]: null, [SPEND]: 60 },
];

// Plot: group the rows into the three ring levels, in order of appearance
const sum = (rows) => rows.reduce((s, d) => s + d[SPEND], 0);
const unique = (values) => [...new Set(values)];
const money = (v) => `$${v.toLocaleString("en-US")}K`;
const grandTotal = sum(data);

// Imprint order for the root categories; each branch's lighter tints follow its hue
const mix = (hex, target, amount) => {
  const a = parseInt(hex.slice(1), 16);
  const b = parseInt(target.slice(1), 16);
  const chan = (shift) => Math.round(((a >> shift) & 255) + (((b >> shift) & 255) - ((a >> shift) & 255)) * amount);
  return `#${[16, 8, 0].map((s) => chan(s).toString(16).padStart(2, "0")).join("")}`;
};
const labelInk = (hex) => {
  const c = parseInt(hex.slice(1), 16);
  return (0.299 * ((c >> 16) & 255) + 0.587 * ((c >> 8) & 255) + 0.114 * (c & 255)) / 255 > 0.55 ? "#1A1A17" : "#FFFDF6";
};

const categories = unique(data.map((d) => d[CATEGORY]));
const services = unique(data.map((d) => `${d[CATEGORY]}|${d[SERVICE]}`)).map((key) => {
  const [category, service] = key.split("|");
  return { category, service, rows: data.filter((d) => d[CATEGORY] === category && d[SERVICE] === service) };
});
const hue = (category) => t.palette[categories.indexOf(category) % t.palette.length];

// A point's centre angle (clockwise from 12 o'clock), cumulated over a list of values
const withAngles = (items, valueOf) => {
  let cursor = 0;
  return items.map((item) => {
    const span = (valueOf(item) / grandTotal) * 360;
    const mid = cursor + span / 2;
    cursor += span;
    return { item, mid };
  });
};
// Radial labels read outward on the right half and inward on the left, never upside down
const radialRotation = (mid) => (mid <= 180 ? mid - 90 : mid + 90);

const ring1 = withAngles(categories, (c) => sum(data.filter((d) => d[CATEGORY] === c))).map(({ item, mid }) => {
  const value = sum(data.filter((d) => d[CATEGORY] === item));
  return { name: item, y: value, color: hue(item), custom: { text: item, path: item, mid, ink: labelInk(hue(item)) } };
});
const ring2 = withAngles(services, (s) => sum(s.rows)).map(({ item, mid }) => {
  const fill = mix(hue(item.category), "#FFFFFF", 0.32);
  return {
    name: item.service,
    y: sum(item.rows),
    color: fill,
    custom: { text: item.service, path: `${item.category} → ${item.service}`, mid, ink: labelInk(fill) },
  };
});
// Ring 3 covers Compute's environments only; the rest of the circle stays an invisible gap
const ring3 = services
  .flatMap((s) => (s.rows[0][ENVIRONMENT] == null ? [] : s.rows.map((d) => ({ s, d }))))
  .concat([{ s: null, d: null }]);
let ring3Cursor = 0;
const ring3Points = ring3.map(({ s, d }) => {
  if (!d) {
    const rest = grandTotal - ring3Cursor;
    return { name: "", y: rest, color: "transparent", borderWidth: 0, enableMouseTracking: false, dataLabels: { enabled: false } };
  }
  const span = d[SPEND];
  const mid = ((ring3Cursor + span / 2) / grandTotal) * 360;
  ring3Cursor += span;
  const fill = mix(hue(d[CATEGORY]), "#FFFFFF", 0.55);
  return {
    name: d[ENVIRONMENT],
    y: d[SPEND],
    color: fill,
    custom: { text: d[ENVIRONMENT], path: `${d[CATEGORY]} → ${d[SERVICE]} → ${d[ENVIRONMENT]}`, mid, ink: labelInk(fill) },
  };
});

// Ring geometry as shares of the outer radius; the outer ring spans 90% of the canvas width
const CANVAS = 1200;
const OUTER_D = 0.9 * CANVAS;
const R = OUTER_D / 2;
const rings = [
  { inner: 0.17, outer: 0.37, points: ring1, font: 17, weight: "700", radial: false },
  { inner: 0.375, outer: 0.7, points: ring2, font: 14, weight: "600", radial: true },
  { inner: 0.705, outer: 1, points: ring3Points, font: 14, weight: "600", radial: true },
];

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [18, 0, 0, 0],
    marginTop: CANVAS - OUTER_D - 20,
    marginBottom: 20,
    marginLeft: (CANVAS - OUTER_D) / 2,
    marginRight: (CANVAS - OUTER_D) / 2,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "sunburst-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Cloud infrastructure spend by category (inner ring), service (middle ring), and the split of each Compute service (outer ring) — USD thousands/year, arc angle ∝ spend",
    style: { color: t.inkSoft, fontSize: "14px" },
    widthAdjust: -120,
  },
  legend: { enabled: false },
  tooltip: {
    useHTML: false,
    pointFormatter() {
      return `${this.custom.path}: <b>${money(this.y)}</b> (${((this.y / grandTotal) * 100).toFixed(1)}%)`;
    },
    headerFormat: "",
  },
  plotOptions: {
    series: { animation: false },
    pie: {
      startAngle: 0,
      borderWidth: 2,
      borderColor: t.pageBg,
      center: ["50%", "50%"],
      states: { inactive: { opacity: 0.35 }, hover: { halo: null, brightness: 0 } },
    },
  },
  series: rings.map((ring, i) => ({
    type: "pie",
    name: [CATEGORY, SERVICE, ENVIRONMENT][i],
    size: `${ring.outer * 100}%`,
    innerSize: `${(ring.inner / ring.outer) * 100}%`,
    data: ring.points,
    dataLabels: { enabled: false },
  })),
});

// Segment names sit at the middle of each ring, upright for ring 1 and radial for rings 2 and 3
chart.series.forEach((series, i) => {
  const [cx, cy, size, inner] = series.center;
  const midR = (size / 2 + inner / 2) / 2;
  series.points.forEach((point) => {
    if (!point.custom) return;
    const rad = (point.custom.mid * Math.PI) / 180;
    const x = cx + chart.plotLeft + midR * Math.sin(rad);
    const y = cy + chart.plotTop - midR * Math.cos(rad);
    const rotation = rings[i].radial ? radialRotation(point.custom.mid) : 0;
    chart.renderer
      .text(point.custom.text, x, y + rings[i].font * 0.35)
      .attr({ align: "center", rotation, rotationOriginX: x, rotationOriginY: y, zIndex: 5 })
      .css({ color: point.custom.ink, fontSize: `${rings[i].font}px`, fontWeight: rings[i].weight, pointerEvents: "none" })
      .add();
  });
});

// Static-frame timing signal for the harness.
window.__anyplotReady = true;
