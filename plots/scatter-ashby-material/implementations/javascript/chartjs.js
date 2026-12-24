// anyplot.ai
// scatter-ashby-material: Ashby Material Selection Chart
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24

const t = window.ANYPLOT_TOKENS; // Imprint palette + theme chrome tokens

// Columns: set these to your data's column names
const MATERIAL = "Material"; // role: material
const FAMILY = "Material family"; // role: family
const DENSITY = "Density (kg/m³)"; // role: property_x
const MODULUS = "Young's Modulus (GPa)"; // role: property_y
const LANDMARK = "Landmark"; // role: landmark

// Constants
const REGION_PAD = 16; // px from a marker centre to its region edge: marker radius 9 plus a 7 px margin
const GUIDE_INDEXES = [1, 25]; // E/ρ guide lines in MJ/kg (E in GPa, ρ in kg/m³: E = k·ρ/1000)
// Side of each family's envelope where its name sits (clear of points and other regions)
// Side of its point where each landmark material's name sits
const LANDMARK_SIDE = { "Mild steel": "above", "Aluminium 6061": "left", "Titanium Ti-6Al-4V": "left", "CFRP unidirectional": "left", PMMA: "below", Balsa: "left", Cork: "right" };
const LABEL_SIDE = { Metals: "right", Ceramics: "top", Polymers: "bottom", Composites: "bottom", Elastomers: "right", Foams: "left", Natural: "top" };

