// anyplot.ai
// scatter-ashby-material: Ashby Material Selection Chart
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-03

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MATERIAL = "Material";  // role: material
const FAMILY = "Family";  // role: family
const DENSITY = "Density (kg/m³)";  // role: property_x
const MODULUS = "Young's Modulus (GPa)";  // role: property_y

// Constants
const AXIS_X = [10, 30000];  // log-axis limits for density
const AXIS_Y = [0.0005, 1000];  // log-axis limits for modulus
const GUIDE_INDICES = [0.02, 0.004];  // E/ρ guide lines, in GPa per kg/m³ × 1000

// Data: replace this block with your own records, one object per row
const rows = [
  ["Low-carbon steel", "Metals", 7900, 200], ["Stainless steel 304", "Metals", 7850, 210],
  ["Tool steel", "Metals", 7800, 190], ["Aluminum 6061", "Metals", 2700, 70],
  ["Aluminum 7075", "Metals", 2710, 69], ["Titanium Ti-6Al-4V", "Metals", 4500, 115],
  ["Nickel", "Metals", 8900, 130], ["Beryllium copper", "Metals", 8940, 120],
  ["Magnesium AZ31", "Metals", 1740, 45], ["Brass", "Metals", 8440, 105],
  ["Cast iron", "Metals", 7150, 200], ["Tungsten", "Metals", 19300, 400],
  ["Silicon carbide", "Ceramics", 3200, 380], ["Zirconia", "Ceramics", 3500, 300],
  ["Soda-lime glass", "Ceramics", 2600, 76], ["Alumina", "Ceramics", 3900, 400],
  ["Boron carbide", "Ceramics", 2200, 400], ["Porcelain", "Ceramics", 3000, 200],
  ["Mullite", "Ceramics", 2500, 310], ["Tungsten carbide", "Ceramics", 3800, 340],
  ["Titanium carbide", "Ceramics", 4200, 320], ["Magnesia", "Ceramics", 3100, 170],
  ["Beryllia", "Ceramics", 2900, 420], ["Spinel", "Ceramics", 3300, 250],
  ["Polyethylene (HDPE)", "Polymers", 950, 2.0], ["Nylon 66", "Polymers", 1050, 3.0],
  ["PTFE", "Polymers", 1300, 1.3], ["PVC (rigid)", "Polymers", 1400, 3.5],
  ["Polypropylene", "Polymers", 1100, 0.8], ["LDPE", "Polymers", 960, 1.7],
  ["Polycarbonate", "Polymers", 1200, 4.5], ["PET", "Polymers", 1350, 2.5],
  ["ABS", "Polymers", 1150, 1.2], ["Acrylic (PMMA)", "Polymers", 1250, 3.2],
  ["Polystyrene", "Polymers", 1080, 2.1], ["Polypropylene (copolymer)", "Polymers", 990, 1.5],
  ["GFRP (woven)", "Composites", 1600, 70], ["CFRP (quasi-isotropic)", "Composites", 1800, 130],
  ["CFRP (unidirectional)", "Composites", 2000, 200], ["CFRP (woven)", "Composites", 1750, 100],
  ["Kevlar-epoxy", "Composites", 1900, 150], ["Boron-epoxy", "Composites", 2100, 180],
  ["GFRP (unidirectional)", "Composites", 1650, 80], ["Glass-polyester", "Composites", 1550, 50],
  ["Carbon-carbon", "Composites", 2200, 220], ["Aramid-vinylester", "Composites", 1700, 90],
  ["CFRP (high-modulus)", "Composites", 1850, 120], ["Boron-aluminum", "Composites", 2050, 160],
  ["Silicone rubber", "Elastomers", 1000, 0.002], ["Neoprene", "Elastomers", 1100, 0.005],
  ["Natural rubber", "Elastomers", 1050, 0.003], ["Polyurethane rubber", "Elastomers", 950, 0.008],
  ["Butyl rubber", "Elastomers", 1150, 0.001], ["EPDM", "Elastomers", 1080, 0.004],
  ["Nitrile rubber", "Elastomers", 1020, 0.006], ["Hard rubber", "Elastomers", 980, 0.01],
  ["SBR", "Elastomers", 1070, 0.003],
  ["Flexible PU foam", "Foams", 30, 0.001], ["Polyethylene foam", "Foams", 80, 0.01],
  ["Rigid PU foam", "Foams", 150, 0.05], ["Polystyrene foam", "Foams", 200, 0.1],
  ["Cork foam", "Foams", 60, 0.005], ["EVA foam", "Foams", 120, 0.03],
  ["Melamine foam", "Foams", 50, 0.003], ["Aluminum foam", "Foams", 250, 0.15],
  ["PVC foam", "Foams", 100, 0.02],
  ["Balsa", "Natural", 600, 10], ["Oak", "Natural", 800, 15],
  ["Pine", "Natural", 500, 8], ["Beech", "Natural", 700, 12],
  ["Cedar", "Natural", 450, 6], ["Bamboo", "Natural", 1100, 20],
  ["Spruce", "Natural", 650, 11], ["Ash", "Natural", 900, 17],
  ["Cork", "Natural", 550, 9],
];
const data = rows.map(([material, family, density, modulus]) => ({
  [MATERIAL]: material,
  [FAMILY]: family,
  [DENSITY]: density,
  [MODULUS]: modulus,
}));

// Plot: reads only data and the constants above
const familyNames = [...new Set(data.map((d) => d[FAMILY]))];
const families = familyNames.map((name, i) => ({
  name,
  color: t.palette[i],
  data: data.filter((d) => d[FAMILY] === name).map((d) => ({ x: d[DENSITY], y: d[MODULUS] })),
}));

