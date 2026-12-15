// anyplot.ai
// scatter-connected-temporal: Connected Scatter Plot with Temporal Path
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-09

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: time
const CO2 = "CO₂ Concentration (ppm)"; // role: x
const TEMP = "Temperature Anomaly (°C)"; // role: y

// Data: CO₂ concentration vs global temperature anomaly, biennial 1970–2020
const data = [
  { [YEAR]: 1970, [CO2]: 325.7, [TEMP]: 0.03 },
  { [YEAR]: 1972, [CO2]: 327.5, [TEMP]: 0.04 },
  { [YEAR]: 1974, [CO2]: 330.1, [TEMP]: -0.07 },
  { [YEAR]: 1976, [CO2]: 332.1, [TEMP]: -0.1 },
  { [YEAR]: 1978, [CO2]: 335.5, [TEMP]: 0.05 },
  { [YEAR]: 1980, [CO2]: 338.7, [TEMP]: 0.26 },
  { [YEAR]: 1982, [CO2]: 341.1, [TEMP]: 0.12 },
  { [YEAR]: 1984, [CO2]: 344.4, [TEMP]: 0.16 },
  { [YEAR]: 1986, [CO2]: 347.2, [TEMP]: 0.17 },
  { [YEAR]: 1988, [CO2]: 351.3, [TEMP]: 0.39 },
  { [YEAR]: 1990, [CO2]: 354.4, [TEMP]: 0.44 },
  { [YEAR]: 1992, [CO2]: 356.4, [TEMP]: 0.22 },
  { [YEAR]: 1994, [CO2]: 358.9, [TEMP]: 0.31 },
  { [YEAR]: 1996, [CO2]: 362.7, [TEMP]: 0.33 },
  { [YEAR]: 1998, [CO2]: 366.7, [TEMP]: 0.61 },
  { [YEAR]: 2000, [CO2]: 369.5, [TEMP]: 0.33 },
  { [YEAR]: 2002, [CO2]: 373.2, [TEMP]: 0.56 },
  { [YEAR]: 2004, [CO2]: 377.5, [TEMP]: 0.48 },
  { [YEAR]: 2006, [CO2]: 381.9, [TEMP]: 0.61 },
  { [YEAR]: 2008, [CO2]: 385.6, [TEMP]: 0.43 },
  { [YEAR]: 2010, [CO2]: 389.9, [TEMP]: 0.72 },
  { [YEAR]: 2012, [CO2]: 394.0, [TEMP]: 0.64 },
  { [YEAR]: 2014, [CO2]: 397.2, [TEMP]: 0.75 },
  { [YEAR]: 2016, [CO2]: 403.9, [TEMP]: 1.01 },
  { [YEAR]: 2018, [CO2]: 408.5, [TEMP]: 0.83 },
  { [YEAR]: 2020, [CO2]: 414.2, [TEMP]: 1.02 },
];

// Plot: reads only data and the constants above
const n = data.length;

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Imprint sequential marks ramp along time
const pointColors = data.map((_, i) => rampAt(t.seqMarks, i / (n - 1)));
const pointRadius = data.map((_, i) => (i === 0 || i === n - 1 ? 11 : 6));
const lineColor = t.palette[0] + "73"; // brand green at 0.45 alpha

// Label every fifth record (decade marks on the biennial sample) plus the last one
const LABEL_EVERY = 5;
const isLabeled = (i) => i % LABEL_EVERY === 0 || i === n - 1;

// Fill canvas background before chart renders
Chart.register({
  id: "canvasBg",
  beforeDraw(chart) {
    const ctx = chart.ctx;
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, chart.width, chart.height);
    ctx.restore();
  },
});

// Year labels on key points, each placed on the side facing away from the path segments that meet at that point
Chart.register({
  id: "temporalLabels",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const meta = chart.getDatasetMeta(0);
    ctx.save();
    ctx.font = "bold 14px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillStyle = t.inkSoft;
    data.forEach((d, i) => {
      if (!isLabeled(i)) return;
      const pt = meta.data[i];
      if (!pt) return;
      let dx = 0;
      let dy = 0;
      [i - 1, i + 1].forEach((j) => {
        const nb = meta.data[j];
        if (!nb) return;
        const len = Math.hypot(nb.x - pt.x, nb.y - pt.y) || 1;
        dx -= (nb.x - pt.x) / len;
        dy -= (nb.y - pt.y) / len;
      });
      const mag = Math.hypot(dx, dy);
      // endpoints have one neighbor; a straight-through point has a near-zero sum, so fall back to above
      if (mag < 0.3) {
        dx = 0;
        dy = -1;
      } else {
        dx /= mag;
        dy /= mag;
      }
      const r = pointRadius[i] + 16;
      ctx.fillText(String(d[YEAR]), pt.x + dx * (r + 12), pt.y + dy * r);
    });
    ctx.restore();
  },
});

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: `${TEMP} vs ${CO2}`,
        data: data.map((d) => ({ x: d[CO2], y: d[TEMP] })),
        showLine: true,
        borderColor: lineColor,
        borderWidth: 2,
        pointBackgroundColor: pointColors,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1.5,
        pointRadius,
        pointHoverRadius: pointRadius.map(r => r + 2),
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "scatter-connected-temporal · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 20, bottom: 8 },
      },
      subtitle: {
        display: true,
        text: `Color encodes time, from ${data[0][YEAR]} (large green marker) to ${data[n - 1][YEAR]} (large end marker)`,
        color: t.inkSoft,
        font: { size: 14 },
        padding: { bottom: 16 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        title: {
          display: true,
          text: CO2,
          color: t.ink,
          font: { size: 16 },
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        title: {
          display: true,
          text: TEMP,
          color: t.ink,
          font: { size: 16 },
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
    layout: {
      padding: { top: 10, right: 50, bottom: 20, left: 20 },
    },
  },
});
