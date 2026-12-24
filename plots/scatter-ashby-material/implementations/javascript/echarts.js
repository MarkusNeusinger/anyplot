// anyplot.ai
// scatter-ashby-material: Ashby Material Selection Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const HULL_PAD = 0.2; // convex-hull padding, in decades of log10
const GUIDE_INDICES = [3e-5, 3e-4]; // constant E^½/ρ lines, E = (M·ρ)², E in GPa and ρ in kg/m³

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

// Pixel-space label placement: the spot inside the region (when one fits) whose chip stays
// clearest of every marker and of the labels already placed; ties go to the spot nearest the centroid
function placeLabel(w, h, home, ptsPx, polyPx, placed, area) {
  const inside = (x, y) => {
    let c = false;
    for (let i = 0, j = polyPx.length - 1; i < polyPx.length; j = i++) {
      const [xi, yi] = polyPx[i], [xj, yj] = polyPx[j];
      if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
    }
    return c;
  };
  const clearance = (x, y) => {
    let m = 60;
    for (const [px, py] of ptsPx) {
      const dx = Math.max(Math.abs(px - x) - w / 2, 0), dy = Math.max(Math.abs(py - y) - h / 2, 0);
      m = Math.min(m, Math.hypot(dx, dy) - 9);
    }
    return m;
  };
  const free = (x, y) =>
    placed.every((b) => Math.abs(b[0] - x) > (b[2] + w) / 2 + 6 || Math.abs(b[1] - y) > (b[3] + h) / 2 + 6);
  const xs = polyPx.map((p) => p[0]), ys = polyPx.map((p) => p[1]);
  let best = null;
  for (let x = Math.min(...xs); x <= Math.max(...xs); x += 6) {
    for (let y = Math.min(...ys); y <= Math.max(...ys); y += 6) {
      if (x - w / 2 < area.x + 4 || x + w / 2 > area.x + area.width - 4) continue;
      if (y - h / 2 < area.y + 4 || y + h / 2 > area.y + area.height - 4) continue;
      const fits = [[-1, -1], [1, -1], [-1, 1], [1, 1]].every(([a, b]) => inside(x + (a * w) / 2, y + (b * h) / 2));
      if (!free(x, y)) continue;
      const score = Math.min(clearance(x, y), 12) + (fits ? 100 : 0) - Math.hypot(x - home[0], y - home[1]) / 400;
      if (!best || score > best.score) best = { score, x, y };
    }
  }
  return best ? [best.x, best.y] : home;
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
  { [MATERIAL]: "LDPE", [FAMILY]: "Polymers", [DENSITY]: 1100, [MODULUS]: 0.8 },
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

// Axis limits from the padded regions, so every outline sits inside the axes with room to spare
const hullX = hullData.flat().map((p) => p[0]);
const hullY = hullData.flat().map((p) => p[1]);
const round2 = (v) => Number(v.toPrecision(2));
const decade = (v, up) => Math.pow(10, (up ? Math.ceil : Math.floor)(Math.log10(v)));
const xMin = decade(Math.min(...hullX) / 1.2, false), xMax = round2(Math.max(...hullX) * 1.5);
const yMin = decade(Math.min(...hullY) / 1.5, false), yMax = decade(Math.max(...hullY) * 1.5, true);

// Guide lines: E = (M·ρ)², clipped to the axis box
const guideLines = GUIDE_INDICES.map((M) => {
  const rhoLo = Math.max(xMin, Math.sqrt(yMin) / M);
  const rhoHi = Math.min(xMax, Math.sqrt(yMax) / M);
  return [rhoLo, rhoHi].map((rho) => [rho, Math.pow(M * rho, 2)]);
});
const sciLabel = (M) => {
  const e = Math.floor(Math.log10(M));
  const sup = String(e).replace("-", "⁻").replace(/\d/g, (c) => "⁰¹²³⁴⁵⁶⁷⁸⁹"[c]);
  return `E^½/ρ = ${+(M / Math.pow(10, e)).toFixed(1)}×10${sup}`;
};

const placedLabels = [];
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

  legend: {
    data: families,
    bottom: 14,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 14,
    itemHeight: 14,
    itemGap: 20,
  },

  grid: { left: 110, right: 60, top: 80, bottom: 110 },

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
    // Hull regions: a translucent fill plus a solid outline in the family color, clipped to the axes
    {
      type: "custom",
      silent: true,
      clip: true,
      legendHoverLink: false,
      renderItem(params, api) {
        const fi = params.dataIndex;
        const col = t.palette[fi % t.palette.length];
        const points = hullData[fi].map((p) => api.coord([p[0], p[1]]));
        return {
          type: "group",
          children: [
            { type: "polygon", transition: [], shape: { points }, style: { fill: col, opacity: 0.24 } },
            {
              type: "polygon",
              transition: [],
              shape: { points },
              style: { fill: "none", stroke: col, lineWidth: 3.5, lineJoin: "round" },
            },
          ],
        };
      },
      data: logCentroids,
      z: 1,
    },

    // Family labels: placed clear of every marker and above them
    {
      type: "custom",
      silent: true,
      legendHoverLink: false,
      renderItem(params, api) {
        const fi = params.dataIndex;
        if (fi === 0) placedLabels.length = 0;
        const col = t.palette[fi % t.palette.length];
        const w = families[fi].length * 14 + 24, h = 34;
        const ptsPx = familyPts.flat().map((p) => api.coord(p));
        const polyPx = hullData[fi].map((p) => api.coord(p));
        const [lx, ly] = placeLabel(w, h, api.coord(logCentroids[fi]), ptsPx, polyPx, placedLabels, params.coordSys);
        placedLabels.push([lx, ly, w, h]);
        return {
          type: "text",
          style: {
            text: families[fi],
            x: lx,
            y: ly,
            textAlign: "center",
            textVerticalAlign: "middle",
            font: "bold 22px sans-serif",
            fill: col,
            backgroundColor: t.pageBg,
            padding: [2, 8],
            borderRadius: 4,
          },
        };
      },
      data: logCentroids,
      z: 4,
    },

    // Scatter series per family
    ...families.map((f, fi) => ({
      type: "scatter",
      name: f,
      data: familyPts[fi],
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
          value: pts[1],
          label: {
            show: true,
            formatter: sciLabel(GUIDE_INDICES[i]),
            position: "top",
            align: "right",
            offset: [-6, 0],
            color: t.inkSoft,
            fontSize: 14,
            fontStyle: "italic",
          },
        },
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
