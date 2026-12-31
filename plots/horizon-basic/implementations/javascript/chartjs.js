// anyplot.ai
// horizon-basic: Horizon Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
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

// Seeded generator: the browser has no seedable RNG
function lcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Columns: set these to your data's column names
const SERVICE = "Service"; // role: series
const TIME = "Time"; // role: date
const CPU = "CPU deviation (pp)"; // role: value

// Data: ten backend services, CPU deviation in percentage points from a 50%
// baseline, sampled every 5 minutes over 10 hours (121 points per series)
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
// No reading lies more than 45 pp from the 50% baseline, so CPU stays within 0-100%
const MAX_DEV = 45;
const data = names.flatMap((name, k) => {
  const rnd = lcg(1000 + k * 37);
  const amplitude = 15 + (k % 4) * 5;
  const period = 30 + (k % 3) * 10;
  const phase = k * 0.7;
  const rows = [];
  for (let i = 0; i <= 120; i++) {
    const wave = amplitude * Math.sin((2 * Math.PI * i) / period + phase);
    const noise = (rnd() - 0.5) * 10;
    const spike = rnd() < 0.04 ? (rnd() < 0.5 ? 1 : -1) * amplitude * 1.4 : 0;
    rows.push({
      [SERVICE]: name,
      [TIME]: new Date(Date.UTC(2024, 0, 1) + i * 5 * 60000).toISOString(),
      [CPU]: Math.max(-MAX_DEV, Math.min(MAX_DEV, wave + noise + spike)),
    });
  }
  return rows;
});

// Plot: one row per service, ordered by peak magnitude (most volatile first)
const services = [...new Set(data.map((d) => d[SERVICE]))];
const rowSeries = services.map((name) => {
  const rows = data.filter((d) => d[SERVICE] === name);
  const values = rows.map((d) => d[CPU]);
  const peak = Math.max(...values.filter((v) => v != null).map(Math.abs));
  return { name, values, peak };
});
const orderedSeries = rowSeries.sort((a, b) => b.peak - a.peak);
const times = data.filter((d) => d[SERVICE] === services[0]).map((d) => d[TIME]);
const labels = times.map((iso) => iso.slice(11, 16));
const N_POINTS = labels.length;

// Three bands per polarity; together they reach the largest |deviation|, so no band is cut flat
const N_BANDS = 3;
const maxDeviation = Math.max(...data.map((d) => Math.abs(d[CPU])).filter(Number.isFinite));
const BAND_HEIGHT = Math.max(1, Math.ceil(maxDeviation / N_BANDS));

// Imprint diverging ramp, page-colored midpoint: pale steps for small deviations, poles for large
const BLUE = t.divFields[t.divFields.length - 1][1];
const RED = t.divFields[0][1];
function hexToRgb(hex) {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function mix(hexA, hexB, frac) {
  const a = hexToRgb(hexA);
  const b = hexToRgb(hexB);
  const c = a.map((v, i) => Math.round(v + (b[i] - v) * frac));
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
}
const posColors = Array.from({ length: N_BANDS }, (_, i) => mix(t.pageBg, BLUE, (i + 1) / N_BANDS));
const negColors = Array.from({ length: N_BANDS }, (_, i) => mix(t.pageBg, RED, (i + 1) / N_BANDS));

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
subtitle.textContent = `${CPU} from 50% baseline · each band = ${BAND_HEIGHT} pp · ${services.length} services · 5-minute samples over 10 hours`;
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

  // Layer one transparent line chart per band; its y-scale is clamped to the band's window
  [posValues, negValues].forEach((values, polarity) => {
    const colors = polarity === 0 ? posColors : negColors;
    for (let bandIndex = 0; bandIndex < N_BANDS; bandIndex++) {
      const canvas = document.createElement("canvas");
      canvas.style.cssText = "position:absolute; inset:0; width:100%; height:100%;";
      plotWrap.appendChild(canvas);
      new Chart(canvas, {
        type: "line",
        data: {
          labels,
          datasets: [
            { data: values, borderWidth: 0, fill: "start", backgroundColor: colors[bandIndex], pointRadius: 0, tension: 0 },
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
  });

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
  const idx = Math.round((i / (N_TICKS - 1)) * (N_POINTS - 1));
  const span = document.createElement("span");
  span.textContent = labels[idx];
  axisLabels.appendChild(span);
}
axisRow.appendChild(axisLabels);
root.appendChild(axisRow);
