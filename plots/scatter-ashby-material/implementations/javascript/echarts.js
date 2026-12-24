// anyplot.ai
// scatter-ashby-material: Ashby Material Selection Chart
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const GUIDE_LABEL_RHO = 5800; // density where both guide labels sit, in open space between the regions
const HULL_PAD = 0.2; // convex-hull padding, in decades of log10
// Well-known materials named at their points: material -> [label, label side]
const LANDMARKS = {
  Steels: ["Steel", "top"],
  "Aluminium alloys": ["Aluminium", "bottom"],
  "CFRP unidirectional": ["CFRP", "left"],
  Balsa: ["Balsa", "right"],
  Cork: ["Cork", "right"],
};
const GUIDE_INDICES =[3e-5, 3e-4]; // constant E^½/ρ lines, E = (M·ρ)², E in GPa and ρ in kg/m³

// Padded convex hull in log–log space (Andrew's monotone chain); returns linear-space points
function buildPaddedHull(linPts, padLog) {
  const log = linPts.map((p) => [Math.log10(p[0]), Math.log10(p[1])]);
  const s = log.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (O, A, B) => (A[0] - O[0]) * (B[1] - O[1]) - (A[1] - O[1]) * (B[0] - O[0]);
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
  lower.pop();
  upper.pop();
  let hull = lower.concat(upper);
  if (hull.length < 3) {
    const cx = log.reduce((a, p) => a + p[0], 0) / log.length;
    const cy = log.reduce((a, p) => a + p[1], 0) / log.length;
    hull = [
      [cx - padLog, cy - padLog], [cx + padLog, cy - padLog],
      [cx + padLog, cy + padLog], [cx - padLog, cy + padLog],
    ];
  }
  const hcx = hull.reduce((a, p) => a + p[0], 0) / hull.length;
  const hcy = hull.reduce((a, p) => a + p[1], 0) / hull.length;
  return hull.map((p) => {
    const dx = p[0] - hcx, dy = p[1] - hcy;
    const d = Math.hypot(dx, dy) || 0.001;
    return [Math.pow(10, p[0] + (dx / d) * padLog), Math.pow(10, p[1] + (dy / d) * padLog)];
  });
}

// Round a limit outward to the next 1-2-3-5 step of its decade
function niceStep(v, up) {
  const e = Math.pow(10, Math.floor(Math.log10(v)));
  const steps = [1, 2, 3, 5, 10];
  const m = v / e;
  const k = up ? steps.find((s) => s >= m * 0.9999) : [...steps].reverse().find((s) => s <= m * 1.0001);
  return k * e;
}

