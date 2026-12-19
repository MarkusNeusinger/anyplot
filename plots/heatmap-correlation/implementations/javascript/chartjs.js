// anyplot.ai
// heatmap-correlation: Correlation Matrix Heatmap
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VARIABLES = ["Revenue", "Profit Margin", "R&D Spend", "Debt Ratio", "Market Cap", "Volatility"]; // role: variable_

// Data: replace this block with your own records, one object per row
// 240 company-quarters of financial metrics driven by a "scale" and a "risk"
// factor plus noise, from a fixed-seed generator (deterministic).
const makeLcg = (seed) => () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const rand = makeLcg(7);
const gauss = () => Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand());
const loadings = [
  [0.8, 0, 0.55],
  [0.45, -0.5, 0.7],
  [0.6, 0.1, 0.8],
  [-0.1, 0.65, 0.75],
  [0.9, -0.25, 0.35],
  [-0.4, 0.7, 0.6],
];
const data = Array.from({ length: 240 }, () => {
  const scale = gauss();
  const risk = gauss();
  return Object.fromEntries(
    VARIABLES.map((name, i) => [name, loadings[i][0] * scale + loadings[i][1] * risk + loadings[i][2] * gauss()]),
  );
});

// Plot: Pearson correlation of every pair of variable columns
const variables = VARIABLES;
const n = variables.length;
const pearson = (a, b) => {
  const ma = a.reduce((s, v) => s + v, 0) / a.length;
  const mb = b.reduce((s, v) => s + v, 0) / b.length;
  let sab = 0;
  let saa = 0;
  let sbb = 0;
  a.forEach((v, i) => {
    sab += (v - ma) * (b[i] - mb);
    saa += (v - ma) ** 2;
    sbb += (b[i] - mb) ** 2;
  });
  return sab / Math.sqrt(saa * sbb);
};
const columns = variables.map((v) => data.map((d) => d[v]));

// One point per cell of the lower triangle (incl. diagonal); upper is masked
const cells = [];
for (let row = 0; row < n; row++) {
  for (let col = 0; col <= row; col++) {
    cells.push({ x: col, y: row, r: pearson(columns[col], columns[row]) });
  }
}

// imprint_div fields stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  const rgb = [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
  return rgb;
};
const divRgb = (r) => rampAt(t.divFields, (r + 1) / 2);
const css = (rgb) => `rgb(${rgb.join(",")})`;
// Label ink follows the fill's own luminance, not the page theme
const labelInk = (rgb) => (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2] > 140 ? "#1A1A17" : "#F0EFE8");

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Value labels and the fixed -1..1 colorbar: small extras drawn beside the marks
const annotate = {
  id: "annotate",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "600 20px sans-serif";
    for (const c of cells) {
      ctx.fillStyle = labelInk(divRgb(c.r));
      ctx.fillText(c.r.toFixed(2), scales.x.getPixelForValue(c.x), scales.y.getPixelForValue(c.y));
    }
    const barH = 30;
    const barY = chartArea.bottom + 85;
    const barW = chartArea.right - chartArea.left;
    const gradient = ctx.createLinearGradient(chartArea.left, 0, chartArea.right, 0);
    t.divFields.forEach(([p, hex]) => gradient.addColorStop(p, hex));
    ctx.fillStyle = gradient;
    ctx.fillRect(chartArea.left, barY, barW, barH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(chartArea.left, barY, barW, barH);
    ctx.fillStyle = t.inkSoft;
    ctx.font = "16px sans-serif";
    ctx.textBaseline = "top";
    ctx.textAlign = "left";
    ctx.fillText("-1", chartArea.left, barY + barH + 8);
    ctx.textAlign = "center";
    ctx.fillText("0", chartArea.left + barW / 2, barY + barH + 8);
    ctx.textAlign = "right";
    ctx.fillText("1", chartArea.right, barY + barH + 8);
    ctx.textAlign = "center";
    ctx.font = "18px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.fillText("Correlation", chartArea.left + barW / 2, barY + barH + 34);
    ctx.restore();
  },
};

// Cell side in px: a Chart.js rect point has side sqrt(2) * radius
const cellRadius = (ctx) => {
  const { chartArea } = ctx.chart;
  return chartArea ? Math.min(chartArea.width, chartArea.height) / n / Math.SQRT2 : 0;
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        data: cells,
        pointStyle: "rect",
        radius: cellRadius,
        hoverRadius: cellRadius,
        backgroundColor: cells.map((c) => css(divRgb(c.r))),
        borderColor: t.pageBg,
        borderWidth: 3,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 190, bottom: 207, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "heatmap-correlation · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 24 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        min: -0.5,
        max: n - 0.5,
        grid: { display: false },
        border: { display: false },
        afterBuildTicks: (axis) => {
          axis.ticks = variables.map((_, i) => ({ value: i }));
        },
        ticks: {
          stepSize: 1,
          color: t.inkSoft,
          font: { size: 15 },
          callback: (v) => variables[v] ?? "",
        },
      },
      y: {
        reverse: true,
        min: -0.5,
        max: n - 0.5,
        grid: { display: false },
        border: { display: false },
        afterBuildTicks: (axis) => {
          axis.ticks = variables.map((_, i) => ({ value: i }));
        },
        ticks: {
          stepSize: 1,
          color: t.inkSoft,
          font: { size: 15 },
          callback: (v) => variables[v] ?? "",
        },
      },
    },
  },
  plugins: [annotate],
});
