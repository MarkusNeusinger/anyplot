// anyplot.ai
// heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// --- Cell color: flat Imprint semantic anchor per risk level, same in both themes
function cellColor(score) {
  if (score <= 4) return "#009E73";  // Low
  if (score <= 9) return "#DDCC77";  // Medium
  if (score <= 16) return "#BD8233"; // High
  return "#AE3030";                  // Critical
}

// Text on a cell: fixed dark ink on green, yellow and orange, fixed light ink on red
const cellText = (score) => (score >= 20 ? "#FAF8F1" : "#1A1A17");

// Page color, used for the cell borders
const PAGE = THEME === "light" ? "#FAF8F1" : "#1A1A17";

// Columns: set these to your data's column names
const RISK = "Risk";  // role: risk_name
const LIKELIHOOD = "Likelihood";  // role: likelihood
const IMPACT = "Impact";  // role: impact
const CATEGORY = "Category";  // role: category

// Data: IT security risk register, one object per risk, each in its own cell
const data = [
  { [RISK]: "Data Breach",      [LIKELIHOOD]: 4, [IMPACT]: 5, [CATEGORY]: "Technical" },
  { [RISK]: "Ransomware",       [LIKELIHOOD]: 3, [IMPACT]: 5, [CATEGORY]: "Technical" },
  { [RISK]: "Integration Fail", [LIKELIHOOD]: 2, [IMPACT]: 5, [CATEGORY]: "Technical" },
  { [RISK]: "Phishing Attack",  [LIKELIHOOD]: 5, [IMPACT]: 3, [CATEGORY]: "Technical" },
  { [RISK]: "Network Outage",   [LIKELIHOOD]: 4, [IMPACT]: 3, [CATEGORY]: "Technical" },
  { [RISK]: "Vendor Failure",   [LIKELIHOOD]: 2, [IMPACT]: 4, [CATEGORY]: "Financial" },
  { [RISK]: "Regulatory Fine",  [LIKELIHOOD]: 2, [IMPACT]: 3, [CATEGORY]: "Financial" },
  { [RISK]: "Budget Overrun",   [LIKELIHOOD]: 4, [IMPACT]: 2, [CATEGORY]: "Financial" },
  { [RISK]: "System Downtime",  [LIKELIHOOD]: 3, [IMPACT]: 4, [CATEGORY]: "Operational" },
  { [RISK]: "Key Staff Loss",   [LIKELIHOOD]: 3, [IMPACT]: 3, [CATEGORY]: "Operational" },
  { [RISK]: "Scope Creep",      [LIKELIHOOD]: 5, [IMPACT]: 2, [CATEGORY]: "Operational" },
  { [RISK]: "Hardware Failure", [LIKELIHOOD]: 2, [IMPACT]: 2, [CATEGORY]: "Operational" },
];

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const datasets = categories.map((cat, ci) => ({
  label: cat,
  data: data
    .filter((d) => d[CATEGORY] === cat)
    .map((d) => ({ x: d[IMPACT], y: d[LIKELIHOOD], name: d[RISK] })),
  backgroundColor: t.palette[ci],
  borderColor: THEME === "light" ? "rgba(250,248,241,0.85)" : "rgba(26,26,23,0.85)",
  borderWidth: 2.5,
  pointRadius: 12,
  pointHoverRadius: 14,
}));

// --- Plugin: draw 5×5 colored risk matrix background -----------------------
const matrixBg = {
  id: "matrixBg",
  beforeDraw(chart) {
    const { ctx, scales: { x, y }, chartArea: ca } = chart;
    ctx.save();
    ctx.beginPath();
    ctx.rect(ca.left, ca.top, ca.right - ca.left, ca.bottom - ca.top);
    ctx.clip();

    for (let imp = 1; imp <= 5; imp++) {
      for (let lik = 1; lik <= 5; lik++) {
        const score = imp * lik;
        const x0 = x.getPixelForValue(imp - 0.5);
        const x1 = x.getPixelForValue(imp + 0.5);
        const y0 = y.getPixelForValue(lik + 0.5);
        const y1 = y.getPixelForValue(lik - 0.5);
        const w = x1 - x0, h = y1 - y0;

        // Colored fill
        ctx.fillStyle = cellColor(score);
        ctx.fillRect(x0, y0, w, h);

        // Cell grid border
        ctx.strokeStyle = PAGE;
        ctx.lineWidth = 3;
        ctx.strokeRect(x0, y0, w, h);

        // Risk score in bottom-right corner
        ctx.font = "bold 16px sans-serif";
        ctx.fillStyle = cellText(score);
        ctx.textAlign = "right";
        ctx.textBaseline = "bottom";
        ctx.fillText(String(score), x1 - 7, y1 - 5);
      }
    }

    // Zone labels in free cells representative of each zone
    const zones = [
      { label: "LOW",      imp: 1, lik: 1 }, // score 1
      { label: "MEDIUM",   imp: 2, lik: 3 }, // score 6
      { label: "HIGH",     imp: 4, lik: 4 }, // score 16
      { label: "CRITICAL", imp: 5, lik: 5 }, // score 25
    ];
    zones.forEach(({ label, imp, lik }) => {
      const cx = (x.getPixelForValue(imp - 0.5) + x.getPixelForValue(imp + 0.5)) / 2;
      const cy = (y.getPixelForValue(lik + 0.5) + y.getPixelForValue(lik - 0.5)) / 2;
      ctx.font = "bold 16px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = cellText(imp * lik);
      ctx.fillText(label, cx, cy);
    });

    ctx.restore();
  },
};

