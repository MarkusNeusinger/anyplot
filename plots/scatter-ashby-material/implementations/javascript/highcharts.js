// anyplot.ai
// scatter-ashby-material: Ashby Material Selection Chart
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24

const t = window.ANYPLOT_TOKENS;

// Constants
const GUIDE_INDEX = 2; // constant performance index k / cost of the guide line, in W·kg / (m·K·$)

// Columns: set these to your data's column names
const MATERIAL = "Material"; // role: material
const FAMILY = "Family"; // role: family
const COST = "Cost (USD / kg)"; // role: property_x
const CONDUCTIVITY = "Thermal Conductivity (W / m·K)"; // role: property_y
const LANDMARK = "Landmark"; // role: landmark

// Data: replace this block with your own records, one object per row
// (heat-exchanger material selection: want high conductivity at low cost)
// Typical handbook values: [material, family, cost in USD / kg, conductivity in W / m·K]
const records = [
  ["Copper", "Metals", 9, 400],
  ["Tungsten", "Metals", 40, 170],
  ["Aluminum Alloy", "Metals", 3, 167],
  ["Magnesium Alloy", "Metals", 3.5, 150],
  ["Brass", "Metals", 6, 120],
  ["Zinc Alloy", "Metals", 2.8, 110],
  ["Nickel", "Metals", 15, 90],
  ["Cast Iron", "Metals", 0.6, 52],
  ["Steel", "Metals", 0.8, 50],
  ["Lead", "Metals", 2, 35],
  ["Stainless Steel", "Metals", 3, 16],
  ["Nickel Alloy", "Metals", 25, 11],
  ["Titanium Alloy", "Metals", 10, 7],
  ["Aluminum Nitride", "Ceramics", 120, 170],
  ["Silicon Carbide", "Ceramics", 20, 120],
  ["Alumina", "Ceramics", 8, 30],
  ["Silicon Nitride", "Ceramics", 40, 30],
  ["Zirconia", "Ceramics", 25, 2.5],
  ["Porcelain", "Ceramics", 3, 1.5],
  ["Concrete", "Ceramics", 0.1, 1.4],
  ["Fused Silica", "Ceramics", 15, 1.4],
  ["Borosilicate Glass", "Ceramics", 2, 1.1],
  ["Soda-Lime Glass", "Ceramics", 1, 1.0],
  ["Brick", "Ceramics", 0.4, 0.8],
  ["Al-SiC MMC", "Composites", 30, 180],
  ["WC-Co Cermet", "Composites", 50, 85],
  ["CFRP", "Composites", 60, 5],
  ["GFRP", "Composites", 5, 0.4],
  ["Glass-Mat Thermoplastic", "Composites", 3, 0.3],
  ["Aramid Composite", "Composites", 40, 0.3],
  ["Acetal (POM)", "Polymers", 3, 0.3],
  ["Nylon 66", "Polymers", 3, 0.25],
  ["PTFE", "Polymers", 12, 0.25],
  ["PEEK", "Polymers", 90, 0.25],
  ["Polycarbonate", "Polymers", 3, 0.21],
  ["Polypropylene", "Polymers", 1.2, 0.2],
  ["PMMA", "Polymers", 2.5, 0.19],
  ["PVC", "Polymers", 1.0, 0.17],
  ["ABS", "Polymers", 2.2, 0.17],
  ["Polystyrene", "Polymers", 1.5, 0.15],
  ["PET", "Polymers", 1.5, 0.15],
  ["HDPE", "Polymers", 1.2, 0.45],
  ["Silicone Rubber", "Elastomers", 6, 0.25],
  ["EPDM", "Elastomers", 2.5, 0.24],
  ["Nitrile Rubber", "Elastomers", 3, 0.25],
  ["Polyurethane Elastomer", "Elastomers", 5, 0.21],
  ["Fluoroelastomer", "Elastomers", 50, 0.2],
  ["Neoprene", "Elastomers", 4, 0.19],
  ["SBR", "Elastomers", 2, 0.17],
  ["Natural Rubber", "Elastomers", 2.5, 0.13],
  ["Butyl Rubber", "Elastomers", 3, 0.1],
  ["Silicone Foam", "Foams", 25, 0.07],
  ["PVC Foam", "Foams", 6, 0.04],
  ["Polyethylene Foam", "Foams", 3.5, 0.038],
  ["EPS Foam", "Foams", 2.5, 0.036],
  ["Melamine Foam", "Foams", 9, 0.035],
  ["Polyurethane Foam", "Foams", 4, 0.03],
  ["XPS Foam", "Foams", 3.2, 0.029],
  ["Phenolic Foam", "Foams", 5, 0.022],
];
const landmarks = ["Copper", "Steel", "Titanium Alloy", "Borosilicate Glass", "Concrete", "PTFE", "EPS Foam"];
const data = records.map(([material, family, cost, conductivity]) => ({
  [MATERIAL]: material,
  [FAMILY]: family,
  [COST]: cost,
  [CONDUCTIVITY]: conductivity,
  [LANDMARK]: landmarks.includes(material),
}));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[COST] != null && d[CONDUCTIVITY] != null);
const families = [...new Set(rows.map((d) => d[FAMILY]))];
const costs = rows.map((d) => d[COST]);
const guideX = [Math.min(...costs) / 2, (Math.max(...costs) * 4) / 3];
const guideData = guideX.map((x) => [x, GUIDE_INDEX * x]);

