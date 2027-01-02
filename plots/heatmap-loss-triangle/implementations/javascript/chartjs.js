// anyplot.ai
// heatmap-loss-triangle: Actuarial Loss Development Triangle
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Accident Year";  // role: accident_year
const PERIOD = "Development Period (Years)";  // role: development_period
const AMOUNT = "Cumulative Paid Claims ($ thousands)";  // role: cumulative_amount
const PROJECTED = "Projected";  // role: is_projected

// Data: replace this block with your own records, one object per row
const ultimates = [18500, 19200, 17800, 20600, 21100, 19800, 22000, 20500, 19700, 21800];
const devPct = [0.30, 0.52, 0.68, 0.79, 0.87, 0.92, 0.96, 0.98, 0.99, 1.00];
const speeds = [1.12, 0.94, 1.05, 0.88, 1.08, 0.97, 1.15, 0.91, 1.02, 0.96];
const data = ultimates.flatMap((ult, r) =>
  devPct.map((pct, c) => ({
    [YEAR]: 2015 + r,
    [PERIOD]: c + 1,
    [AMOUNT]: r + c >= devPct.length ? null : Math.round(ult * (1 - (1 - pct) * speeds[r])),
    [PROJECTED]: r + c >= devPct.length,
  }))
);

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => d[YEAR]))].sort((a, b) => a - b);
const periods = [...new Set(data.map((d) => d[PERIOD]))].sort((a, b) => a - b);
const cell = (y, p) => data.find((d) => d[YEAR] === y && d[PERIOD] === p);

// Volume-weighted age-to-age factors from the observed cells of both periods
const ata = periods.slice(0, -1).map((p, c) => {
  const pairs = years
    .map((y) => [cell(y, p), cell(y, periods[c + 1])])
    .filter(([a, b]) => a && b && !a[PROJECTED] && !b[PROJECTED] && a[AMOUNT] != null && b[AMOUNT] != null);
  const den = pairs.reduce((s, [a]) => s + a[AMOUNT], 0);
  return den > 0 ? pairs.reduce((s, [, b]) => s + b[AMOUNT], 0) / den : null;
});

// Projected cells: the cell before it times the age-to-age factor of that step
years.forEach((y) => {
  periods.forEach((p, c) => {
    const d = cell(y, p);
    const before = c > 0 ? cell(y, periods[c - 1]) : null;
    if (d && d[PROJECTED] && before && before[AMOUNT] != null && ata[c - 1] != null) d[AMOUNT] = Math.round(before[AMOUNT] * ata[c - 1]);
  });
});
const amounts = data.map((d) => d[AMOUNT]).filter((v) => v != null);
const lo = Math.min(...amounts);
const hi = Math.max(...amounts);

// Evaluation diagonal: the step line along the last observed cell of every row
const edge = years.flatMap((y, r) => {
  const n = data.filter((d) => d[YEAR] === y && !d[PROJECTED]).length;
  return [{ x: n - 0.5, y: r }, { x: n - 0.5, y: r + 1 }];
});

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// text color with the higher contrast against a cell fill
const luminance = (hex) => {
  const lin = (k) => {
    const s = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
};
const textOn = (hex) => {
  const l = luminance(hex);
  const darkText = window.ANYPLOT_THEME === "dark" ? t.pageBg : t.ink;
  const lightText = window.ANYPLOT_THEME === "dark" ? t.ink : t.pageBg;
  return (l + 0.05) / (luminance(darkText) + 0.05) >= (luminance(lightText) + 0.05) / (l + 0.05) ? darkText : lightText;
};

// projected cells: the same ramp color under diagonal hatching
const hatched = (color) => {
  const tile = document.createElement("canvas");
  tile.width = tile.height = 20;
  const g = tile.getContext("2d");
  g.fillStyle = color;
  g.fillRect(0, 0, 20, 20);
  g.strokeStyle = textOn(color);
  g.globalAlpha = 0.45;
  g.lineWidth = 2.5;
  g.beginPath();
  [[0, 20, 20, 0], [-5, 5, 5, -5], [15, 25, 25, 15]].forEach(([x0, y0, x1, y1]) => { g.moveTo(x0, y0); g.lineTo(x1, y1); });
  g.stroke();
  const pattern = g.createPattern(tile, "repeat");
  pattern.setTransform(new DOMMatrix().scale(0.5));
  return pattern;
};

const fmt = (v) => (v == null ? "" : v.toLocaleString("en-US"));
const rampFill = (d) => rampAt(t.seqFields, d && d[AMOUNT] != null ? (d[AMOUNT] - lo) / (hi - lo) : NaN);

// one stacked bar dataset per accident year: ten unit-height cells, one per period
const cellSets = years.map((y) => {
  const rowCells = periods.map((p) => cell(y, p));
  const fills = rowCells.map((d) => rampFill(d));
  return {
    type: "bar",
    label: String(y),
    data: rowCells.map(() => 1),
    backgroundColor: rowCells.map((d, i) => (d && d[PROJECTED] ? hatched(fills[i]) : fills[i])),
    borderColor: t.pageBg,
    borderWidth: 3,
    grouped: false,
    order: 1,
    barPercentage: 1,
    categoryPercentage: 1,
    cellText: rowCells.map((d) => fmt(d && d[AMOUNT])),
    textColor: fills.map((f) => textOn(f.startsWith("#") ? f : t.pageBg)),
    cellFont: "600 17px sans-serif",
  };
});

const boundary = {
  type: "scatter",
  label: "Latest evaluation diagonal",
  data: edge,
  xAxisID: "xb",
  yAxisID: "yb",
  showLine: true,
  borderColor: t.ink,
  borderWidth: 5,
  pointRadius: 0,
  order: 0,
};

const factorRow = {
  type: "scatter",
  label: "Age-to-age factor",
  data: ata.map((f, c) => ({ x: c + 0.5, y: years.length + 0.5 })),
  xAxisID: "xb",
  yAxisID: "yb",
  pointRadius: 0,
  cellText: ata.map((f) => (f == null ? "" : f.toFixed(3))),
  textColor: ata.map(() => t.ink),
  cellFont: "600 18px sans-serif",
};

// writes each dataset's cellText at the center of its element
const cellLabels = {
  id: "cellLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    chart.data.datasets.forEach((ds, k) => {
      if (!ds.cellText) return;
      ctx.font = ds.cellFont;
      chart.getDatasetMeta(k).data.forEach((el, i) => {
        const { x, y, base } = el.getProps(["x", "y", "base"], true);
        const cy = base == null ? y : (y + base) / 2;
        ctx.fillStyle = ds.textColor[i];
        ctx.fillText(ds.cellText[i], x, cy);
      });
    });
    ctx.restore();
  },
};