// --- Plugin: draw risk item name labels near each marker --------------------
const riskLabels = {
  id: "riskLabels",
  afterDraw(chart) {
    const { ctx, scales: { x, y } } = chart;
    ctx.save();

    chart.data.datasets.forEach((ds, di) => {
      if (!chart.isDatasetVisible(di)) return; // a hidden category hides its names too
      ds.data.forEach(pt => {
        const px = x.getPixelForValue(pt.x);
        const py = y.getPixelForValue(pt.y);
        const label = pt.name;
        const above = pt.y <= 3; // high likelihood → point near top → label below

        ctx.font = "600 16px sans-serif";
        const tw = ctx.measureText(label).width;
        const th = 18, pad = 5;
        const bw = tw + pad * 2, bh = th + pad;
        const bx = px - bw / 2;
        const by = above ? py - 18 - bh : py + 18;

        // Background pill for legibility
        ctx.fillStyle = THEME === "light" ? "rgba(250,248,241,0.92)" : "rgba(26,26,23,0.92)";
        ctx.beginPath();
        ctx.roundRect(bx, by, bw, bh, 3);
        ctx.fill();

        ctx.fillStyle = THEME === "light" ? "#1A1A17" : "#F0EFE8";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(label, px, by + bh / 2);
      });
    });

    ctx.restore();
  },
};

// --- Plugin: zone severity legend box ---------------------------------------
const zoneLegend = {
  id: "zoneLegend",
  afterDraw(chart) {
    const { ctx, chartArea: ca } = chart;
    ctx.save();

    const entries = [
      { label: "Low (1–4)",      score: 2  },
      { label: "Medium (5–9)",   score: 7  },
      { label: "High (10–16)",   score: 13 },
      { label: "Critical (20–25)", score: 22 },
    ];

    ctx.font = "15px sans-serif";
    const maxW = Math.max(...entries.map(e => ctx.measureText(e.label).width));
    const swW = 16, swH = 14, gap = 8, lineH = 26, pad = 12;
    const boxW = pad * 2 + swW + gap + maxW + 4;
    const boxH = pad * 2 + entries.length * lineH - (lineH - swH);

    const bx = ca.right + 14;
    const by = ca.top;

    // Legend box background
    ctx.fillStyle = t.elevatedBg;
    ctx.strokeStyle = THEME === "light" ? "rgba(26,26,23,0.15)" : "rgba(240,239,232,0.15)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(bx, by, boxW, boxH, 5);
    ctx.fill();
    ctx.stroke();

    entries.forEach((entry, i) => {
      const rowY = by + pad + i * lineH;
      // Color swatch
      ctx.fillStyle = cellColor(entry.score);
      ctx.beginPath();
      ctx.roundRect(bx + pad, rowY + (lineH - swH) / 2, swW, swH, 2);
      ctx.fill();
      // Zone label text
      ctx.font = "15px sans-serif";
      ctx.fillStyle = THEME === "light" ? "#4A4A44" : "#B8B7B0";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(entry.label, bx + pad + swW + gap, rowY + lineH / 2);
    });

    ctx.restore();
  },
};

// --- Mount ------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ------------------------------------------------------------------
const IMPACT_LABELS = ["", "Negligible", "Minor", "Moderate", "Major", "Catastrophic"];
const LIKELIHOOD_LABELS = ["", "Rare", "Unlikely", "Possible", "Likely", "Almost Certain"];

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "heatmap-risk-matrix · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 16, bottom: 10 },
      },
      legend: {
        display: true,
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 15 },
          padding: 20,
          usePointStyle: true,
          pointStyle: "circle",
        },
      },
      tooltip: {
        callbacks: {
          title: (items) => items[0].raw.name,
          label: (item) => [
            `${CATEGORY}: ${item.dataset.label}`,
            `${IMPACT}: ${IMPACT_LABELS[item.raw.x]}`,
            `${LIKELIHOOD}: ${LIKELIHOOD_LABELS[item.raw.y]}`,
            `Score: ${item.raw.x * item.raw.y}`,
          ],
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0.5,
        max: 5.5,
        afterBuildTicks(scale) {
          scale.ticks = [1, 2, 3, 4, 5].map((value) => ({ value }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 15 },
          callback(val) {
            const v = Math.round(val);
            return v >= 1 && v <= 5 ? IMPACT_LABELS[v] : "";
          },
          maxRotation: 0,
        },
        grid: { display: false },
        border: { color: t.inkSoft, width: 1.5 },
        title: {
          display: true,
          text: IMPACT,
          color: t.ink,
          font: { size: 16, weight: "600" },
          padding: { top: 8 },
        },
      },
      y: {
        type: "linear",
        min: 0.5,
        max: 5.5,
        afterBuildTicks(scale) {
          scale.ticks = [1, 2, 3, 4, 5].map((value) => ({ value }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 15 },
          callback(val) {
            const v = Math.round(val);
            return v >= 1 && v <= 5 ? LIKELIHOOD_LABELS[v] : "";
          },
        },
        grid: { display: false },
        border: { color: t.inkSoft, width: 1.5 },
        title: {
          display: true,
          text: LIKELIHOOD,
          color: t.ink,
          font: { size: 16, weight: "600" },
          padding: { bottom: 8 },
        },
      },
    },
    layout: {
      padding: { top: 8, right: 215, bottom: 8, left: 8 },
    },
  },
  plugins: [matrixBg, riskLabels, zoneLegend],
});
