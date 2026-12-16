// anyplot.ai
// sunburst-basic: Basic Sunburst Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-26

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants: layout of the square mount (CSS px) and the colour helpers
const MARGIN_TOP = 110;
const MARGIN_SIDE = 24;
const maxR = (1200 - MARGIN_TOP - MARGIN_SIDE) / 2;
// Ring radii as shares of the plot's half size
const RINGS = [
  { inner: 0.17, outer: 0.4, max: 17, weight: "700" },
  { inner: 0.4, outer: 0.72, max: 15, weight: "600" },
  { inner: 0.72, outer: 1, max: 15, weight: "500" },
];
// Branch hue lightened per ring; label ink chosen from the fill
const mix = (hex, target, amount) => {
  const a = parseInt(hex.slice(1), 16);
  const b = parseInt(target.slice(1), 16);
  const chan = (s) => Math.round(((a >> s) & 255) + (((b >> s) & 255) - ((a >> s) & 255)) * amount);
  return `#${[16, 8, 0].map((s) => chan(s).toString(16).padStart(2, "0")).join("")}`;
};
const luma = (hex) => {
  const c = parseInt(hex.slice(1), 16);
  return (0.299 * ((c >> 16) & 255) + 0.587 * ((c >> 8) & 255) + 0.114 * (c & 255)) / 255;
};
const money = (v) => `$${v.toLocaleString("en-US")}K`;

// Columns: set these to your data's column names
const LEVEL_1 = "Category"; // role: level_1
const LEVEL_2 = "Service"; // role: level_2
const LEVEL_3 = "Environment"; // role: level_3
const SPEND = "Spend (USD thousands / year)"; // role: value

// Data: cloud infrastructure spend, one row per leaf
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
// Hierarchy derived from the rows: categories, their services and the outer-ring leaves
const sum = (rows) => rows.reduce((s, d) => s + d[SPEND], 0);
const categories = [...new Set(data.map((d) => d[LEVEL_1]))].map((name, i) => {
  const rows = data.filter((d) => d[LEVEL_1] === name);
  const services = [...new Set(rows.map((d) => d[LEVEL_2]))].map((service) => {
    const leaves = rows.filter((d) => d[LEVEL_2] === service);
    return { name: service, value: sum(leaves), leaves: leaves.filter((d) => d[LEVEL_3] != null) };
  });
  return { name, color: t.palette[i % t.palette.length], value: sum(rows), services };
});
const grandTotal = sum(data);

const pct = (v) => `${((v / grandTotal) * 100).toFixed(1)}%`;

// Largest label size that fits the wedge (accounting for its direction), or 0 to hide it
const fitSize = (ring, startFrac, frac, label) => {
  const r0 = ring.inner * maxR;
  const r1 = ring.outer * maxR;
  const theta = (startFrac + frac / 2) * Math.PI * 2;
  const arc = ((r0 + r1) / 2) * frac * Math.PI * 2;
  // The text box (w × h) projected on the wedge's tangential and radial directions must fit its arc and thickness
  for (let size = ring.max; size >= 12; size--) {
    const w = label.length * size * (ring.weight === "500" ? 0.6 : 0.65);
    const h = size * 1.2;
    const tangential = w * Math.abs(Math.cos(theta)) + h * Math.abs(Math.sin(theta));
    const radial = w * Math.abs(Math.sin(theta)) + h * Math.abs(Math.cos(theta));
    if (tangential <= arc * 0.9 && radial <= (r1 - r0) * 0.9) return size;
  }
  return 0;
};

// One pie point per wedge; the fill colour sets the label ink
const wedge = (ring, name, value, before, color, parent) => {
  const size = fitSize(ring, before / grandTotal, value / grandTotal, name);
  return {
    name,
    y: value,
    color,
    custom: { parent },
    dataLabels: {
      enabled: size > 0,
      style: { fontSize: `${size}px`, color: luma(color) > 0.55 ? "#1A1A17" : "#FFFDF6" },
    },
  };
};

// Ring 1: categories
let at = 0;
const ring1 = categories.map((c) => {
  const p = wedge(RINGS[0], c.name, c.value, at, c.color, c.name);
  at += c.value;
  return p;
});

// Ring 2: services nested in their category
at = 0;
const ring2 = categories.flatMap((c) =>
  c.services.map((s) => {
    const p = wedge(RINGS[1], s.name, s.value, at, mix(c.color, "#FFFFFF", 0.32), c.name);
    at += s.value;
    return p;
  }),
);

// Ring 3: environments of the services that have them; one transparent filler per
// gap keeps every wedge at its parent's angle
const ring3 = [];
at = 0;
categories.forEach((c) =>
  c.services.forEach((s) => {
    if (s.leaves.length === 0) {
      const last = ring3[ring3.length - 1];
      if (last && last.color === "transparent") last.y += s.value;
      else ring3.push({ name: "", y: s.value, color: "transparent", borderWidth: 0, enableMouseTracking: false, dataLabels: { enabled: false } });
      at += s.value;
      return;
    }
    s.leaves.forEach((d) => {
      ring3.push(wedge(RINGS[2], d[LEVEL_3], d[SPEND], at, mix(c.color, "#FFFFFF", 0.55), c.name));
      at += d[SPEND];
    });
  }),
);

// Plot
const ringSeries = (ring, name, points) => ({
  type: "pie",
  name,
  size: `${ring.outer * 100}%`,
  innerSize: `${(ring.inner / ring.outer) * 100}%`,
  center: ["50%", "50%"],
  data: points,
  borderWidth: 3,
  borderColor: t.pageBg,
  dataLabels: {
    format: "{point.name}",
    distance: -((ring.outer - ring.inner) * maxR) / 2 - 8,
    connectorWidth: 0,
    crop: false,
    overflow: "allow",
    allowOverlap: true,
    style: { fontWeight: ring.weight, textOutline: "none" },
  },
  states: { inactive: { opacity: 0.35 } },
});

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: MARGIN_TOP,
    marginBottom: MARGIN_SIDE,
    marginLeft: MARGIN_SIDE,
    marginRight: MARGIN_SIDE,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "sunburst-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Cloud spend by category (inner), service (middle) and Compute environment (outer) · USD thousands / year · arc angle ∝ spend",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    formatter() {
      return `<b>${this.point.custom.parent} → ${this.point.name}</b><br/>${money(this.y)} (${pct(this.y)})`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [
    ringSeries(RINGS[0], LEVEL_1, ring1),
    ringSeries(RINGS[1], LEVEL_2, ring2),
    ringSeries(RINGS[2], LEVEL_3, ring3),
  ],
});

// Grand total in the hole
const [cx, cy] = [chart.plotLeft + chart.plotWidth / 2, chart.plotTop + chart.plotHeight / 2];
chart.renderer
  .text(money(grandTotal), cx, cy + 2)
  .attr({ align: "center" })
  .css({ color: t.ink, fontSize: "26px", fontWeight: "700" })
  .add();
chart.renderer
  .text("total spend / year", cx, cy + 24)
  .attr({ align: "center" })
  .css({ color: t.inkSoft, fontSize: "14px" })
  .add();