// Data: replace this block with your own records, one object per row
const data = [
  { [MATERIAL]: "Mild steel", [FAMILY]: "Metals", [DENSITY]: 7900, [MODULUS]: 200, [LANDMARK]: true },
  { [MATERIAL]: "Stainless steel 304", [FAMILY]: "Metals", [DENSITY]: 7850, [MODULUS]: 210, [LANDMARK]: false },
  { [MATERIAL]: "Tool steel", [FAMILY]: "Metals", [DENSITY]: 7800, [MODULUS]: 190, [LANDMARK]: false },
  { [MATERIAL]: "Aluminium 6061", [FAMILY]: "Metals", [DENSITY]: 2700, [MODULUS]: 70, [LANDMARK]: true },
  { [MATERIAL]: "Aluminium 7075", [FAMILY]: "Metals", [DENSITY]: 2710, [MODULUS]: 69, [LANDMARK]: false },
  { [MATERIAL]: "Titanium Ti-6Al-4V", [FAMILY]: "Metals", [DENSITY]: 4500, [MODULUS]: 115, [LANDMARK]: true },
  { [MATERIAL]: "Nickel", [FAMILY]: "Metals", [DENSITY]: 8900, [MODULUS]: 200, [LANDMARK]: false },
  { [MATERIAL]: "Copper", [FAMILY]: "Metals", [DENSITY]: 8940, [MODULUS]: 120, [LANDMARK]: false },
  { [MATERIAL]: "Magnesium AZ31", [FAMILY]: "Metals", [DENSITY]: 1740, [MODULUS]: 45, [LANDMARK]: false },
  { [MATERIAL]: "Brass", [FAMILY]: "Metals", [DENSITY]: 8440, [MODULUS]: 105, [LANDMARK]: false },
  { [MATERIAL]: "Cast iron", [FAMILY]: "Metals", [DENSITY]: 7150, [MODULUS]: 200, [LANDMARK]: false },
  { [MATERIAL]: "Tungsten", [FAMILY]: "Metals", [DENSITY]: 19300, [MODULUS]: 400, [LANDMARK]: false },
  { [MATERIAL]: "Silicon carbide", [FAMILY]: "Ceramics", [DENSITY]: 3200, [MODULUS]: 380, [LANDMARK]: false },
  { [MATERIAL]: "Silicon nitride", [FAMILY]: "Ceramics", [DENSITY]: 3500, [MODULUS]: 300, [LANDMARK]: false },
  { [MATERIAL]: "Soda-lime glass", [FAMILY]: "Ceramics", [DENSITY]: 2600, [MODULUS]: 76, [LANDMARK]: false },
  { [MATERIAL]: "Alumina", [FAMILY]: "Ceramics", [DENSITY]: 3900, [MODULUS]: 400, [LANDMARK]: false },
  { [MATERIAL]: "Boron carbide", [FAMILY]: "Ceramics", [DENSITY]: 2200, [MODULUS]: 400, [LANDMARK]: false },
  { [MATERIAL]: "Zirconia", [FAMILY]: "Ceramics", [DENSITY]: 5900, [MODULUS]: 200, [LANDMARK]: false },
  { [MATERIAL]: "Mullite", [FAMILY]: "Ceramics", [DENSITY]: 2500, [MODULUS]: 310, [LANDMARK]: false },
  { [MATERIAL]: "Spinel", [FAMILY]: "Ceramics", [DENSITY]: 3800, [MODULUS]: 340, [LANDMARK]: false },
  { [MATERIAL]: "Titanium carbide", [FAMILY]: "Ceramics", [DENSITY]: 4900, [MODULUS]: 450, [LANDMARK]: false },
  { [MATERIAL]: "Aluminium nitride", [FAMILY]: "Ceramics", [DENSITY]: 3300, [MODULUS]: 330, [LANDMARK]: false },
  { [MATERIAL]: "Beryllium oxide", [FAMILY]: "Ceramics", [DENSITY]: 2900, [MODULUS]: 420, [LANDMARK]: false },
  { [MATERIAL]: "Magnesia", [FAMILY]: "Ceramics", [DENSITY]: 3300, [MODULUS]: 250, [LANDMARK]: false },
  { [MATERIAL]: "HDPE", [FAMILY]: "Polymers", [DENSITY]: 950, [MODULUS]: 1.0, [LANDMARK]: false },
  { [MATERIAL]: "Polypropylene", [FAMILY]: "Polymers", [DENSITY]: 905, [MODULUS]: 1.5, [LANDMARK]: false },
  { [MATERIAL]: "PVC", [FAMILY]: "Polymers", [DENSITY]: 1300, [MODULUS]: 1.3, [LANDMARK]: false },
  { [MATERIAL]: "Polystyrene", [FAMILY]: "Polymers", [DENSITY]: 1400, [MODULUS]: 3.5, [LANDMARK]: false },
  { [MATERIAL]: "LDPE", [FAMILY]: "Polymers", [DENSITY]: 920, [MODULUS]: 0.2, [LANDMARK]: false },
  { [MATERIAL]: "UHMWPE", [FAMILY]: "Polymers", [DENSITY]: 960, [MODULUS]: 1.7, [LANDMARK]: false },
  { [MATERIAL]: "Nylon 66", [FAMILY]: "Polymers", [DENSITY]: 1200, [MODULUS]: 4.5, [LANDMARK]: false },
  { [MATERIAL]: "PMMA", [FAMILY]: "Polymers", [DENSITY]: 1350, [MODULUS]: 2.5, [LANDMARK]: true },
  { [MATERIAL]: "ABS", [FAMILY]: "Polymers", [DENSITY]: 1150, [MODULUS]: 1.2, [LANDMARK]: false },
  { [MATERIAL]: "Polycarbonate", [FAMILY]: "Polymers", [DENSITY]: 1250, [MODULUS]: 3.2, [LANDMARK]: false },
  { [MATERIAL]: "PET", [FAMILY]: "Polymers", [DENSITY]: 1380, [MODULUS]: 2.9, [LANDMARK]: false },
  { [MATERIAL]: "Polyacetal", [FAMILY]: "Polymers", [DENSITY]: 1410, [MODULUS]: 2.8, [LANDMARK]: false },
  { [MATERIAL]: "GFRP woven", [FAMILY]: "Composites", [DENSITY]: 1900, [MODULUS]: 25, [LANDMARK]: false },
  { [MATERIAL]: "CFRP quasi-isotropic", [FAMILY]: "Composites", [DENSITY]: 1550, [MODULUS]: 70, [LANDMARK]: false },
  { [MATERIAL]: "CFRP unidirectional", [FAMILY]: "Composites", [DENSITY]: 1600, [MODULUS]: 135, [LANDMARK]: true },
  { [MATERIAL]: "GFRP unidirectional", [FAMILY]: "Composites", [DENSITY]: 1950, [MODULUS]: 40, [LANDMARK]: false },
  { [MATERIAL]: "CFRP woven", [FAMILY]: "Composites", [DENSITY]: 1570, [MODULUS]: 60, [LANDMARK]: false },
  { [MATERIAL]: "Kevlar epoxy", [FAMILY]: "Composites", [DENSITY]: 1380, [MODULUS]: 50, [LANDMARK]: false },
  { [MATERIAL]: "GFRP chopped", [FAMILY]: "Composites", [DENSITY]: 1800, [MODULUS]: 15, [LANDMARK]: false },
  { [MATERIAL]: "Aramid woven", [FAMILY]: "Composites", [DENSITY]: 1400, [MODULUS]: 30, [LANDMARK]: false },
  { [MATERIAL]: "Basalt fibre", [FAMILY]: "Composites", [DENSITY]: 2000, [MODULUS]: 35, [LANDMARK]: false },
  { [MATERIAL]: "Carbon-carbon", [FAMILY]: "Composites", [DENSITY]: 1750, [MODULUS]: 100, [LANDMARK]: false },
  { [MATERIAL]: "Boron epoxy", [FAMILY]: "Composites", [DENSITY]: 2000, [MODULUS]: 200, [LANDMARK]: false },
  { [MATERIAL]: "Natural rubber", [FAMILY]: "Elastomers", [DENSITY]: 1000, [MODULUS]: 0.002, [LANDMARK]: false },
  { [MATERIAL]: "Silicone rubber", [FAMILY]: "Elastomers", [DENSITY]: 1100, [MODULUS]: 0.005, [LANDMARK]: false },
  { [MATERIAL]: "Neoprene", [FAMILY]: "Elastomers", [DENSITY]: 1050, [MODULUS]: 0.003, [LANDMARK]: false },
  { [MATERIAL]: "Butyl rubber", [FAMILY]: "Elastomers", [DENSITY]: 950, [MODULUS]: 0.008, [LANDMARK]: false },
  { [MATERIAL]: "EPDM", [FAMILY]: "Elastomers", [DENSITY]: 1150, [MODULUS]: 0.001, [LANDMARK]: false },
  { [MATERIAL]: "Polyurethane elastomer", [FAMILY]: "Elastomers", [DENSITY]: 1080, [MODULUS]: 0.004, [LANDMARK]: false },
  { [MATERIAL]: "SBR", [FAMILY]: "Elastomers", [DENSITY]: 1020, [MODULUS]: 0.006, [LANDMARK]: false },
  { [MATERIAL]: "Nitrile rubber", [FAMILY]: "Elastomers", [DENSITY]: 980, [MODULUS]: 0.01, [LANDMARK]: false },
  { [MATERIAL]: "Fluoroelastomer", [FAMILY]: "Elastomers", [DENSITY]: 1070, [MODULUS]: 0.003, [LANDMARK]: false },
  { [MATERIAL]: "Polyurethane foam", [FAMILY]: "Foams", [DENSITY]: 30, [MODULUS]: 0.001, [LANDMARK]: false },
  { [MATERIAL]: "Polystyrene foam", [FAMILY]: "Foams", [DENSITY]: 80, [MODULUS]: 0.01, [LANDMARK]: false },
  { [MATERIAL]: "PVC foam", [FAMILY]: "Foams", [DENSITY]: 150, [MODULUS]: 0.05, [LANDMARK]: false },
  { [MATERIAL]: "Phenolic foam", [FAMILY]: "Foams", [DENSITY]: 200, [MODULUS]: 0.1, [LANDMARK]: false },
  { [MATERIAL]: "Polyethylene foam", [FAMILY]: "Foams", [DENSITY]: 60, [MODULUS]: 0.005, [LANDMARK]: false },
  { [MATERIAL]: "Melamine foam", [FAMILY]: "Foams", [DENSITY]: 120, [MODULUS]: 0.03, [LANDMARK]: false },
  { [MATERIAL]: "Foam glass", [FAMILY]: "Foams", [DENSITY]: 50, [MODULUS]: 0.003, [LANDMARK]: false },
  { [MATERIAL]: "Epoxy foam", [FAMILY]: "Foams", [DENSITY]: 250, [MODULUS]: 0.15, [LANDMARK]: false },
  { [MATERIAL]: "Aluminium foam", [FAMILY]: "Foams", [DENSITY]: 100, [MODULUS]: 0.02, [LANDMARK]: false },
  { [MATERIAL]: "Balsa", [FAMILY]: "Natural", [DENSITY]: 150, [MODULUS]: 3, [LANDMARK]: true },
  { [MATERIAL]: "Pine", [FAMILY]: "Natural", [DENSITY]: 520, [MODULUS]: 9, [LANDMARK]: false },
  { [MATERIAL]: "Oak", [FAMILY]: "Natural", [DENSITY]: 750, [MODULUS]: 11, [LANDMARK]: false },
  { [MATERIAL]: "Spruce", [FAMILY]: "Natural", [DENSITY]: 450, [MODULUS]: 9.5, [LANDMARK]: false },
  { [MATERIAL]: "Cork", [FAMILY]: "Natural", [DENSITY]: 180, [MODULUS]: 0.03, [LANDMARK]: true },
  { [MATERIAL]: "Bamboo", [FAMILY]: "Natural", [DENSITY]: 700, [MODULUS]: 18, [LANDMARK]: false },
  { [MATERIAL]: "Maple", [FAMILY]: "Natural", [DENSITY]: 700, [MODULUS]: 10, [LANDMARK]: false },
  { [MATERIAL]: "Ash", [FAMILY]: "Natural", [DENSITY]: 680, [MODULUS]: 12, [LANDMARK]: false },
  { [MATERIAL]: "Cedar", [FAMILY]: "Natural", [DENSITY]: 380, [MODULUS]: 7, [LANDMARK]: false },
  { [MATERIAL]: "Plywood", [FAMILY]: "Natural", [DENSITY]: 600, [MODULUS]: 8, [LANDMARK]: false },
];

