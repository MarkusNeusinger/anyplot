// anyplot.ai
// scatter-ashby-material: Ashby Material Selection Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS; // Imprint palette + theme chrome tokens

// Columns: set these to your data's column names
const MATERIAL = "Material"; // role: material
const FAMILY = "Material family"; // role: family
const DENSITY = "Density (kg/m³)"; // role: property_x
const MODULUS = "Young's Modulus (GPa)"; // role: property_y

// Constants
const GUIDE_INDEXES = [1, 25]; // E/ρ guide lines in MJ/kg (E in GPa, ρ in kg/m³: E = k·ρ/1000)
// Side of each family's envelope where its name sits (clear of points and other regions)
const LABEL_SIDE = { Metals: "right", Ceramics: "top", Polymers: "right", Composites: "left", Elastomers: "right", Foams: "left", Natural: "left" };

// Data: replace this block with your own records, one object per row
const data = [
  { [MATERIAL]: "Mild steel", [FAMILY]: "Metals", [DENSITY]: 7900, [MODULUS]: 200 },
  { [MATERIAL]: "Stainless steel 304", [FAMILY]: "Metals", [DENSITY]: 7850, [MODULUS]: 210 },
  { [MATERIAL]: "Tool steel", [FAMILY]: "Metals", [DENSITY]: 7800, [MODULUS]: 190 },
  { [MATERIAL]: "Aluminium 6061", [FAMILY]: "Metals", [DENSITY]: 2700, [MODULUS]: 70 },
  { [MATERIAL]: "Aluminium 7075", [FAMILY]: "Metals", [DENSITY]: 2710, [MODULUS]: 69 },
  { [MATERIAL]: "Titanium Ti-6Al-4V", [FAMILY]: "Metals", [DENSITY]: 4500, [MODULUS]: 115 },
  { [MATERIAL]: "Nickel", [FAMILY]: "Metals", [DENSITY]: 8900, [MODULUS]: 130 },
  { [MATERIAL]: "Copper", [FAMILY]: "Metals", [DENSITY]: 8940, [MODULUS]: 120 },
  { [MATERIAL]: "Magnesium AZ31", [FAMILY]: "Metals", [DENSITY]: 1740, [MODULUS]: 45 },
  { [MATERIAL]: "Brass", [FAMILY]: "Metals", [DENSITY]: 8440, [MODULUS]: 105 },
  { [MATERIAL]: "Cast iron", [FAMILY]: "Metals", [DENSITY]: 7150, [MODULUS]: 200 },
  { [MATERIAL]: "Tungsten", [FAMILY]: "Metals", [DENSITY]: 19300, [MODULUS]: 400 },
  { [MATERIAL]: "Silicon carbide", [FAMILY]: "Ceramics", [DENSITY]: 3200, [MODULUS]: 380 },
  { [MATERIAL]: "Silicon nitride", [FAMILY]: "Ceramics", [DENSITY]: 3500, [MODULUS]: 300 },
  { [MATERIAL]: "Soda-lime glass", [FAMILY]: "Ceramics", [DENSITY]: 2600, [MODULUS]: 76 },
  { [MATERIAL]: "Alumina", [FAMILY]: "Ceramics", [DENSITY]: 3900, [MODULUS]: 400 },
  { [MATERIAL]: "Boron carbide", [FAMILY]: "Ceramics", [DENSITY]: 2200, [MODULUS]: 400 },
  { [MATERIAL]: "Zirconia", [FAMILY]: "Ceramics", [DENSITY]: 3000, [MODULUS]: 200 },
  { [MATERIAL]: "Mullite", [FAMILY]: "Ceramics", [DENSITY]: 2500, [MODULUS]: 310 },
  { [MATERIAL]: "Spinel", [FAMILY]: "Ceramics", [DENSITY]: 3800, [MODULUS]: 340 },
  { [MATERIAL]: "Titanium carbide", [FAMILY]: "Ceramics", [DENSITY]: 4200, [MODULUS]: 320 },
  { [MATERIAL]: "Aluminium nitride", [FAMILY]: "Ceramics", [DENSITY]: 3100, [MODULUS]: 170 },
  { [MATERIAL]: "Beryllium oxide", [FAMILY]: "Ceramics", [DENSITY]: 2900, [MODULUS]: 420 },
  { [MATERIAL]: "Magnesia", [FAMILY]: "Ceramics", [DENSITY]: 3300, [MODULUS]: 250 },
  { [MATERIAL]: "HDPE", [FAMILY]: "Polymers", [DENSITY]: 950, [MODULUS]: 2.0 },
  { [MATERIAL]: "Polypropylene", [FAMILY]: "Polymers", [DENSITY]: 1050, [MODULUS]: 3.0 },
  { [MATERIAL]: "PVC", [FAMILY]: "Polymers", [DENSITY]: 1300, [MODULUS]: 1.3 },
  { [MATERIAL]: "Polystyrene", [FAMILY]: "Polymers", [DENSITY]: 1400, [MODULUS]: 3.5 },
  { [MATERIAL]: "LDPE", [FAMILY]: "Polymers", [DENSITY]: 1100, [MODULUS]: 0.8 },
  { [MATERIAL]: "UHMWPE", [FAMILY]: "Polymers", [DENSITY]: 960, [MODULUS]: 1.7 },
  { [MATERIAL]: "Nylon 66", [FAMILY]: "Polymers", [DENSITY]: 1200, [MODULUS]: 4.5 },
  { [MATERIAL]: "PMMA", [FAMILY]: "Polymers", [DENSITY]: 1350, [MODULUS]: 2.5 },
  { [MATERIAL]: "ABS", [FAMILY]: "Polymers", [DENSITY]: 1150, [MODULUS]: 1.2 },
  { [MATERIAL]: "Polycarbonate", [FAMILY]: "Polymers", [DENSITY]: 1250, [MODULUS]: 3.2 },
  { [MATERIAL]: "PET", [FAMILY]: "Polymers", [DENSITY]: 1080, [MODULUS]: 2.1 },
  { [MATERIAL]: "Polyacetal", [FAMILY]: "Polymers", [DENSITY]: 990, [MODULUS]: 1.5 },
  { [MATERIAL]: "GFRP woven", [FAMILY]: "Composites", [DENSITY]: 1600, [MODULUS]: 70 },
  { [MATERIAL]: "CFRP quasi-isotropic", [FAMILY]: "Composites", [DENSITY]: 1800, [MODULUS]: 130 },
  { [MATERIAL]: "CFRP unidirectional", [FAMILY]: "Composites", [DENSITY]: 2000, [MODULUS]: 200 },
  { [MATERIAL]: "GFRP unidirectional", [FAMILY]: "Composites", [DENSITY]: 1750, [MODULUS]: 100 },
  { [MATERIAL]: "CFRP woven", [FAMILY]: "Composites", [DENSITY]: 1900, [MODULUS]: 150 },
  { [MATERIAL]: "Kevlar epoxy", [FAMILY]: "Composites", [DENSITY]: 2100, [MODULUS]: 180 },
  { [MATERIAL]: "GFRP chopped", [FAMILY]: "Composites", [DENSITY]: 1650, [MODULUS]: 80 },
  { [MATERIAL]: "Plywood laminate", [FAMILY]: "Composites", [DENSITY]: 1550, [MODULUS]: 50 },
  { [MATERIAL]: "Aramid woven", [FAMILY]: "Composites", [DENSITY]: 2200, [MODULUS]: 220 },
  { [MATERIAL]: "Basalt fibre", [FAMILY]: "Composites", [DENSITY]: 1700, [MODULUS]: 90 },
  { [MATERIAL]: "Carbon-carbon", [FAMILY]: "Composites", [DENSITY]: 1850, [MODULUS]: 120 },
  { [MATERIAL]: "Boron epoxy", [FAMILY]: "Composites", [DENSITY]: 2050, [MODULUS]: 160 },
  { [MATERIAL]: "Natural rubber", [FAMILY]: "Elastomers", [DENSITY]: 1000, [MODULUS]: 0.002 },
  { [MATERIAL]: "Silicone rubber", [FAMILY]: "Elastomers", [DENSITY]: 1100, [MODULUS]: 0.005 },
  { [MATERIAL]: "Neoprene", [FAMILY]: "Elastomers", [DENSITY]: 1050, [MODULUS]: 0.003 },
  { [MATERIAL]: "Butyl rubber", [FAMILY]: "Elastomers", [DENSITY]: 950, [MODULUS]: 0.008 },
  { [MATERIAL]: "EPDM", [FAMILY]: "Elastomers", [DENSITY]: 1150, [MODULUS]: 0.001 },
  { [MATERIAL]: "Polyurethane elastomer", [FAMILY]: "Elastomers", [DENSITY]: 1080, [MODULUS]: 0.004 },
  { [MATERIAL]: "SBR", [FAMILY]: "Elastomers", [DENSITY]: 1020, [MODULUS]: 0.006 },
  { [MATERIAL]: "Nitrile rubber", [FAMILY]: "Elastomers", [DENSITY]: 980, [MODULUS]: 0.01 },
  { [MATERIAL]: "Fluoroelastomer", [FAMILY]: "Elastomers", [DENSITY]: 1070, [MODULUS]: 0.003 },
  { [MATERIAL]: "Polyurethane foam", [FAMILY]: "Foams", [DENSITY]: 30, [MODULUS]: 0.001 },
  { [MATERIAL]: "Polystyrene foam", [FAMILY]: "Foams", [DENSITY]: 80, [MODULUS]: 0.01 },
  { [MATERIAL]: "PVC foam", [FAMILY]: "Foams", [DENSITY]: 150, [MODULUS]: 0.05 },
  { [MATERIAL]: "Phenolic foam", [FAMILY]: "Foams", [DENSITY]: 200, [MODULUS]: 0.1 },
  { [MATERIAL]: "Polyethylene foam", [FAMILY]: "Foams", [DENSITY]: 60, [MODULUS]: 0.005 },
  { [MATERIAL]: "Melamine foam", [FAMILY]: "Foams", [DENSITY]: 120, [MODULUS]: 0.03 },
  { [MATERIAL]: "Foam glass", [FAMILY]: "Foams", [DENSITY]: 50, [MODULUS]: 0.003 },
  { [MATERIAL]: "Epoxy foam", [FAMILY]: "Foams", [DENSITY]: 250, [MODULUS]: 0.15 },
  { [MATERIAL]: "Aluminium foam", [FAMILY]: "Foams", [DENSITY]: 100, [MODULUS]: 0.02 },
  { [MATERIAL]: "Balsa", [FAMILY]: "Natural", [DENSITY]: 600, [MODULUS]: 10 },
  { [MATERIAL]: "Pine", [FAMILY]: "Natural", [DENSITY]: 800, [MODULUS]: 15 },
  { [MATERIAL]: "Oak", [FAMILY]: "Natural", [DENSITY]: 500, [MODULUS]: 8 },
  { [MATERIAL]: "Spruce", [FAMILY]: "Natural", [DENSITY]: 700, [MODULUS]: 12 },
  { [MATERIAL]: "Cork", [FAMILY]: "Natural", [DENSITY]: 450, [MODULUS]: 6 },
  { [MATERIAL]: "Bamboo", [FAMILY]: "Natural", [DENSITY]: 1100, [MODULUS]: 20 },
  { [MATERIAL]: "Maple", [FAMILY]: "Natural", [DENSITY]: 650, [MODULUS]: 11 },
  { [MATERIAL]: "Ash", [FAMILY]: "Natural", [DENSITY]: 900, [MODULUS]: 17 },
  { [MATERIAL]: "Cedar", [FAMILY]: "Natural", [DENSITY]: 550, [MODULUS]: 9 },
];