const hiddenAxis = { display: false, grid: { display: false } };
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: { labels: periods, datasets: [...cellSets, boundary, factorRow] },
  plugins: [cellLabels],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 24, bottom: 14, left: 14 } },
    plugins: {
      title: { display: true, text: "heatmap-loss-triangle · javascript · chartjs · anyplot.ai", color: t.ink, font: { size: 28, weight: "bold" }, padding: { bottom: 14 } },
      subtitle: { display: true, text: AMOUNT, color: t.inkSoft, font: { size: 22 }, padding: { bottom: 10 } },
      tooltip: {
        filter: (item) => item.dataset.cellText != null && item.dataset.cellText[item.dataIndex] !== "",
        callbacks: {
          title: (items) => (items[0].dataset.type === "bar" ? `Accident year ${items[0].dataset.label}, period ${periods[items[0].dataIndex]}` : "Age-to-age factor"),
          label: (item) => (item.dataset.type === "bar" ? `${item.dataset.cellText[item.dataIndex]} ($ thousands)` : item.dataset.cellText[item.dataIndex]),
        },
      },
      legend: {
        position: "bottom",
        onClick: null,
        labels: {
          color: t.ink,
          font: { size: 20 },
          usePointStyle: true,
          pointStyleWidth: 44,
          padding: 30,
          generateLabels: () => [
            { text: "Actual (observed)", fillStyle: rampAt(t.seqFields, 0.55), strokeStyle: t.grid, lineWidth: 1, pointStyle: "rect", fontColor: t.ink },
            { text: "Projected (IBNR)", fillStyle: hatched(rampAt(t.seqFields, 0.55)), strokeStyle: t.grid, lineWidth: 1, pointStyle: "rect", fontColor: t.ink },
            { text: "Latest evaluation diagonal", fillStyle: t.ink, strokeStyle: t.ink, lineWidth: 5, pointStyle: "line", fontColor: t.ink },
          ],
        },
      },
    },
    scales: {
      x: {
        position: "top",
        offset: true,
        grid: { display: false },
        border: { display: false },
        ticks: { color: t.ink, font: { size: 22, weight: "bold" }, padding: 8 },
        title: { display: true, text: PERIOD, color: t.ink, font: { size: 22 }, padding: { bottom: 6 } },
      },
      y: {
        stacked: true,
        reverse: true,
        min: 0,
        max: years.length + 1,
        grid: { display: false },
        border: { display: false },
        afterBuildTicks: (scale) => {
          scale.ticks = [...years.map((y, r) => ({ value: r + 0.5, label: String(y) })), { value: years.length + 0.5, label: "ATA" }];
        },
        ticks: { color: t.ink, font: { size: 22, weight: "bold" }, padding: 8, callback: (v) => (v > years.length ? "ATA" : years[Math.floor(v)]) },
        title: { display: true, text: YEAR, color: t.ink, font: { size: 22 } },
      },
      xb: { ...hiddenAxis, type: "linear", offset: false, grace: 0, min: -0.5, max: periods.length - 0.5 },
      yb: { ...hiddenAxis, type: "linear", reverse: true, min: 0, max: years.length + 1 },
    },
  },
});
