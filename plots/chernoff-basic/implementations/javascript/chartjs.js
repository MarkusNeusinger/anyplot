// anyplot.ai
// chernoff-basic: Chernoff Faces for Multivariate Data
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-02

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

// Grid layout (position is layout, not data). One x unit and one y unit span
// the same number of pixels, so circles stay round and faces are not stretched.
const cols = Math.max(1, Math.ceil(Math.sqrt(data.length * 1.2)));
const rows = Math.ceil(data.length / cols);
const keyWidth = 330;
const plotPx = { w: window.ANYPLOT_SIZE.width - 30 - keyWidth, h: window.ANYPLOT_SIZE.height - 205 };
const unitPx = plotPx.w / cols;
const rowGap = plotPx.h / rows / unitPx;

// Short geometry helpers: a closed ellipse outline and a quadratic curve
const ellipse = (cx, cy, rx, ry) =>
  Array.from({ length: 61 }, (_, k) => ({
    x: cx + rx * Math.cos((k / 60) * 2 * Math.PI),
    y: cy + ry * Math.sin((k / 60) * 2 * Math.PI),
  }));
const curve = (x0, x1, y, bend) =>
  Array.from({ length: 25 }, (_, k) => ({ x: x0 + (k / 24) * (x1 - x0), y: y + 2 * (k / 24) * (1 - k / 24) * bend }));
const GAP = { x: null, y: null };

// Build the face parts in data coordinates; Chart.js draws every one of them
const heads = {};
const brows = [];
const noses = [];
const mouths = [];
const eyes = [];
const anchors = {};
const labels = [];
data.forEach((d, i) => {
  const cx = i % cols;
  const cy = Math.floor(i / cols) * rowGap;
  const headRx = 0.24 * (0.75 + 0.5 * norm(REVENUE_GROWTH, d[REVENUE_GROWTH]));
  const headRy = rowGap * 0.28 * (0.75 + 0.5 * norm(EMPLOYEE_GROWTH, d[EMPLOYEE_GROWTH]));
  const eyeR = headRx * (0.08 + 0.14 * norm(PROFIT_MARGIN, d[PROFIT_MARGIN]));
  const mouthBend = headRy * 0.4 * (2 * norm(LIQUIDITY, d[LIQUIDITY]) - 1);
  const browSlant = 0.011 * (2 * norm(MARKET_SHARE, d[MARKET_SHARE]) - 1);
  const noseLen = headRy * (0.12 + 0.2 * norm(RD_INTENSITY, d[RD_INTENSITY]));
  const eyeSpacing = headRx * (0.34 + 0.16 * norm(DEBT_EQUITY, d[DEBT_EQUITY]));
  const mouthW = headRx * (0.42 + 0.28 * norm(RETENTION, d[RETENTION]));
  const eyeY = cy - headRy * 0.15;
  const browY = eyeY - eyeR - headRy * 0.16;

  (heads[d[SECTOR]] ??= []).push(...ellipse(cx, cy, headRx, headRy), GAP);
  [-1, 1].forEach((sign) => {
    const bx = cx + sign * eyeSpacing;
    brows.push(
      { x: bx - headRx * 0.14, y: browY + sign * browSlant },
      { x: bx + headRx * 0.14, y: browY - sign * browSlant },
      GAP,
    );
    eyes.push({ x: bx, y: eyeY, r: eyeR });
  });
  noses.push({ x: cx, y: cy - headRy * 0.02 }, { x: cx, y: cy + noseLen }, GAP);
  mouths.push(...curve(cx - mouthW, cx + mouthW, cy + headRy * 0.66, mouthBend), GAP);
  (anchors[d[SECTOR]] ??= []).push({ x: cx, y: cy, record: d });
  labels.push({ x: cx, y: cy + headRy, text: d[COMPANY] });
});

const pxPerUnit = (chart) => Math.abs(chart.scales.x.getPixelForValue(1) - chart.scales.x.getPixelForValue(0));
const strokeSet = (label, points, color, width) => ({
  label,
  data: points,
  showLine: true,
  spanGaps: false,
  borderColor: color,
  borderWidth: width,
  borderCapStyle: "round",
  borderJoinStyle: "round",
  pointRadius: 0,
  pointHoverRadius: 0,
  pointHitRadius: 0,
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Text chrome drawn beside the datasets: observation labels and the key
const labelsAndKeyPlugin = {
  id: "labelsAndKey",
  afterDatasetsDraw(chart) {
    const { ctx, scales, chartArea } = chart;
    ctx.save();
    ctx.fillStyle = t.inkSoft;
    ctx.font = "15px sans-serif";
    ctx.textAlign = "center";
    labels.forEach((l) => ctx.fillText(l.text, scales.x.getPixelForValue(l.x), scales.y.getPixelForValue(l.y) + 24));

    // Key: which variable drives which facial feature
    const x0 = chartArea.right + 40;
    let y = chartArea.top + (chartArea.bottom - chartArea.top) / 2 - 150;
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
    datasets: [
      ...sectors.map((sector) => strokeSet(`${sector} head`, heads[sector], sectorColor(sector), 3)),
      strokeSet("Eyebrows", brows, t.ink, 2.5),
      strokeSet("Nose", noses, t.inkSoft, 2),
      strokeSet("Mouth", mouths, t.ink, 2.5),
      {
        label: "Eyes",
        data: eyes,
        backgroundColor: t.ink,
        borderWidth: 0,
        pointRadius: (c) => (c.raw && c.chart.scales.x ? c.raw.r * pxPerUnit(c.chart) : 0),
        pointHoverRadius: 0,
        pointHitRadius: 0,
      },
      // One invisible anchor per face: legend entry and hover target
      ...sectors.map((sector) => ({
        label: sector,
        anchor: true,
        data: anchors[sector],
        backgroundColor: sectorColor(sector),
        borderColor: sectorColor(sector),
        pointStyle: "circle",
        pointRadius: 0,
        pointHitRadius: 55,
        pointHoverRadius: 0,
      })),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    events: ["mousemove", "mouseout", "click"],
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
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].anchor,
        },
      },
      tooltip: {
        filter: (item) => item.dataset.anchor,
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
      x: { display: false, min: -0.55, max: cols - 0.45 },
      y: { display: false, min: -0.5 * rowGap, max: (rows - 0.5) * rowGap, reverse: true },
    },
  },
  plugins: [labelsAndKeyPlugin],
});