// Plot
const families = [...new Set(data.map((d) => d[FAMILY]))].map((name, i) => ({
  name,
  color: t.palette[i],
  data: data.filter((d) => d[FAMILY] === name).map((d) => ({ x: d[DENSITY], y: d[MODULUS], material: d[MATERIAL], landmark: d[LANDMARK] === true })),
}));
const allX = data.map((d) => d[DENSITY]);
const allY = data.map((d) => d[MODULUS]);
const xMin = 10 ** Math.floor(Math.log10(Math.min(...allX)));
const xMax = Math.max(...allX) * 1.6;
const yMin = Math.min(...allY) / 2;
const yMax = Math.max(...allY) * 2.5;

// Keep the 1-3-10 tick labels of a log axis
const logTick = (v) => {
  const m = v / 10 ** Math.floor(Math.log10(v));
  return Math.abs(m - 1) < 1e-6 || Math.abs(m - 3) < 1e-6 ? v.toLocaleString("en-US") : null;
};

// Guide line E/ρ = k: E[GPa] = k[MJ/kg] · ρ / 1000, a slope-1 line on log-log axes
const guideLineData = (k) => [xMin, xMax].map((x) => ({ x, y: (k * x) / 1000 }));

// Cross product for the hull turn test
const cross = (o, a, b) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);

