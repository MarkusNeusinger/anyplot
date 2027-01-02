// anyplot.ai
// chernoff-basic: Chernoff Faces for Multivariate Data
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COMPANY = "Company"; // role: observation_id
// Variables in key order; each drives one facial feature (see FEATURES)
const VARIABLES = [
  "Revenue growth (%)",
  "Employee growth (%)",
  "Profit margin (%)",
  "Liquidity ratio (x)",
  "Market share (%)",
  "R&D intensity (% of revenue)",
  "Debt-to-equity (x)",
  "Customer retention (%)",
]; // role: variable_
const [REVENUE_GROWTH, EMPLOYEE_GROWTH, PROFIT_MARGIN, LIQUIDITY, MARKET_SHARE, RD_INTENSITY, DEBT_EQUITY, RETENTION] = VARIABLES;

// Constants
const SECTOR = "Sector"; // colour group of each face
const FEATURE_NAMES = [
  "Face width",
  "Face height",
  "Eye size",
  "Mouth curvature",
  "Eyebrow slant",
  "Nose length",
  "Eye spacing",
  "Mouth width",
];
const FEATURES = VARIABLES.map((column, i) => ({ feature: FEATURE_NAMES[i], column }));

// Data: replace this block with your own records, one object per row
// A fixed-seed LCG stands in for a seeded RNG (the browser has none).
let lcgState = 42;
const lcg = () => {
  lcgState = (lcgState * 1103515245 + 12345) % 2147483648;
  return lcgState / 2147483648;
};
const between = (lo, hi) => lo + lcg() * (hi - lo);
const companies = [
  { name: "Cedar Systems", sector: "Technology" },
  { name: "Harbor Robotics", sector: "Technology" },
  { name: "Nimbus Cloudworks", sector: "Technology" },
  { name: "Orvane Analytics", sector: "Technology" },
  { name: "Bluepeak Retail", sector: "Retail" },
  { name: "Marlowe & Finch", sector: "Retail" },
  { name: "Driftwood Goods", sector: "Retail" },
  { name: "Coral Mercantile", sector: "Retail" },
  { name: "Solara Power", sector: "Energy" },
  { name: "Ferro Energy", sector: "Energy" },
  { name: "Tidewater Fuels", sector: "Energy" },
  { name: "Ridgeline Grid", sector: "Energy" },
];
const data = companies.map(({ name, sector }) => ({
  [COMPANY]: name,
  [SECTOR]: sector,
  [REVENUE_GROWTH]: between(-10, 40),
  [EMPLOYEE_GROWTH]: between(-5, 30),
  [PROFIT_MARGIN]: between(-5, 35),
  [LIQUIDITY]: between(0.8, 3.2),
  [MARKET_SHARE]: between(1, 30),
  [RD_INTENSITY]: between(1, 22),
  [DEBT_EQUITY]: between(0.1, 2.5),
  [RETENTION]: between(60, 98),
}));

// Plot: reads only data and the constants above
const sectors = [...new Set(data.map((d) => d[SECTOR]))];
const sectorColor = (s) => t.palette[sectors.indexOf(s) % t.palette.length];

// Min-max normalize each variable across all observations to [0, 1]
const ranges = {};
FEATURES.forEach(({ column }) => {
  const values = data.map((d) => d[column]).filter((v) => v != null);
  ranges[column] = { min: Math.min(...values), max: Math.max(...values) };
});
const norm = (column, v) => {
  const { min, max } = ranges[column];
  return v == null || !(max > min) ? 0.5 : (v - min) / (max - min);
};

