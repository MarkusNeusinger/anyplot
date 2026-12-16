// anyplot.ai
// sunburst-basic: Basic Sunburst Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-26

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LEVEL_1 = "Category"; // role: level_1
const LEVEL_2 = "Service"; // role: level_2
const LEVEL_3 = "Environment"; // role: level_3
const SPEND = "Spend (USD thousands/year)"; // role: value

// Data: cloud infrastructure spend; only Compute goes down to a third level
const data = [
  { [LEVEL_1]: "Compute", [LEVEL_2]: "Web Servers", [LEVEL_3]: "Prod", [SPEND]: 300 },
  { [LEVEL_1]: "Compute", [LEVEL_2]: "Web Servers", [LEVEL_3]: "Staging", [SPEND]: 120 },
  { [LEVEL_1]: "Compute", [LEVEL_2]: "Batch Jobs", [LEVEL_3]: "Scheduled", [SPEND]: 180 },
  { [LEVEL_1]: "Compute", [LEVEL_2]: "Batch Jobs", [LEVEL_3]: "Ad-hoc", [SPEND]: 80 },
  { [LEVEL_1]: "Compute", [LEVEL_2]: "ML Training", [LEVEL_3]: "Training", [SPEND]: 130 },
  { [LEVEL_1]: "Compute", [LEVEL_2]: "ML Training", [LEVEL_3]: "Inference", [SPEND]: 50 },
  { [LEVEL_1]: "Compute", [LEVEL_2]: "CI/CD Runners", [LEVEL_3]: "Linux", [SPEND]: 60 },
  { [LEVEL_1]: "Compute", [LEVEL_2]: "CI/CD Runners", [LEVEL_3]: "Windows", [SPEND]: 30 },
  { [LEVEL_1]: "Storage", [LEVEL_2]: "Object Storage", [LEVEL_3]: null, [SPEND]: 310 },
  { [LEVEL_1]: "Storage", [LEVEL_2]: "Block Volumes", [LEVEL_3]: null, [SPEND]: 150 },
  { [LEVEL_1]: "Storage", [LEVEL_2]: "Backups", [LEVEL_3]: null, [SPEND]: 95 },
  { [LEVEL_1]: "Networking", [LEVEL_2]: "Load Balancers", [LEVEL_3]: null, [SPEND]: 140 },
  { [LEVEL_1]: "Networking", [LEVEL_2]: "CDN", [LEVEL_3]: null, [SPEND]: 120 },
  { [LEVEL_1]: "Networking", [LEVEL_2]: "VPN Gateways", [LEVEL_3]: null, [SPEND]: 55 },
  { [LEVEL_1]: "Databases", [LEVEL_2]: "Relational", [LEVEL_3]: null, [SPEND]: 260 },
  { [LEVEL_1]: "Databases", [LEVEL_2]: "Analytics Warehouse", [LEVEL_3]: null, [SPEND]: 175 },
  { [LEVEL_1]: "Databases", [LEVEL_2]: "Cache", [LEVEL_3]: null, [SPEND]: 70 },
  { [LEVEL_1]: "Databases", [LEVEL_2]: "Search Index", [LEVEL_3]: null, [SPEND]: 60 },
];

// Plot: reads only data and the constants above
const mix = (hex, target, amount) => {
  const a = parseInt(hex.slice(1), 16);
  const b = parseInt(target.slice(1), 16);
  const chan = (shift) => Math.round(((a >> shift) & 255) + (((b >> shift) & 255) - ((a >> shift) & 255)) * amount);
  return `#${[16, 8, 0].map((s) => chan(s).toString(16).padStart(2, "0")).join("")}`;
};
const luma = (hex) => {
  const c = parseInt(hex.slice(1), 16);
  return (0.299 * ((c >> 16) & 255) + 0.587 * ((c >> 8) & 255) + 0.114 * (c & 255)) / 255;
};
const inkOn = (bg) => (luma(bg) > 0.55 ? "#1A1A17" : "#FFFDF6");

const categories = [...new Set(data.map((d) => d[LEVEL_1]))];
const colorOf = (cat) => t.palette[categories.indexOf(cat) % t.palette.length];
const grandTotal = data.reduce((s, d) => s + d[SPEND], 0);
const money = (v) => `$${v.toLocaleString("en-US")}K`;

// One point per segment; each carries its own fill and label ink
const point = (name, y, fill) => ({
  name,
  y,
  color: fill,
  dataLabels: { style: { color: inkOn(fill) } },
});