// Andrew's monotone chain: convex hull of pixel-space points
function convexHull(pts) {
  if (pts.length < 3) return pts.slice();
  const sorted = pts.slice().sort((a, b) => a.x - b.x || a.y - b.y);
  const lower = [];
  for (const p of sorted) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
    lower.push(p);
  }
  const upper = [];
  for (let i = sorted.length - 1; i >= 0; i--) {
    const p = sorted[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
    upper.push(p);
  }
  lower.pop();
  upper.pop();
  return lower.concat(upper);
}

// Extreme vertex of a hull along one axis: sign 1 picks the maximum, -1 the minimum
const pick = (hull, key, sign) => hull.reduce((a, b) => (sign * (b[key] - a[key]) > 0 ? b : a));

// Plugin: convex-hull envelopes, family names beside them, guide-line labels
const familyLabelPlugin = {
  id: "familyLabels",
  beforeDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const xScale = chart.scales.x;
    const yScale = chart.scales.y;

    // Each region is the hull stroked with a round, thick line: that grows it by REGION_PAD on every
    // side, so thin or aligned families still read as an area holding their whole markers.
    // Drawn opaque on a scratch canvas, then composited once so overlaps inside one region stay even.
    const dpr = chart.currentDevicePixelRatio || 1;
    const scratch = document.createElement("canvas");
    scratch.width = ctx.canvas.width;
    scratch.height = ctx.canvas.height;
    const sctx = scratch.getContext("2d");
    sctx.scale(dpr, dpr);
    const regions = families.map((family) => {
      const pixelPts = family.data.map((p) => ({ x: xScale.getPixelForValue(p.x), y: yScale.getPixelForValue(p.y) }));
      const hull = convexHull(pixelPts);
      sctx.clearRect(0, 0, scratch.width, scratch.height);
      sctx.beginPath();
      hull.forEach((p, i) => (i ? sctx.lineTo(p.x, p.y) : sctx.moveTo(p.x, p.y)));
      sctx.closePath();
      sctx.fillStyle = family.color;
      sctx.strokeStyle = family.color;
      sctx.lineJoin = "round";
      sctx.lineWidth = 2 * REGION_PAD;
      sctx.fill();
      sctx.stroke();
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.globalAlpha = 0.2;
      ctx.drawImage(scratch, 0, 0);
      ctx.restore();
      // Label anchor: hull vertex pushed out by the padding along its direction from the centre
      const cx = hull.reduce((s, p) => s + p.x, 0) / hull.length;
      const cy = hull.reduce((s, p) => s + p.y, 0) / hull.length;
      const out = hull.map((p) => {
        const d = Math.hypot(p.x - cx, p.y - cy) || 1;
        return { x: p.x + ((p.x - cx) / d) * REGION_PAD, y: p.y + ((p.y - cy) / d) * REGION_PAD };
      });
      return { family, expanded: out };
    });

    regions.forEach(({ family, expanded }) => {
      ctx.save();
      // Name beside the envelope, anchored at its extreme vertex on the chosen side
      const side = LABEL_SIDE[family.name] || "top";
      const anchor = { top: pick(expanded, "y", -1), right: pick(expanded, "x", 1), left: pick(expanded, "x", -1), bottom: pick(expanded, "y", 1) }[side];
      ctx.font = "bold 18px sans-serif";
      ctx.fillStyle = family.color;
      ctx.lineJoin = "round";
      ctx.lineWidth = 5;
      ctx.strokeStyle = t.pageBg;
      ctx.textBaseline = "middle";
      let tx = anchor.x;
      let ty = anchor.y;
      if (side === "top") { ctx.textAlign = "center"; ty -= 14; }
      if (side === "bottom") { ctx.textAlign = "center"; ty += 14; }
      if (side === "right") { ctx.textAlign = "left"; tx += 8; }
      if (side === "left") { ctx.textAlign = "right"; tx -= 8; }
      ctx.strokeText(family.name, tx, ty);
      ctx.fillText(family.name, tx, ty);
      ctx.restore();
    });

    // Guide labels follow their line, sitting just above it at the right edge
    GUIDE_INDEXES.forEach((k) => {
      const [a, b] = guideLineData(k).map((p) => ({ x: xScale.getPixelForValue(p.x), y: yScale.getPixelForValue(p.y) }));
      const angle = Math.atan2(b.y - a.y, b.x - a.x);
      ctx.save();
      ctx.translate(b.x - 10, b.y);
      ctx.rotate(angle);
      ctx.font = "italic 14px sans-serif";
      ctx.fillStyle = t.inkSoft;
      ctx.textAlign = "right";
      ctx.textBaseline = "bottom";
      ctx.fillText(`E/ρ = ${k} MJ/kg`, 0, -6);
      ctx.restore();
    });
  },
  // Landmark material names sit beside their points, above the markers
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    ctx.save();
    ctx.font = "14px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.lineJoin = "round";
    ctx.lineWidth = 4;
    ctx.strokeStyle = t.pageBg;
    ctx.textBaseline = "middle";
    families.forEach((family) => {
      family.data.filter((p) => p.landmark).forEach((p) => {
        const side = LANDMARK_SIDE[p.material];
        const below = side === "below" || side === "above";
        const left = side === "left";
        const x = chart.scales.x.getPixelForValue(p.x) + (below ? 0 : left ? -15 : 15);
        const y = chart.scales.y.getPixelForValue(p.y) + (side === "below" ? 24 : side === "above" ? -24 : 0);
        ctx.textAlign = below ? "center" : left ? "right" : "left";
        ctx.strokeText(p.material, x, y);
        ctx.fillText(p.material, x, y);
      });
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const guideColor = t.inkSoft + "55";
const guideDataset = (k, label) => ({
  type: "line",
  label,
  data: guideLineData(k),
  borderColor: guideColor,
  borderWidth: 1.5,
  borderDash: [6, 4],
  pointRadius: 0,
  fill: false,
  tension: 0,
  parsing: false,
});

new Chart(canvas, {
  type: "scatter",
  plugins: [familyLabelPlugin],
  data: {
    datasets: [
      ...GUIDE_INDEXES.map((k, i) => guideDataset(k, "E/ρ guide " + (i + 1))),
      ...families.map((fam) => ({
        label: fam.name,
        data: fam.data,
        backgroundColor: fam.color + "88",
        borderColor: fam.color,
        borderWidth: 1.2,
        pointRadius: 9,
        pointHoverRadius: 11,
        parsing: false,
      })),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "scatter-ashby-material · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "bold" },
        padding: { top: 10, bottom: 18 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: (c) => `${c.raw.material} (${c.dataset.label}): ρ=${c.parsed.x.toLocaleString("en-US")} kg/m³, E=${c.parsed.y} GPa`,
        },
      },
    },
    scales: {
      x: {
        type: "logarithmic",
        min: xMin,
        max: xMax,
        title: { display: true, text: DENSITY, color: t.ink, font: { size: 16, weight: "500" }, padding: { top: 8 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: logTick },
        grid: { color: t.grid },
      },
      y: {
        type: "logarithmic",
        min: yMin,
        max: yMax,
        title: { display: true, text: MODULUS, color: t.ink, font: { size: 16, weight: "500" }, padding: { bottom: 8 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: logTick },
        grid: { color: t.grid },
      },
    },
  },
});