// Grid layout (position is layout, not data)
const cols = Math.max(1, Math.ceil(Math.sqrt(data.length * 1.2)));
const rows = Math.ceil(data.length / cols);
const keyWidth = 330;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart.js places each observation on an invisible scatter grid; the plugin
// draws the face at each point, and the key in the right-hand padding.
const chernoffFacesPlugin = {
  id: "chernoffFaces",
  afterDatasetsDraw(chart) {
    const { ctx, scales, chartArea } = chart;
    const cellW = Math.abs(scales.x.getPixelForValue(1) - scales.x.getPixelForValue(0));
    const cellH = Math.abs(scales.y.getPixelForValue(1) - scales.y.getPixelForValue(0));
    chart.data.datasets.forEach((dataset, di) => {
      const meta = chart.getDatasetMeta(di);
      dataset.data.forEach((p, i) => {
        const el = meta.data[i];
        if (!el) return;
        const d = p.record;
        const cx = el.x;
        const cy = el.y;
        const headRx = cellW * 0.24 * (0.75 + 0.5 * norm(REVENUE_GROWTH, d[REVENUE_GROWTH]));
        const headRy = cellH * 0.28 * (0.75 + 0.5 * norm(EMPLOYEE_GROWTH, d[EMPLOYEE_GROWTH]));
        const eyeR = headRx * (0.08 + 0.14 * norm(PROFIT_MARGIN, d[PROFIT_MARGIN]));
        const mouthCurve = headRy * 0.4 * (2 * norm(LIQUIDITY, d[LIQUIDITY]) - 1);
        const browSlant = 10 * (2 * norm(MARKET_SHARE, d[MARKET_SHARE]) - 1);
        const noseLen = headRy * (0.12 + 0.2 * norm(RD_INTENSITY, d[RD_INTENSITY]));
        const eyeSpacing = headRx * (0.34 + 0.16 * norm(DEBT_EQUITY, d[DEBT_EQUITY]));
        const mouthW = headRx * (0.42 + 0.28 * norm(RETENTION, d[RETENTION]));

        ctx.save();
        // Head, outlined in the sector color
        ctx.beginPath();
        ctx.ellipse(cx, cy, headRx, headRy, 0, 0, Math.PI * 2);
        ctx.fillStyle = t.pageBg;
        ctx.fill();
        ctx.lineWidth = 3;
        ctx.strokeStyle = sectorColor(d[SECTOR]);
        ctx.stroke();

        // Eyebrows
        const eyeY = cy - headRy * 0.15;
        ctx.strokeStyle = t.ink;
        ctx.lineWidth = 2.5;
        ctx.lineCap = "round";
        [-1, 1].forEach((sign) => {
          const bx = cx + sign * eyeSpacing;
          const by = eyeY - eyeR - headRy * 0.16;
          ctx.beginPath();
          ctx.moveTo(bx - headRx * 0.14, by + sign * browSlant * 0.35);
          ctx.lineTo(bx + headRx * 0.14, by - sign * browSlant * 0.35);
          ctx.stroke();
        });

        // Eyes
        ctx.fillStyle = t.ink;
        [-1, 1].forEach((sign) => {
          ctx.beginPath();
          ctx.arc(cx + sign * eyeSpacing, eyeY, eyeR, 0, Math.PI * 2);
          ctx.fill();
        });

        // Nose
        ctx.beginPath();
        ctx.moveTo(cx, cy - headRy * 0.02);
        ctx.lineTo(cx, cy + noseLen);
        ctx.strokeStyle = t.inkSoft;
        ctx.lineWidth = 2;
        ctx.stroke();

        // Mouth
        const mouthY = cy + headRy * 0.66;
        ctx.beginPath();
        ctx.moveTo(cx - mouthW, mouthY);
        ctx.quadraticCurveTo(cx, mouthY + mouthCurve, cx + mouthW, mouthY);
        ctx.strokeStyle = t.ink;
        ctx.lineWidth = 2.5;
        ctx.stroke();

        // Observation label
        ctx.fillStyle = t.inkSoft;
        ctx.font = "15px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(d[COMPANY], cx, cy + headRy + 24);
        ctx.restore();
      });
    });

    // Key: which variable drives which facial feature
    const x0 = chartArea.right + 40;
    let y = chartArea.top + (chartArea.bottom - chartArea.top) / 2 - 150;
    ctx.save();
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillStyle = t.ink;
    ctx.font = "bold 18px sans-serif";
    ctx.fillText("Key: feature ← variable", x0, y);
    y += 34;
    FEATURES.forEach(({ feature, column }) => {
      ctx.fillStyle = t.ink;
      ctx.font = "bold 15px sans-serif";
      ctx.fillText(feature, x0, y);
      ctx.fillStyle = t.inkSoft;
      ctx.font = "15px sans-serif";
      ctx.fillText(column, x0, y + 19);
      y += 40;
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: sectors.map((sector) => ({
      label: sector,
      data: data
        .map((d, i) => ({ x: i % cols, y: Math.floor(i / cols), record: d }))
        .filter((p) => p.record[SECTOR] === sector),
      backgroundColor: sectorColor(sector),
      borderColor: sectorColor(sector),
      pointStyle: "circle",
      pointRadius: 0,
      pointHitRadius: 55,
      pointHoverRadius: 0,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, bottom: 10, left: 30, right: keyWidth } },
    plugins: {
      title: {
        display: true,
        text: "chernoff-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true },
      },
      tooltip: {
        callbacks: {
          title: (items) => items[0].raw.record[COMPANY],
          label: (item) => {
            const r = item.raw.record;
            return [
              `${SECTOR}: ${r[SECTOR]}`,
              ...FEATURES.map(({ column }) => `${column}: ${r[column].toFixed(1)}`),
            ];
          },
        },
      },
    },
    scales: {
      x: { display: false, min: -0.6, max: cols - 0.4 },
      y: { display: false, min: -0.6, max: rows - 0.4, reverse: true },
    },
  },
  plugins: [chernoffFacesPlugin],
});