const hexToRgba = (hex, a) => {
  const c = (k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
  return `rgba(${c(0)},${c(1)},${c(2)},${a})`;
};

// Pixel-space label placement: nearest free spot to the family centroid, clear of markers, outlines and other labels
function placeLabels(polys, pts, cents, boxes, bounds, markerR) {
  const inPoly = (p, poly) => {
    let inside = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const [xi, yi] = poly[i], [xj, yj] = poly[j];
      if (yi > p[1] !== yj > p[1] && p[0] < ((xj - xi) * (p[1] - yi)) / (yj - yi) + xi) inside = !inside;
    }
    return inside;
  };
  const segHitsRect = (a, b, r) => {
    let t0 = 0, t1 = 1;
    const dx = b[0] - a[0], dy = b[1] - a[1];
    for (const [p, q] of [[-dx, a[0] - r.x0], [dx, r.x1 - a[0]], [-dy, a[1] - r.y0], [dy, r.y1 - a[1]]]) {
      if (p === 0) { if (q < 0) return false; continue; }
      const u = q / p;
      if (p < 0) { if (u > t1) return false; if (u > t0) t0 = u; }
      else { if (u < t0) return false; if (u < t1) t1 = u; }
    }
    return true;
  };
  const placed = [];
  return cents.map((c, fi) => {
    const [hw, hh] = boxes[fi];
    let best = null;
    for (let x = bounds.x0 + hw; x <= bounds.x1 - hw; x += 6) {
      for (let y = bounds.y0 + hh; y <= bounds.y1 - hh; y += 6) {
        const r = { x0: x - hw, x1: x + hw, y0: y - hh, y1: y + hh };
        const hitsPoint = pts.some((p) => p[0] > r.x0 - markerR && p[0] < r.x1 + markerR && p[1] > r.y0 - markerR && p[1] < r.y1 + markerR);
        if (hitsPoint) continue;
        if (polys.some((poly) => poly.some((a, i) => segHitsRect(a, poly[(i + 1) % poly.length], r)))) continue;
        if (placed.some((q) => r.x0 < q.x1 && r.x1 > q.x0 && r.y0 < q.y1 && r.y1 > q.y0)) continue;
        let cost = Math.hypot(x - c[0], y - c[1]);
        if (!inPoly([x, y], polys[fi])) cost += 120 + 3 * Math.min(...polys[fi].map((v) => Math.hypot(x - v[0], y - v[1])));
        if (polys.some((poly, pi) => pi !== fi && inPoly([x, y], poly))) cost += 400;
        if (!best || cost < best.cost) best = { cost, x, y, r };
      }
    }
    best = best || { x: c[0], y: c[1], r: { x0: c[0] - hw, x1: c[0] + hw, y0: c[1] - hh, y1: c[1] + hh } };
    placed.push(best.r);
    return [best.x, best.y];
  });
}

// Columns: set these to your data's column names
const MATERIAL = "Material"; // role: material
const FAMILY = "Family"; // role: family
const DENSITY = "Density (kg/m³)"; // role: property_x
const MODULUS = "Young's Modulus (GPa)"; // role: property_y