// Plot
const families = [...new Set(data.map((d) => d[FAMILY]))].map((name, i) => ({
  name,
  color: t.palette[i],
  data: data.filter((d) => d[FAMILY] === name).map((d) => ({ x: d[DENSITY], y: d[MODULUS], material: d[MATERIAL] })),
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

// Push the hull outward from its centre by `margin` pixels
function expandHull(hull, cx, cy, margin) {
  return hull.map((p) => {
    const dx = p.x - cx;
    const dy = p.y - cy;
    const dist = Math.hypot(dx, dy) || 1;
    return { x: p.x + (dx / dist) * margin, y: p.y + (dy / dist) * margin };
  });
}

// Extreme vertex of a hull along one axis: sign 1 picks the maximum, -1 the minimum
const pick = (hull, key, sign) => hull.reduce((a, b) => (sign * (b[key] - a[key]) > 0 ? b : a));

// Plugin: convex-hull envelopes, family names beside them, guide-line labels
const familyLabelPlugin = {
  id: "familyLabels",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const xScale = chart.scales.x;
    const yScale = chart.scales.y;

    families.forEach((family) => {
      const pixelPts = family.data.map((p) => ({ x: xScale.getPixelForValue(p.x), y: yScale.getPixelForValue(p.y) }));
      const hull = convexHull(pixelPts);
      const cx = hull.reduce((s, p) => s + p.x, 0) / hull.length;
      const cy = hull.reduce((s, p) => s + p.y, 0) / hull.length;
      const expanded = expandHull(hull, cx, cy, 18);

      ctx.save();
      ctx.beginPath();
      ctx.moveTo(expanded[0].x, expanded[0].y);
      for (let i = 1; i < expanded.length; i++) ctx.lineTo(expanded[i].x, expanded[i].y);
      ctx.closePath();
      ctx.fillStyle = family.color + "28";
      ctx.strokeStyle = family.color + "70";
      ctx.lineWidth = 1.5;
      ctx.fill();
      ctx.stroke();

      // Name beside the envelope, anchored at its extreme vertex on the chosen side
      const side = LABEL_SIDE[family.name] || "top";
      const anchor = { top: pick(expanded, "y", -1), right: pick(expanded, "x", 1), left: pick(expanded, "x", -1) }[side];
      ctx.font = "bold 18px sans-serif";
      ctx.fillStyle = family.color;
      ctx.lineJoin = "round";
      ctx.lineWidth = 5;
      ctx.strokeStyle = t.pageBg;
      ctx.textBaseline = "middle";
      let tx = anchor.x;
      let ty = anchor.y;
      if (side === "top") { ctx.textAlign = "center"; ty -= 14; }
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
      ...GUIDE_INDEXES.map((k, i) => guideDataset(k, i === 0 ? "E/ρ guide" : "_guide" + i)),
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
      legend: {
        display: true,
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          boxWidth: 12,
          boxHeight: 12,
          filter: (item) => !(item.text ?? "_").startsWith("_") && item.text !== "E/ρ guide",
        },
      },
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