// Title (mandated format, fontsize scaled to length)
const title = "Thermal Conductivity vs. Cost · scatter-ashby-material · javascript · highcharts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "scatter", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: title, style: { color: t.ink, fontSize: `${titleFontSize}px`, fontWeight: "600" } },
  xAxis: { type: "logarithmic", gridLineWidth: 1, gridLineColor: t.grid,
           lineColor: t.inkSoft, tickColor: t.inkSoft,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } },
           title: { text: COST, style: { color: t.inkSoft, fontSize: "16px" } } },
  yAxis: { type: "logarithmic", gridLineWidth: 1, gridLineColor: t.grid,
           lineColor: t.inkSoft, tickColor: t.inkSoft,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } },
           title: { text: CONDUCTIVITY, style: { color: t.inkSoft, fontSize: "16px" } } },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [
    ...families.map((name, i) => ({
      name,
      type: "scatter",
      color: t.palette[i],
      data: rows.filter((d) => d[FAMILY] === name).map((d) => ({ x: d[COST], y: d[CONDUCTIVITY], material: d[MATERIAL] })),
      marker: { radius: 5, lineColor: t.pageBg, lineWidth: 1 },
      tooltip: { pointFormat: `<b>{point.material}</b><br/>${COST}: {point.x:.2f}<br/>${CONDUCTIVITY}: {point.y:.3f}` },
    })),
    {
      name: "Constant performance index",
      type: "line",
      color: Highcharts.color(t.inkSoft).setOpacity(0.55).get(),
      dashStyle: "Dash",
      lineWidth: 1.5,
      marker: { enabled: false },
      enableMouseTracking: false,
      data: guideData,
    },
  ],
});

// Family bubble regions: padded convex hulls + direct labels.
// Computed in pixel space (already log-transformed by the axes), so a straight
// monotone-chain hull reflects the visual point cloud, not the raw values.
function convexHull(pts) {
  const s = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower = [];
  for (const p of s) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
    lower.push(p);
  }
  const upper = [];
  for (let i = s.length - 1; i >= 0; i--) {
    const p = s[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
    upper.push(p);
  }
  upper.pop();
  lower.pop();
  return lower.concat(upper);
}
function padHull(hull, pad) {
  const cx = hull.reduce((s, p) => s + p[0], 0) / hull.length;
  const cy = hull.reduce((s, p) => s + p[1], 0) / hull.length;
  return hull.map(([x, y]) => {
    const dx = x - cx;
    const dy = y - cy;
    const len = Math.sqrt(dx * dx + dy * dy) || 1;
    return [x + (dx / len) * pad, y + (dy / len) * pad];
  });
}

const xAxis = chart.xAxis[0];
const yAxis = chart.yAxis[0];
const hullGroup = chart.renderer.g("ashby-hulls").attr({ zIndex: 2 }).add();
const labelGroup = chart.renderer.g("ashby-labels").attr({ zIndex: 7 }).add();

const hulls = families.map((name) =>
  padHull(
    convexHull(
      rows
        .filter((d) => d[FAMILY] === name)
        .map((d) => [xAxis.toPixels(d[COST], false), yAxis.toPixels(d[CONDUCTIVITY], false)]),
    ),
    22,
  ),
);
const dataPx = rows.map((d) => [xAxis.toPixels(d[COST], false), yAxis.toPixels(d[CONDUCTIVITY], false)]);