// Log-centroid for label placement
function logCentroid(pts) {
  const lx = pts.map((p) => Math.log10(p.x));
  const ly = pts.map((p) => Math.log10(p.y));
  return {
    x: Math.pow(10, lx.reduce((a, b) => a + b, 0) / lx.length),
    y: Math.pow(10, ly.reduce((a, b) => a + b, 0) / ly.length),
  };
}

// Guide line: E/ρ = k → E = k·ρ / 1000 (slope 1 on log-log axes)
function guideLineData(k, xMin, xMax, steps) {
  const logMin = Math.log10(xMin);
  const logMax = Math.log10(xMax);
  return Array.from({ length: steps + 1 }, (_, i) => {
    const x = Math.pow(10, logMin + (i / steps) * (logMax - logMin));
    return { x, y: (k * x) / 1000 };
  });
}

function cross(o, a, b) {
  return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
}

// Andrew's monotone chain — convex hull of pixel-space points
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

// Expand hull outward from centroid by `margin` pixels for visual padding
function expandHull(hull, cx, cy, margin) {
  return hull.map((p) => {
    const dx = p.x - cx;
    const dy = p.y - cy;
    const dist = Math.sqrt(dx * dx + dy * dy) || 1;
    return { x: p.x + (dx / dist) * margin, y: p.y + (dy / dist) * margin };
  });
}

// Plugin: convex-hull envelopes + family labels + guide-line annotations
const familyLabelPlugin = {
  id: "familyLabels",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const xScale = chart.scales.x;
    const yScale = chart.scales.y;

    // 1. Convex-hull filled regions
    families.forEach((family) => {
      const pixelPts = family.data.map((p) => ({
        x: xScale.getPixelForValue(p.x),
        y: yScale.getPixelForValue(p.y),
      }));
      const hull = convexHull(pixelPts);
      if (hull.length < 2) return;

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
      ctx.restore();
    });

    // 2. Family name pills at log-centroids
    families.forEach((family) => {
      const c = logCentroid(family.data);
      const px = xScale.getPixelForValue(c.x);
      const py = yScale.getPixelForValue(c.y);

      ctx.save();
      ctx.font = "bold 18px sans-serif";
      const metrics = ctx.measureText(family.name);
      const pad = 6;
      const bw = metrics.width + pad * 2;
      const bh = 26 + pad * 2;

      ctx.fillStyle = t.pageBg + "D0";
      ctx.beginPath();
      ctx.roundRect(px - bw / 2, py - bh / 2, bw, bh, 5);
      ctx.fill();

      ctx.fillStyle = family.color;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(family.name, px, py);
      ctx.restore();
    });

    // 3. Label the E/ρ guide lines at a mid-right anchor
    const labelDataX = 12000;
    const glPx = xScale.getPixelForValue(labelDataX);

    ctx.save();
    ctx.font = "italic 13px sans-serif";
    ctx.fillStyle = t.inkSoft + "CC";
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    GUIDE_INDICES.forEach((k) => {
      ctx.fillText(`E/ρ = ${k}`, glPx + 6, yScale.getPixelForValue((k * labelDataX) / 1000) - 4);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const guideColor = t.inkSoft + "55";
const guideDatasets = GUIDE_INDICES.map((k, i) => ({
  type: "line",
  label: i === 0 ? "E/ρ guide" : "_guide" + (i + 1),
  data: guideLineData(k, AXIS_X[0] * 2, AXIS_X[1] * 0.85, 60),
  borderColor: guideColor,
  borderWidth: 1.5,
  borderDash: [6, 4],
  pointRadius: 0,
  fill: false,
  showLine: true,
  tension: 0,
  parsing: false,
}));

new Chart(canvas, {
  type: "scatter",
  plugins: [familyLabelPlugin],
  data: {
    datasets: [
      ...guideDatasets,
      ...families.map((fam) => ({
        label: fam.name,
        data: fam.data,
        backgroundColor: fam.color + "88",
        borderColor: fam.color,
        borderWidth: 1.2,
        pointRadius: 11,
        pointHoverRadius: 13,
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
          filter: (item) => !item.text.startsWith("_") && item.text !== "E/ρ guide",
        },
      },
      tooltip: {
        callbacks: {
          label: (ctx) => `${ctx.dataset.label}: ρ=${ctx.parsed.x.toLocaleString()} kg/m³, E=${ctx.parsed.y} GPa`,
        },
      },
    },
    scales: {
      x: {
        type: "logarithmic",
        min: AXIS_X[0],
        max: AXIS_X[1],
        border: { display: false },
        title: {
          display: true,
          text: DENSITY,
          color: t.ink,
          font: { size: 16, weight: "500" },
          padding: { top: 8 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 13 },
          maxTicksLimit: 8,
          callback: (v) => ([10, 30, 100, 300, 1000, 3000, 10000, 30000].includes(v) ? v.toLocaleString() : null),
        },
        grid: { color: t.grid },
      },
      y: {
        type: "logarithmic",
        min: AXIS_Y[0],
        max: AXIS_Y[1],
        border: { display: false },
        title: {
          display: true,
          text: MODULUS,
          color: t.ink,
          font: { size: 16, weight: "500" },
          padding: { bottom: 8 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 13 },
          maxTicksLimit: 8,
          callback: (v) => ([0.001, 0.01, 0.1, 1, 10, 100, 1000].includes(v) ? v : null),
        },
        grid: { color: t.grid },
      },
    },
  },
});
