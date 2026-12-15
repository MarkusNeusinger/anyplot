// anyplot.ai
// dashboard-metrics-tiles: Real-Time Dashboard Tiles
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const METRIC = "Metric"; // role: metric_name
const VALUE = "Current value"; // role: current_value
const HISTORY = "Reading"; // role: history
const CHANGE = "Change (%)"; // role: change_percent
const STATUS = "Status"; // role: status
const UNIT = "Unit"; // role: extra
const HIGHER_IS_BETTER = "Higher is better"; // role: extra

// Constants
// good/warning/critical are a traffic-light convention readers already expect:
// a semantic exception from the Imprint palette rather than ordinal position.
const STATUS_COLOR = {
  good: t.palette[0],
  warning: t.amber,
  critical: t.palette[4],
};

// Data: replace this block with your own records, one object per reading;
// the metric-level columns repeat on every row of their metric
// Tiny fixed-seed LCG, because the browser has no seeded RNG.
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
// [name, unit, decimals, base, spread, drift, change %, higher is better, status]
const specs = [
  ["CPU Usage", "%", 0, 50, 6, -0.35, -5.2, false, "good"],
  ["Memory", "%", 0, 64, 5, 0.55, 8.4, false, "warning"],
  ["Response Time", "ms", 0, 140, 12, -1.3, -15.3, false, "good"],
  ["Error Rate", "%", 1, 2.2, 0.6, 0.12, 42.1, false, "critical"],
  ["Requests/sec", null, 0, 1700, 90, 8, 6.7, true, "good"],
  ["Active Users", null, 0, 9500, 220, -18, -2.1, true, "warning"],
];
// Each history drifts toward `drift` per step; the headline value is its last
// point, so the sparkline and the big number always agree.
const data = specs.flatMap(([name, unit, decimals, base, spread, drift, change, higher, status]) => {
  const history = [];
  let v = base;
  for (let i = 0; i < 16; i++) {
    v = Math.max(0, v + (rand() - 0.5) * spread + drift);
    history.push(v);
  }
  const last = history[history.length - 1];
  const current = decimals > 0 ? +last.toFixed(decimals) : Math.round(last);
  return history.map((reading) => ({
    [METRIC]: name,
    [VALUE]: current,
    [HISTORY]: reading,
    [CHANGE]: change,
    [STATUS]: status,
    [UNIT]: unit,
    [HIGHER_IS_BETTER]: higher,
  }));
});

// Plot: reads only data and the constants above
const metrics = [...new Set(data.map((d) => d[METRIC]))].map((name) => {
  const rows = data.filter((d) => d[METRIC] === name);
  return { ...rows[0], readings: rows.map((d) => d[HISTORY]) };
});

// Does this change help? A flat change has no favorable or unfavorable read.
function favorableColor(d) {
  if (d[CHANGE] === 0) return t.inkSoft;
  const favorable = d[CHANGE] > 0 === d[HIGHER_IS_BETTER];
  return favorable ? t.palette[0] : t.palette[4];
}

// Chart.js plugin: marks the sparkline's last point with a filled "now" dot,
// ringed in the card color so it reads clearly against the line/fill.
const endpointDotPlugin = {
  id: "endpointDot",
  afterDatasetsDraw(chart) {
    const meta = chart.getDatasetMeta(0);
    const point = meta.data[meta.data.length - 1];
    if (!point) return;
    const { ctx } = chart;
    ctx.save();
    ctx.beginPath();
    ctx.arc(point.x, point.y, 4, 0, Math.PI * 2);
    ctx.fillStyle = chart.data.datasets[0].borderColor;
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = t.elevatedBg;
    ctx.stroke();
    ctx.restore();
  },
};

// Mount -------------------------------------------------------------------
const root = document.getElementById("container");
root.style.display = "flex";
root.style.flexDirection = "column";
root.style.padding = "36px 44px 40px";
root.style.gap = "22px";

const heading = document.createElement("div");
heading.textContent =
  "dashboard-metrics-tiles · javascript · chartjs · anyplot.ai";
heading.style.fontSize = "22px";
heading.style.fontWeight = "600";
heading.style.color = t.ink;
root.appendChild(heading);