// Label placement: a candidate is clear when all its sample points lie outside every
// family region, away from every point, the guide line and labels already placed.
function segDist(p, a, b) {
  const vx = b[0] - a[0];
  const vy = b[1] - a[1];
  const f = Math.max(0, Math.min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / (vx * vx + vy * vy || 1)));
  return Math.hypot(p[0] - a[0] - f * vx, p[1] - a[1] - f * vy);
}
function hullDist(p, hull) {
  let d = Infinity;
  let inside = false;
  for (let i = 0, j = hull.length - 1; i < hull.length; j = i++) {
    d = Math.min(d, segDist(p, hull[j], hull[i]));
    if (hull[i][1] > p[1] !== hull[j][1] > p[1] &&
        p[0] < ((hull[j][0] - hull[i][0]) * (p[1] - hull[i][1])) / (hull[j][1] - hull[i][1]) + hull[i][0]) inside = !inside;
  }
  return inside ? -d : d;
}
const inPlot = (p) =>
  p[0] > chart.plotLeft + 6 && p[0] < chart.plotLeft + chart.plotWidth - 6 &&
  p[1] > chart.plotTop + 6 && p[1] < chart.plotTop + chart.plotHeight - 6;
const [gx1, gx2] = guideData.map(([x]) => xAxis.toPixels(x, false));
const [gy1, gy2] = guideData.map(([, y]) => yAxis.toPixels(y, false));
const guideA = [gx1, gy1];
const guideB = [gx2, gy2];
const obstacles = dataPx.slice();
// smallest gap between a candidate's samples and everything it must stay clear of (negative: collision)
// insideOk: a region's fill may lie under the samples (a material name inside its own family), only its outline must stay clear
function clearance(samples, withGuide, insideOk = false) {
  let gap = Infinity;
  const xs = samples.map((p) => p[0]);
  const ys = samples.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs) - 8, Math.max(...xs) + 8, Math.min(...ys) - 8, Math.max(...ys) + 8];
  const near = obstacles.filter((o) => o[0] > x0 && o[0] < x1 && o[1] > y0 && o[1] < y1);
  for (const p of samples) {
    if (!inPlot(p)) return -1;
    for (const h of hulls) gap = Math.min(gap, insideOk ? Math.abs(hullDist(p, h)) - 3 : hullDist(p, h));
    if (gap < 0) return gap;
    if (withGuide) gap = Math.min(gap, segDist(p, guideA, guideB) - 4);
    for (const o of near) gap = Math.min(gap, Math.hypot(p[0] - o[0], p[1] - o[1]) - 7);
    if (gap < 0) return gap;
  }
  return gap;
}
function measure(text, size, style) {
  const probe = chart.renderer.text(text, 0, 0).css({ fontSize: `${size}px`, ...style }).add();
  const box = probe.getBBox();
  probe.destroy();
  return box;
}

// Guide-line label: on its own line, at the stretch with the most room
const guideLabel = `k / cost = ${GUIDE_INDEX} W·kg / (m·K·$)`;
const guideBox = measure(guideLabel, 15, { fontStyle: "italic" });
const guideAngle = (Math.atan2(gy2 - gy1, gx2 - gx1) * 180) / Math.PI;
const ux = (gx2 - gx1) / Math.hypot(gx2 - gx1, gy2 - gy1);
const uy = (gy2 - gy1) / Math.hypot(gx2 - gx1, gy2 - gy1);
const nx = uy; // normal pointing to the upper-left side of the line
const ny = -ux;
const lift = guideBox.height * 0.25 + 4;
let bestGuide = null;
for (let s = 0.02; s <= 0.98; s += 0.01) {
  const start = [gx1 + (gx2 - gx1) * s + nx * lift, gy1 + (gy2 - gy1) * s + ny * lift];
  const samples = [];
  for (let a = 0; a <= guideBox.width; a += 6) {
    for (let b = -0.25 * guideBox.height; b <= 0.75 * guideBox.height; b += 5) {
      samples.push([start[0] + ux * a + nx * b, start[1] + uy * a + ny * b]);
    }
  }
  const gap = clearance(samples, false);
  if (!bestGuide || gap > bestGuide.gap) bestGuide = { gap, start, samples };
}
chart.renderer
  .text(guideLabel, bestGuide.start[0], bestGuide.start[1])
  .attr({ rotation: guideAngle, zIndex: 7 })
  .css({ color: t.inkSoft, fontSize: "15px", fontStyle: "italic" })
  .add(labelGroup);
