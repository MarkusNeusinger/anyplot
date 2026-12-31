// anyplot.ai
// heatmap-correlation: Correlation Matrix Heatmap
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: the six company metrics, in matrix order
const VARIABLES = ["Revenue", "Profit Margin", "R&D Spend", "Debt Ratio", "Market Cap", "Volatility"]; // role: variable_

// Data: 250 invented companies, one row each (seeded, deterministic)
const COMPANIES = 250;
// Relationships the invented companies follow (symmetric, positive definite)
const TARGET = [
  [1.0, 0.42, 0.6, -0.15, 0.8, -0.35],
  [0.42, 1.0, 0.25, -0.5, 0.55, -0.5],
  [0.6, 0.25, 1.0, 0.1, 0.47, 0.1],
  [-0.15, -0.5, 0.1, 1.0, -0.3, 0.6],
  [0.8, 0.55, 0.47, -0.3, 1.0, -0.44],
  [-0.35, -0.5, 0.1, 0.6, -0.44, 1.0],
];
// Typical size [mean, spread] of each metric: revenue and market cap in USD million, margin, volatility in %
const SCALE = [[500, 120], [14, 3.5], [40, 9], [0.45, 0.1], [2000, 600], [28, 6]];

// Cholesky factor of TARGET turns independent normal draws into correlated ones
const factor = TARGET.map(() => TARGET.map(() => 0));
TARGET.forEach((row, i) => {
  for (let j = 0; j <= i; j++) {
    const s = row[j] - factor[i].slice(0, j).reduce((a, v, k) => a + v * factor[j][k], 0);
    factor[i][j] = i === j ? Math.sqrt(s) : s / factor[j][j];
  }
});
let seed = 20240607;
const uniform = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return (seed + 0.5) / 4294967296;
};
const normal = () => Math.sqrt(-2 * Math.log(uniform())) * Math.cos(2 * Math.PI * uniform());
const data = Array.from({ length: COMPANIES }, () => {
  const z = VARIABLES.map(normal);
  return Object.fromEntries(
    VARIABLES.map((name, i) => {
      const x = factor[i].reduce((a, w, k) => a + w * z[k], 0);
      return [name, Math.round((SCALE[i][0] + SCALE[i][1] * x) * 100) / 100];
    }),
  );
});

// Plot: Pearson correlation of every pair of columns, from the rows above
const variables = VARIABLES;
const n = variables.length;

function pearson(a, b) {
  const rows = data.filter((d) => d[a] != null && d[b] != null);
  const mean = (key) => rows.reduce((s, d) => s + d[key], 0) / rows.length;
  const [ma, mb] = [mean(a), mean(b)];
  let sab = 0;
  let saa = 0;
  let sbb = 0;
  for (const d of rows) {
    sab += (d[a] - ma) * (d[b] - mb);
    saa += (d[a] - ma) ** 2;
    sbb += (d[b] - mb) ** 2;
  }
  return sab / Math.sqrt(saa * sbb);
}

// Lower triangle with the diagonal; the upper one repeats it
const cells = [];
variables.forEach((rowName, row) => {
  variables.slice(0, row + 1).forEach((colName, col) => {
    cells.push({ x: col, y: row, r: row === col ? 1 : pearson(rowName, colName) });
  });
});

// Imprint diverging ramp for cells that fill the plot, -1..1 mapped onto 0..1
const stops = t.divFields;
const hex = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
const rampAt = (v) => {
  const x = Math.min(1, Math.max(0, (v + 1) / 2));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  return [0, 1, 2].map((k) => Math.round(hex(c0, k) + (hex(c1, k) - hex(c0, k)) * f));
};
const css = (rgb) => `rgb(${rgb.join(",")})`;
// Label ink follows the fill, not the page theme
const inkOn = (rgb) => (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2] > 140 ? "#1A1A17" : "#F0EFE8");

// Layout in CSS pixels: a square chart area, the matrix and its color bar
// centred between the free space above and below
const { width: W, height: H } = window.ANYPLOT_SIZE;
const TITLE_H = 46;
const Y_AXIS_W = 140;
const X_AXIS_H = 50;
const PAD_LEFT = 20;
const PAD_RIGHT = 150;
const side = Math.min(W - PAD_LEFT - PAD_RIGHT - Y_AXIS_W, H - TITLE_H - X_AXIS_H - 40);
const padV = (H - TITLE_H - X_AXIS_H - side) / 2;

// Chart.js has no color bar and no cell labels: this plugin adds both beside the cells
const annotatePlugin = {
  id: "correlationAnnotations",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    const cell = chartArea.width / n;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = `600 ${Math.max(10, Math.min(20, cell * 0.14))}px sans-serif`;
    cells.forEach((c, i) => {
      const meta = chart.getDatasetMeta(0).data[i];
      const rgb = rampAt(c.r);
      ctx.fillStyle = inkOn(rgb);
      ctx.fillText(c.r.toFixed(2), meta.x, meta.y);
    });

    // Color bar from 1 (top) to -1 (bottom), as tall as the matrix
    const barW = 34;
    const barX = chartArea.right + 40;
    const gradient = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
    stops
      .slice()
      .reverse()
      .forEach(([p, c]) => gradient.addColorStop(1 - p, c));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, chartArea.top, barW, chartArea.height);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(barX, chartArea.top, barW, chartArea.height);

    ctx.font = "15px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    [["1", chartArea.top], ["0", (chartArea.top + chartArea.bottom) / 2], ["-1", chartArea.bottom]].forEach(([label, y]) =>
      ctx.fillText(label, barX + barW + 8, y),
    );

    ctx.translate(barX + barW + 52, (chartArea.top + chartArea.bottom) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.font = "18px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.fillText("Correlation", 0, 0);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const tickStyle = { color: t.inkSoft, font: { size: 16 } };
// Linear axes with one tick per variable, so each cell is centred on its integer position
const axis = {
  type: "linear",
  min: -0.5,
  max: n - 0.5,
  grid: { display: false },
  border: { display: false },
  afterBuildTicks: (s) => {
    s.ticks = variables.map((_, i) => ({ value: i }));
  },
};
const label = (v) => variables[v];

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        data: cells,
        pointStyle: "rect",
        // a rect point is 2 * radius / sqrt(2) wide: radius sets a square as wide as one matrix cell
        radius: (ctx) => (ctx.chart.chartArea ? ctx.chart.chartArea.width / n / Math.SQRT2 : 0),
        hoverRadius: (ctx) => (ctx.chart.chartArea ? ctx.chart.chartArea.width / n / Math.SQRT2 : 0),
        backgroundColor: cells.map((c) => css(rampAt(c.r))),
        borderColor: t.pageBg,
        borderWidth: 3,
        clip: false,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: padV, bottom: padV, left: PAD_LEFT, right: PAD_RIGHT } },
    plugins: {
      title: {
        display: true,
        text: "heatmap-correlation · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { top: 10, bottom: 10 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { ...axis, position: "bottom", ticks: { ...tickStyle, callback: label, minRotation: 0, maxRotation: 0 }, afterFit: (s) => (s.height = X_AXIS_H) },
      y: { ...axis, reverse: true, ticks: { ...tickStyle, callback: label }, afterFit: (s) => (s.width = Y_AXIS_W) },
    },
  },
  plugins: [
    annotatePlugin,
    {
      // the color bar takes the right margin, so move the centred title from the middle of the padded chart to the middle of the canvas
      id: "centreTitle",
      afterLayout(chart) {
        const shift = (PAD_RIGHT - PAD_LEFT) / 2;
        chart.titleBlock.left += shift;
        chart.titleBlock.right += shift;
      },
    },
  ],
});