// Data: replace this block with your own records, one object per row
const data = [
  { [MATERIAL]: "Aluminium alloys", [FAMILY]: "Metals", [DENSITY]: 2700, [MODULUS]: 70 },
  { [MATERIAL]: "Steels", [FAMILY]: "Metals", [DENSITY]: 7800, [MODULUS]: 200 },
  { [MATERIAL]: "Titanium alloys", [FAMILY]: "Metals", [DENSITY]: 4500, [MODULUS]: 110 },
  { [MATERIAL]: "Copper alloys", [FAMILY]: "Metals", [DENSITY]: 8900, [MODULUS]: 120 },
  { [MATERIAL]: "Nickel alloys", [FAMILY]: "Metals", [DENSITY]: 8900, [MODULUS]: 200 },
  { [MATERIAL]: "Magnesium alloys", [FAMILY]: "Metals", [DENSITY]: 1740, [MODULUS]: 45 },
  { [MATERIAL]: "Lead alloys", [FAMILY]: "Metals", [DENSITY]: 11340, [MODULUS]: 16 },
  { [MATERIAL]: "Beryllium", [FAMILY]: "Metals", [DENSITY]: 1850, [MODULUS]: 290 },
  { [MATERIAL]: "Cast iron", [FAMILY]: "Metals", [DENSITY]: 7900, [MODULUS]: 215 },
  { [MATERIAL]: "Tungsten alloys", [FAMILY]: "Metals", [DENSITY]: 19300, [MODULUS]: 400 },
  { [MATERIAL]: "Brass", [FAMILY]: "Metals", [DENSITY]: 8400, [MODULUS]: 130 },
  { [MATERIAL]: "Titanium (cp)", [FAMILY]: "Metals", [DENSITY]: 4500, [MODULUS]: 105 },
  { [MATERIAL]: "Alumina", [FAMILY]: "Ceramics", [DENSITY]: 3900, [MODULUS]: 380 },
  { [MATERIAL]: "Silicon carbide", [FAMILY]: "Ceramics", [DENSITY]: 3200, [MODULUS]: 410 },
  { [MATERIAL]: "Silicon nitride", [FAMILY]: "Ceramics", [DENSITY]: 3200, [MODULUS]: 310 },
  { [MATERIAL]: "Borosilicate glass", [FAMILY]: "Ceramics", [DENSITY]: 2500, [MODULUS]: 70 },
  { [MATERIAL]: "Concrete", [FAMILY]: "Ceramics", [DENSITY]: 2400, [MODULUS]: 30 },
  { [MATERIAL]: "Zirconia", [FAMILY]: "Ceramics", [DENSITY]: 5600, [MODULUS]: 200 },
  { [MATERIAL]: "Boron carbide", [FAMILY]: "Ceramics", [DENSITY]: 2500, [MODULUS]: 445 },
  { [MATERIAL]: "Soda-lime glass", [FAMILY]: "Ceramics", [DENSITY]: 2600, [MODULUS]: 72 },
  { [MATERIAL]: "Aluminium nitride", [FAMILY]: "Ceramics", [DENSITY]: 3500, [MODULUS]: 350 },
  { [MATERIAL]: "HDPE", [FAMILY]: "Polymers", [DENSITY]: 950, [MODULUS]: 1.0 },
  { [MATERIAL]: "PVC", [FAMILY]: "Polymers", [DENSITY]: 1400, [MODULUS]: 2.5 },
  { [MATERIAL]: "Nylon", [FAMILY]: "Polymers", [DENSITY]: 1140, [MODULUS]: 3.0 },
  { [MATERIAL]: "PTFE", [FAMILY]: "Polymers", [DENSITY]: 2200, [MODULUS]: 0.5 },
  { [MATERIAL]: "Polycarbonate", [FAMILY]: "Polymers", [DENSITY]: 1200, [MODULUS]: 2.3 },
  { [MATERIAL]: "Epoxy", [FAMILY]: "Polymers", [DENSITY]: 1200, [MODULUS]: 3.5 },
  { [MATERIAL]: "Polypropylene", [FAMILY]: "Polymers", [DENSITY]: 910, [MODULUS]: 1.3 },
  { [MATERIAL]: "ABS", [FAMILY]: "Polymers", [DENSITY]: 1050, [MODULUS]: 2.0 },
  { [MATERIAL]: "PMMA", [FAMILY]: "Polymers", [DENSITY]: 1300, [MODULUS]: 1.8 },
  { [MATERIAL]: "PET", [FAMILY]: "Polymers", [DENSITY]: 1350, [MODULUS]: 3.0 },
  { [MATERIAL]: "LDPE", [FAMILY]: "Polymers", [DENSITY]: 920, [MODULUS]: 0.2 },
  { [MATERIAL]: "CFRP unidirectional", [FAMILY]: "Composites", [DENSITY]: 1550, [MODULUS]: 140 },
  { [MATERIAL]: "GFRP", [FAMILY]: "Composites", [DENSITY]: 1750, [MODULUS]: 40 },
  { [MATERIAL]: "Kevlar / epoxy", [FAMILY]: "Composites", [DENSITY]: 1400, [MODULUS]: 75 },
  { [MATERIAL]: "Al / SiC MMC", [FAMILY]: "Composites", [DENSITY]: 2700, [MODULUS]: 100 },
  { [MATERIAL]: "CFRP quasi-isotropic", [FAMILY]: "Composites", [DENSITY]: 1600, [MODULUS]: 80 },
  { [MATERIAL]: "GFRP woven", [FAMILY]: "Composites", [DENSITY]: 1800, [MODULUS]: 55 },
  { [MATERIAL]: "CFRP random", [FAMILY]: "Composites", [DENSITY]: 1500, [MODULUS]: 120 },
  { [MATERIAL]: "Natural rubber", [FAMILY]: "Elastomers", [DENSITY]: 930, [MODULUS]: 0.002 },
  { [MATERIAL]: "Neoprene", [FAMILY]: "Elastomers", [DENSITY]: 1250, [MODULUS]: 0.01 },
  { [MATERIAL]: "Silicone rubber", [FAMILY]: "Elastomers", [DENSITY]: 1200, [MODULUS]: 0.007 },
  { [MATERIAL]: "Polyurethane elastomer", [FAMILY]: "Elastomers", [DENSITY]: 1050, [MODULUS]: 0.04 },
  { [MATERIAL]: "Soft rubber", [FAMILY]: "Elastomers", [DENSITY]: 1000, [MODULUS]: 0.002 },
  { [MATERIAL]: "EPDM", [FAMILY]: "Elastomers", [DENSITY]: 1100, [MODULUS]: 0.02 },
  { [MATERIAL]: "Oak", [FAMILY]: "Natural", [DENSITY]: 700, [MODULUS]: 12 },
  { [MATERIAL]: "Pine", [FAMILY]: "Natural", [DENSITY]: 550, [MODULUS]: 9 },
  { [MATERIAL]: "Bamboo", [FAMILY]: "Natural", [DENSITY]: 650, [MODULUS]: 15 },
  { [MATERIAL]: "Cork", [FAMILY]: "Natural", [DENSITY]: 120, [MODULUS]: 0.02 },
  { [MATERIAL]: "Cortical bone", [FAMILY]: "Natural", [DENSITY]: 2000, [MODULUS]: 20 },
  { [MATERIAL]: "Nacre / shell", [FAMILY]: "Natural", [DENSITY]: 2600, [MODULUS]: 60 },
  { [MATERIAL]: "Balsa", [FAMILY]: "Natural", [DENSITY]: 150, [MODULUS]: 3 },
  { [MATERIAL]: "Polystyrene foam", [FAMILY]: "Foams", [DENSITY]: 25, [MODULUS]: 0.003 },
  { [MATERIAL]: "Polyurethane foam", [FAMILY]: "Foams", [DENSITY]: 30, [MODULUS]: 0.001 },
  { [MATERIAL]: "Aluminium foam", [FAMILY]: "Foams", [DENSITY]: 300, [MODULUS]: 2.0 },
  { [MATERIAL]: "Ceramic foam", [FAMILY]: "Foams", [DENSITY]: 400, [MODULUS]: 1.0 },
  { [MATERIAL]: "Cork foam", [FAMILY]: "Foams", [DENSITY]: 50, [MODULUS]: 0.005 },
];