const ring1 = categories.map((cat) =>
  point(
    cat,
    data.filter((d) => d[LEVEL_1] === cat).reduce((s, d) => s + d[SPEND], 0),
    colorOf(cat),
  ),
);
const ring2 = categories.flatMap((cat) => {
  const services = [...new Set(data.filter((d) => d[LEVEL_1] === cat).map((d) => d[LEVEL_2]))];
  return services.map((svc) =>
    point(
      `${cat} → ${svc}`,
      data.filter((d) => d[LEVEL_1] === cat && d[LEVEL_2] === svc).reduce((s, d) => s + d[SPEND], 0),
      mix(colorOf(cat), "#FFFFFF", 0.32),
    ),
  );
});
// Rows without a third level become invisible spacers so the ring stays aligned
const ring3 = data.map((d) =>
  d[LEVEL_3] == null
    ? { name: "", y: d[SPEND], color: "transparent", borderWidth: 0, enableMouseTracking: false, dataLabels: { enabled: false } }
    : point(`${d[LEVEL_1]} → ${d[LEVEL_2]} → ${d[LEVEL_3]}`, d[SPEND], mix(colorOf(d[LEVEL_1]), "#FFFFFF", 0.55)),
);
// Short label shown inside the wedge: the last part of the path
ring2.forEach((p) => (p.label = p.name.split(" → ").pop()));
ring3.forEach((p) => (p.label = p.name.split(" → ").pop()));
ring1.forEach((p) => (p.label = p.name));

// Radii as fractions of the outer radius: hole, ring 1, ring 2, ring 3
const EDGES = [0.15, 0.37, 0.38, 0.72, 0.73, 1.0];
const plotRadius = Math.min(window.ANYPLOT_SIZE.width - 40, window.ANYPLOT_SIZE.height - 110) / 2;

// Labels in narrow wedges step radially so neighbours never collide: a
// narrow wedge right after another narrow one steps toward the centre, a
// lone narrow one steps outward where its wedge is wider
const narrowBelowDeg = 22;
const orient = (points, inner, outer) => {
  const base = -Math.round(((outer - inner) / 2) * plotRadius);
  let prevNarrow = false;
  points.forEach((p) => {
    const narrow = (p.y / grandTotal) * 360 < narrowBelowDeg && p.dataLabels.enabled !== false;
    if (narrow) p.dataLabels.distance = base + (prevNarrow ? -40 : 35);
    prevNarrow = narrow && !prevNarrow;
  });
};
orient(ring2, EDGES[2], EDGES[3]);
orient(ring3, EDGES[4], EDGES[5]);

const ringSeries = (name, points, inner, outer, fontSize, fontWeight) => ({
  type: "pie",
  name,
  data: points,
  size: `${outer * 100}%`,
  innerSize: `${(inner / outer) * 100}%`,
  center: ["50%", "50%"],
  borderWidth: 2,
  borderColor: t.pageBg,
  slicedOffset: 0,
  dataLabels: {
    enabled: true,
    distance: -Math.round(((outer - inner) / 2) * plotRadius),
    allowOverlap: true,
    crop: false,
    overflow: "allow",
    format: "{point.label}",
    style: { fontSize, fontWeight, textOutline: "none" },
  },
});

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 90,
    marginBottom: 20,
    marginLeft: 20,
    marginRight: 20,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "sunburst-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Spend by category (inner), service (middle) and Compute environment (outer) — USD thousands per year",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  legend: { enabled: false },
  tooltip: {
    pointFormatter() {
      return `${money(this.y)} (${((this.y / grandTotal) * 100).toFixed(1)}%)`;
    },
  },
  plotOptions: { series: { animation: false }, pie: { states: { inactive: { opacity: 0.35 } } } },
  series: [
    ringSeries(LEVEL_1, ring1, EDGES[0], EDGES[1], "15px", "600"),
    ringSeries(LEVEL_2, ring2, EDGES[2], EDGES[3], "13px", "500"),
    ringSeries(LEVEL_3, ring3, EDGES[4], EDGES[5], "13px", "500"),
  ],
});

// Grand total in the hole
const cx = chart.plotLeft + chart.plotWidth / 2;
const cy = chart.plotTop + chart.plotHeight / 2;
chart.renderer.text(money(grandTotal), cx, cy + 2).attr({ align: "center" }).css({ color: t.ink, fontSize: "22px", fontWeight: "700" }).add();
chart.renderer.text("total / year", cx, cy + 22).attr({ align: "center" }).css({ color: t.inkSoft, fontSize: "13px" }).add();

window.__anyplotReady = true;