obstacles.push(...bestGuide.samples);

families.forEach((name, i) => {
  const hull = hulls[i];
  if (hull.length < 3) return; // a family of fewer than three distinct points has no region
  const color = t.palette[i];
  chart.renderer
    .path()
    .attr({
      d: hull.map(([x, y], idx) => `${idx === 0 ? "M" : "L"}${x},${y}`).join(" ") + " Z",
      fill: Highcharts.color(color).setOpacity(0.14).get(),
      stroke: Highcharts.color(color).setOpacity(0.55).get(),
      "stroke-width": 1.5,
      "stroke-linejoin": "round",
    })
    .add(hullGroup);

  // Family label: the spot nearest its own region where no other region, point or label lies
  const box = measure(name, 15, { fontWeight: "600" });
  const cx = hull.reduce((s, p) => s + p[0], 0) / hull.length;
  const cy = hull.reduce((s, p) => s + p[1], 0) / hull.length;
  let best = null;
  let fallback = null;
  for (let deg = 0; deg < 360; deg += 15) {
    for (let r = 20; r <= 520; r += 8) {
      const mx = cx + Math.cos((deg * Math.PI) / 180) * r;
      const my = cy - Math.sin((deg * Math.PI) / 180) * r;
      const samples = [];
      for (let x = mx - box.width / 2 - 3; x <= mx + box.width / 2 + 3; x += 6) {
        for (let y = my - box.height / 2 - 2; y <= my + box.height / 2 + 2; y += 5) samples.push([x, y]);
      }
      const gap = clearance(samples, true);
      if (gap < 2) {
        // no free spot yet: remember the least crowded one in case none turns up
        if (!fallback || gap > fallback.gap) fallback = { gap, mx, my, samples };
        continue;
      }
      const near = hullDist([mx, my], hull);
      if (!best || near < best.near) best = { near, mx, my, samples };
      break;
    }
  }
  best = best || fallback || { mx: cx, my: cy, samples: [] };
  chart.renderer
    .text(name, best.mx, best.my + box.height * 0.25)
    .attr({ align: "center", zIndex: 7 })
    .css({ color, fontSize: "15px", fontWeight: "600", textOutline: `2px ${t.pageBg}` })
    .add(labelGroup);
  obstacles.push(...best.samples);
});

// Landmark materials: named beside their own point, in the first side with clear room
rows.forEach((d, k) => {
  if (!d[LANDMARK]) return;
  const [px, py] = dataPx[k];
  const box = measure(d[MATERIAL], 13, {});
  const w = box.width;
  const h = box.height;
  const sides = [
    { anchor: "start", x: px + 10, y: py },
    { anchor: "end", x: px - 10, y: py },
    { anchor: "middle", x: px, y: py - 12 - h / 2 },
    { anchor: "middle", x: px, y: py + 12 + h / 2 },
    { anchor: "start", x: px + 10, y: py - h },
    { anchor: "start", x: px + 10, y: py + h },
    { anchor: "end", x: px - 10, y: py - h },
    { anchor: "end", x: px - 10, y: py + h },
  ];
  for (const s of sides) {
    const left = s.anchor === "start" ? s.x : s.anchor === "end" ? s.x - w : s.x - w / 2;
    const samples = [];
    for (let x = left - 3; x <= left + w + 3; x += 6) {
      for (let y = s.y - h / 2 - 2; y <= s.y + h / 2 + 2; y += 5) samples.push([x, y]);
    }
    if (clearance(samples, true, true) < 2) continue;
    chart.renderer
      .text(d[MATERIAL], s.x, s.y + h * 0.25)
      .attr({ align: s.anchor === "start" ? "left" : s.anchor === "end" ? "right" : "center", zIndex: 7 })
      .css({ color: t.ink, fontSize: "13px", textOutline: `2px ${t.pageBg}` })
      .add(labelGroup);
    obstacles.push(...samples);
    break;
  }
});