// Plot: reads only data and the constants above
const families = [...new Set(data.map((d) => d[FAMILY]))];
const familyPts = families.map((f) =>
  data.filter((d) => d[FAMILY] === f && d[DENSITY] > 0 && d[MODULUS] > 0).map((d) => [d[DENSITY], d[MODULUS]])
);
const hullData = familyPts.map((pts) => buildPaddedHull(pts, HULL_PAD));

// Log-centroid per family for label placement
const logCentroids = familyPts.map((pts) => {
  const lx = pts.reduce((s, p) => s + Math.log10(p[0]), 0) / pts.length;
  const ly = pts.reduce((s, p) => s + Math.log10(p[1]), 0) / pts.length;
  return [Math.pow(10, lx), Math.pow(10, ly)];
});

// Axis limits end just beyond the family regions
const hullX = hullData.flat().map((p) => p[0]);
const hullY = hullData.flat().map((p) => p[1]);
const xMin = niceStep(Math.min(...hullX), false), xMax = niceStep(Math.max(...hullX), true);
const yMin = niceStep(Math.min(...hullY), false), yMax = niceStep(Math.max(...hullY), true);

// Family-name label sizes (half width, half height incl. chip padding and a clearance margin)
const labelFont = "bold 22px sans-serif";
const measureCtx = document.createElement("canvas").getContext("2d");
measureCtx.font = labelFont;
const labelBoxes = families.map((f) => [measureCtx.measureText(f).width / 2 + 8 + 3, 13 + 2 + 3]);
let labelPos = null;

