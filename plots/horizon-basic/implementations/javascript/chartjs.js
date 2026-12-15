// anyplot.ai
// horizon-basic: Horizon Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18
//# anyplot-orientation: landscape

// Chart.js has no native "horizon chart" type, so this snippet builds one out
// of core primitives: for each service row and each magnitude band, a small
// transparent-background line chart is layered (via absolutely-positioned
// canvases) with the y-scale clamped to that band's [min, max) window and
// `fill: "start"`. A value inside the window fills proportionally; a value
// below it collapses to zero height; a value above it saturates the full
// band height (Chart.js/canvas clip the polygon at the row's pixel bounds).
// Stacking bands from low-index to high-index (drawn in that order) produces
// the classic "fold and overlay" horizon look with plain Chart.js Line charts
// — no custom draw plugin, no other library.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time (UTC)"; // role: date
const SERVICE = "Service"; // role: series
const DEVIATION = "CPU deviation from 50% baseline (pp)"; // role: value

// Data: replace this block with your own records, one object per row
// Ten backend services, CPU deviation (percentage points) from a 50% baseline,
// sampled every 5 minutes over 10 hours (121 samples per service).
const data = (() => {
  const lcg = (seed) => {
    let s = seed >>> 0;
    return () => {
      s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
      return s / 4294967296;
    };
  };
  const names = [
    "api-gateway",
    "auth-service",
    "cache-primary",
    "cache-replica",
    "db-primary",
    "db-replica",
    "queue-worker",
    "search-index",
    "cdn-edge",
    "websocket-gw",
  ];
  const start = Date.UTC(2024, 2, 1);
  const rows = [];
  names.forEach((name, k) => {
    const rnd = lcg(1000 + k * 37);
    const amplitude = 15 + (k % 4) * 5;
    const period = 30 + (k % 3) * 10;
    const phase = k * 0.7;
    for (let i = 0; i <= 120; i++) {
      const wave = amplitude * Math.sin((2 * Math.PI * i) / period + phase);
      const noise = (rnd() - 0.5) * 10;
      const spike = rnd() < 0.04 ? (rnd() < 0.5 ? 1 : -1) * amplitude * 1.4 : 0;
      rows.push({
        [TIME]: new Date(start + i * 5 * 60000).toISOString(),
        [SERVICE]: name,
        [DEVIATION]: wave + noise + spike,
      });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const present = data.filter((d) => d[TIME] != null && d[DEVIATION] != null);
const stamps = [...new Set(data.filter((d) => d[TIME] != null).map((d) => d[TIME]))].sort();
const hhmm = (iso) => new Date(iso).toISOString().slice(11, 16);
const labels = stamps.map(hhmm);

const series = [...new Set(data.map((d) => d[SERVICE]))].map((name) => {
  const byTime = new Map(present.filter((d) => d[SERVICE] === name).map((d) => [d[TIME], d[DEVIATION]]));
  const values = stamps.map((ts) => byTime.get(ts) ?? null);
  const peak = Math.max(0, ...values.filter((v) => v != null).map(Math.abs));
  return { name, values, peak };
});

// Most volatile row first: a clear focal point at the top of the stack.
const orderedSeries = [...series].sort((a, b) => b.peak - a.peak);

// Band geometry: three bands per polarity, each as tall as a third of the
// 90th-percentile magnitude, so the strongest swings reach the darkest band.
const N_BANDS = 3;
const magnitudes = present.map((d) => Math.abs(d[DEVIATION])).sort((a, b) => a - b);
const BAND_HEIGHT = Math.max(1, Math.round(magnitudes[Math.floor(0.9 * (magnitudes.length - 1))] / N_BANDS));

// Imprint diverging marks ramp, read at fixed positions, so a band has the same
// color in both themes (the neutral midpoint differs by under 1% of lightness).
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
// Imprint blue (palette 3) up, Imprint red (palette 5) down, the marks midpoint between.
const divStops = [[0, t.palette[4]], t.divMarks[1], [1, t.palette[2]]];
const posColors = Array.from({ length: N_BANDS }, (_, i) => rampAt(divStops, 0.5 + (0.5 * (i + 1)) / N_BANDS));
const negColors = Array.from({ length: N_BANDS }, (_, i) => rampAt(divStops, 0.5 - (0.5 * (i + 1)) / N_BANDS));

// --- Layout ------------------------------------------------------------------
// Append a wrapper instead of restyling #container directly — the harness sets
// #container's own inline width/height/position, which a `cssText` overwrite
// would clobber and collapse the mount to its content height.
const root = document.createElement("div");
root.style.cssText = `box-sizing:border-box; width:100%; height:100%; padding:26px 34px 20px 34px; display:flex; flex-direction:column; font-family:inherit;`;
document.getElementById("container").appendChild(root);

const title = document.createElement("div");
title.textContent = "horizon-basic · javascript · chartjs · anyplot.ai";
title.style.cssText = `color:${t.ink}; font-size:22px; font-weight:600; margin-bottom:5px;`;
root.appendChild(title);

const subtitle = document.createElement("div");
subtitle.textContent = `${DEVIATION} · ${series.length} services · each band spans ${BAND_HEIGHT} pp`;
subtitle.style.cssText = `color:${t.inkSoft}; font-size:16px; margin-bottom:12px;`;
root.appendChild(subtitle);

// Small legend explaining the folded color-intensity bands.
function legendGroup(label, colors) {
  const wrap = document.createElement("div");
  wrap.style.cssText = "display:flex; align-items:center; gap:8px;";
  const text = document.createElement("span");
  text.textContent = label;
  wrap.appendChild(text);
  const bar = document.createElement("div");
  bar.style.cssText = "display:flex; height:16px; border-radius:2px; overflow:hidden;";
  colors.forEach((c) => {
    const seg = document.createElement("div");
    seg.style.cssText = `width:26px; height:100%; background:${c};`;
    bar.appendChild(seg);
  });
  wrap.appendChild(bar);
  return wrap;
}
const legend = document.createElement("div");
legend.style.cssText = `display:flex; align-items:center; gap:24px; margin-bottom:14px; font-size:15px; color:${t.inkSoft};`;
legend.appendChild(legendGroup("above baseline, increasing →", posColors));
legend.appendChild(legendGroup("below baseline, increasing →", negColors));
root.appendChild(legend);

const LABEL_WIDTH = 160;

const rowsWrap = document.createElement("div");
rowsWrap.style.cssText = "display:flex; flex-direction:column; flex:1 1 auto; min-height:0; gap:5px;";
root.appendChild(rowsWrap);

function makeBandLayer(parent, values, bandIndex, color) {
  const canvas = document.createElement("canvas");
  canvas.style.cssText = "position:absolute; inset:0; width:100%; height:100%;";
  parent.appendChild(canvas);
  new Chart(canvas, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          data: values,
          borderWidth: 0,
          fill: "start",
          backgroundColor: color,
          pointRadius: 0,
          tension: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      layout: { padding: 0 },
      plugins: { legend: { display: false }, title: { display: false }, tooltip: { display: false } },
      scales: {
        x: { type: "category", offset: false, display: false, grid: { display: false } },
        y: {
          min: bandIndex * BAND_HEIGHT,
          max: (bandIndex + 1) * BAND_HEIGHT,
          display: false,
          grid: { display: false },
        },
      },
    },
  });
}

orderedSeries.forEach((s) => {
  const row = document.createElement("div");
  row.style.cssText = "display:flex; align-items:stretch; flex:1 1 auto; min-height:0;";

  const label = document.createElement("div");
  label.textContent = s.name;
  label.style.cssText = `flex:0 0 ${LABEL_WIDTH}px; width:${LABEL_WIDTH}px; display:flex; align-items:center; justify-content:flex-end; color:${t.ink}; font-size:16px; padding-right:12px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;`;
  row.appendChild(label);

  const plotWrap = document.createElement("div");
  plotWrap.style.cssText = `position:relative; flex:1 1 auto; min-width:0; background:${t.grid}; border-radius:2px;`;
  row.appendChild(plotWrap);

  const posValues = s.values.map((v) => (v == null ? null : Math.max(v, 0)));
  const negValues = s.values.map((v) => (v == null ? null : Math.max(-v, 0)));

  for (let i = 0; i < N_BANDS; i++) makeBandLayer(plotWrap, posValues, i, posColors[i]);
  for (let i = 0; i < N_BANDS; i++) makeBandLayer(plotWrap, negValues, i, negColors[i]);

  rowsWrap.appendChild(row);
});

// --- X-axis time labels (shared across all rows, drawn once at the bottom) --
const axisRow = document.createElement("div");
axisRow.style.cssText = "display:flex; margin-top:6px;";
const axisSpacer = document.createElement("div");
axisSpacer.style.cssText = `flex:0 0 ${LABEL_WIDTH}px;`;
axisRow.appendChild(axisSpacer);
const axisLabels = document.createElement("div");
axisLabels.style.cssText = `flex:1 1 auto; display:flex; justify-content:space-between; color:${t.inkSoft}; font-size:15px;`;
const N_TICKS = 6;
for (let i = 0; i < N_TICKS; i++) {
  const idx = Math.round((i / (N_TICKS - 1)) * (labels.length - 1));
  const span = document.createElement("span");
  span.textContent = labels[idx];
  axisLabels.appendChild(span);
}
axisRow.appendChild(axisLabels);
root.appendChild(axisRow);