const grid = document.createElement("div");
grid.style.flex = "1";
grid.style.display = "grid";
// 2x2 for up to 4 tiles, 3 columns up to 9, 4 columns beyond.
const columns = metrics.length <= 4 ? 2 : metrics.length <= 9 ? 3 : 4;
grid.style.gridTemplateColumns = `repeat(${columns}, 1fr)`;
grid.style.gridTemplateRows = `repeat(${Math.ceil(metrics.length / columns)}, 1fr)`;
grid.style.gap = "22px";
root.appendChild(grid);

metrics.forEach((d) => {
  const color = STATUS_COLOR[d[STATUS]] ?? t.inkSoft;
  const tile = document.createElement("div");
  tile.style.background = t.elevatedBg;
  tile.style.borderRadius = "16px";
  tile.style.padding = "24px 28px";
  tile.style.display = "flex";
  tile.style.flexDirection = "column";
  tile.style.gap = "14px";
  grid.appendChild(tile);

  const labelRow = document.createElement("div");
  labelRow.style.display = "flex";
  labelRow.style.alignItems = "center";
  labelRow.style.gap = "10px";
  tile.appendChild(labelRow);

  const dot = document.createElement("span");
  dot.style.width = "11px";
  dot.style.height = "11px";
  dot.style.borderRadius = "50%";
  dot.style.background = color;
  dot.style.flex = "none";
  labelRow.appendChild(dot);

  const label = document.createElement("span");
  label.textContent = d[METRIC];
  label.style.fontSize = "16px";
  label.style.fontWeight = "500";
  label.style.color = t.inkSoft;
  labelRow.appendChild(label);

  const valueRow = document.createElement("div");
  valueRow.style.display = "flex";
  valueRow.style.alignItems = "baseline";
  valueRow.style.gap = "14px";
  tile.appendChild(valueRow);

  const value = document.createElement("span");
  value.textContent = `${d[VALUE]}${d[UNIT] ?? ""}`;
  value.style.fontSize = "46px";
  value.style.fontWeight = "700";
  value.style.color = t.ink;
  valueRow.appendChild(value);

  const arrow = d[CHANGE] > 0 ? "▲" : d[CHANGE] < 0 ? "▼" : "–";
  const change = document.createElement("span");
  change.textContent = `${arrow} ${Math.abs(d[CHANGE]).toFixed(1)}%`;
  change.style.fontSize = "18px";
  change.style.fontWeight = "600";
  change.style.color = favorableColor(d);
  valueRow.appendChild(change);

  const sparkWrap = document.createElement("div");
  // The sparkline takes the tile's remaining height, so no empty bands remain.
  sparkWrap.style.flex = "1";
  sparkWrap.style.minHeight = "0";
  sparkWrap.style.position = "relative";
  tile.appendChild(sparkWrap);

  const canvas = document.createElement("canvas");
  sparkWrap.appendChild(canvas);

  new Chart(canvas, {
    type: "line",
    data: {
      labels: d.readings.map((_, i) => i),
      datasets: [
        {
          data: d.readings,
          borderColor: color,
          // Canvas gradient (fades to transparent) instead of a flat alpha
          // fill — a genuine canvas/Chart.js scriptable-option feature.
          backgroundColor: (ctx) => {
            const { chartArea, ctx: c } = ctx.chart;
            if (!chartArea) return `${color}26`;
            const gradient = c.createLinearGradient(
              0,
              chartArea.top,
              0,
              chartArea.bottom,
            );
            gradient.addColorStop(0, `${color}55`);
            gradient.addColorStop(1, `${color}00`);
            return gradient;
          },
          borderWidth: 2.5,
          pointRadius: 0,
          fill: true,
          tension: 0.35,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      // Room for the endpoint dot, which would otherwise clip against the
      // canvas edge since the last data point sits at the plot boundary.
      layout: { padding: { top: 5, right: 5, bottom: 5 } },
      plugins: { legend: { display: false }, tooltip: { enabled: false } },
      scales: { x: { display: false }, y: { display: false } },
    },
    plugins: [endpointDotPlugin],
  });
});