// Guide lines: E = (M·ρ)², clipped to the axis box
const guideLines = GUIDE_INDICES.map((M) => {
  const rhoLo = Math.max(xMin, Math.sqrt(yMin) / M);
  const rhoHi = Math.min(xMax, Math.sqrt(yMax) / M);
  return [rhoLo, rhoHi].map((rho) => [rho, Math.pow(M * rho, 2)]);
});
const sciLabel = (M) => {
  const e = Math.floor(Math.log10(M));
  const sup = String(e).replace("-", "⁻").replace(/\d/g, (c) => "⁰¹²³⁴⁵⁶⁷⁸⁹"[c]);
  return `E½/ρ = ${+(M / Math.pow(10, e)).toFixed(1)}×10${sup} GPa½·m³/kg`;
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "scatter-ashby-material · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },

  grid: { left: 110, right: 60, top: 80, bottom: 80 },

  xAxis: {
    type: "log",
    name: DENSITY,
    nameLocation: "middle",
    nameGap: 36,
    min: xMin,
    max: xMax,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },

  yAxis: {
    type: "log",
    name: MODULUS,
    nameLocation: "middle",
    nameGap: 72,
    min: yMin,
    max: yMax,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: [
    // Hull regions + family labels (custom series, one render per family)
    {
      type: "custom",
      silent: true,
      legendHoverLink: false,
      renderItem(params, api) {
        const fi = params.dataIndex;
        const col = t.palette[fi % t.palette.length];
        const pixPoly = hullData[fi].map((p) => api.coord([p[0], p[1]]));
        if (!labelPos) {
          const cs = params.coordSys;
          labelPos = placeLabels(
            hullData.map((h) => h.map((p) => api.coord(p))),
            familyPts.flat().map((p) => api.coord(p)),
            logCentroids.map((c) => api.coord(c)),
            labelBoxes,
            { x0: cs.x, x1: cs.x + cs.width, y0: cs.y, y1: cs.y + cs.height },
            9
          );
        }
        const [cx, cy] = labelPos[fi];
        return {
          type: "group",
          children: [
            {
              type: "polygon",
              transition: [],
              shape: { points: pixPoly },
              style: { fill: hexToRgba(col, 0.22), stroke: col, lineWidth: 2.5, lineJoin: "round" },
            },
            {
              type: "text",
              style: {
                text: families[fi],
                x: cx,
                y: cy,
                textAlign: "center",
                textVerticalAlign: "middle",
                font: labelFont,
                fill: col,
                backgroundColor: t.pageBg,
                padding: [2, 8],
                borderRadius: 4,
              },
            },
          ],
        };
      },
      data: logCentroids,
      z: 1,
    },

    // Scatter series per family
    ...families.map((f, fi) => ({
      type: "scatter",
      name: f,
      data: data
        .filter((d) => d[FAMILY] === f && d[DENSITY] > 0 && d[MODULUS] > 0)
        .map((d) => {
          const tag = LANDMARKS[d[MATERIAL]];
          const value = [d[DENSITY], d[MODULUS]];
          return tag
            ? { value, label: { show: true, formatter: tag[0], position: tag[1], distance: 8, color: t.inkSoft, fontSize: 14 } }
            : value;
        }),
      symbolSize: 12,
      itemStyle: { color: t.palette[fi % t.palette.length], opacity: 0.9, borderColor: t.pageBg, borderWidth: 1 },
      z: 3,
    })),

    // Guide lines of constant E^(1/2)/ρ, each labeled at its upper end
    ...guideLines.map((pts, i) => ({
      type: "line",
      name: `guide-${i}`,
      data: [
        pts[0],
        {
          value: [GUIDE_LABEL_RHO, Math.pow(GUIDE_INDICES[i] * GUIDE_LABEL_RHO, 2)],
          label: {
            show: true,
            formatter: sciLabel(GUIDE_INDICES[i]),
            position: "right",
            align: "left",
            offset: [10, -4],
            color: t.inkSoft,
            fontSize: 14,
            fontStyle: "italic",
          },
        },
        pts[1],
      ],
      symbol: "circle",
      symbolSize: 0,
      silent: true,
      legendHoverLink: false,
      lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5, opacity: 0.55 },
      z: 2,
    })),
  ],
});
