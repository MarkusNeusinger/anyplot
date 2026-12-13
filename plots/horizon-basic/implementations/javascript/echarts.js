// anyplot.ai
// horizon-basic: Horizon Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const SECTOR = "Sector"; // role: series
const DEVIATION = "Deviation from sector avg (%)"; // role: value

// Data: replace this block with your own records, one object per row
const sectorNames = [
  "Technology", "Energy", "Healthcare", "Financials", "Industrials",
  "Materials", "Utilities", "Consumer", "Real Estate", "Telecom",
];
const T = 60;
let seed = 42;
const rand = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const data = sectorNames.flatMap((sector) => {
  let value = (rand() - 0.5) * 8;
  const drift = (rand() - 0.5) * 0.3;
  const volatility = 1.8 + rand() * 1.4;
  const reversion = 0.06 + rand() * 0.04;
  return Array.from({ length: T }, (_, i) => {
    value += drift + (rand() - 0.5) * volatility - reversion * value;
    return {
      [DATE]: new Date(Date.UTC(2024, 0, 2 + i)).toISOString().slice(0, 10),
      [SECTOR]: sector,
      [DEVIATION]: Math.round(value * 10) / 10,
    };
  });
});

// Plot: reads only data and the constants above
const sectors = [...new Set(data.map((d) => d[SECTOR]))];
const dates = [...new Set(data.map((d) => d[DATE]))];
const N = sectors.length;
const rawValues = sectors.map((s) => dates.map((dt) => data.find((d) => d[SECTOR] === s && d[DATE] === dt)?.[DEVIATION] ?? null));
const mean = (a) => {
  const v = a.filter((x) => x != null);
  return v.length ? v.reduce((x, y) => x + y, 0) / v.length : 0;
};
// Rows sorted by mean deviation, strongest first
const order = sectors.map((_, i) => i).sort((a, b) => mean(rawValues[b]) - mean(rawValues[a]));
const rowNames = order.map((i) => sectors[i]);
const seriesValues = order.map((i) => rawValues[i]);
const dayLabels = dates.map((dt) => {
  const d = new Date(dt);
  return `${d.getUTCMonth() + 1}/${d.getUTCDate()}`;
});

// Horizon folding: K overlapping bands per row, opacity encodes magnitude
const K = 3;
const maxAbs = Math.max(...data.filter((d) => d[DEVIATION] != null).map((d) => Math.abs(d[DEVIATION])));
const BAND_H = Math.ceil(maxAbs / K); // value range per band, shared by every row
const BAND_OPACITY = [0.35, 0.65, 1.0];
const POS_COLOR = t.divMarks[2][1]; // blue, above the sector average
const NEG_COLOR = t.divMarks[0][1]; // red, below the sector average

function bandValue(v, k) {
  if (v == null) return null;
  return Math.min(BAND_H, Math.max(0, v - k * BAND_H));
}

// --- Layout (derived from the mount size so it holds for any canvas) -------
const W = size.width;
const H = size.height;
const titleH = Math.round(H * 0.08);
const legendH = Math.round(H * 0.05);
const bottomAxisH = Math.round(H * 0.06);
const leftMargin = Math.round(W * 0.115);
const rightMargin = Math.round(W * 0.03);
const rowGap = Math.round(H * 0.009);
const rowsTop = titleH + legendH;
const rowsAvail = H - bottomAxisH - rowsTop;
const rowH = Math.floor((rowsAvail - (N - 1) * rowGap) / N);
const rowTop = (i) => rowsTop + i * (rowH + rowGap);

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Grids, axes, series (one row per sector) -------------------------------
const grid = [];
const xAxis = [];
const yAxis = [];
const series = [];
const graphic = [];

for (let i = 0; i < N; i++) {
  grid.push({
    left: leftMargin,
    right: rightMargin,
    top: rowTop(i),
    height: rowH,
  });

  const isLastRow = i === N - 1;
  xAxis.push({
    type: "category",
    data: dayLabels,
    gridIndex: i,
    boundaryGap: false,
    axisLabel: {
      show: isLastRow,
      color: t.inkSoft,
      fontSize: 14,
      interval: Math.round(dayLabels.length / 6),
    },
    axisTick: { show: false },
    axisLine: { show: true, lineStyle: { color: t.grid } },
    splitLine: { show: false },
  });

  yAxis.push({
    type: "value",
    min: 0,
    max: BAND_H,
    gridIndex: i,
    axisLabel: { show: false },
    axisTick: { show: false },
    axisLine: { show: false },
    splitLine: { show: false },
  });

  for (let k = 0; k < K; k++) {
    series.push({
      type: "line",
      xAxisIndex: i,
      yAxisIndex: i,
      data: seriesValues[i].map((v) => bandValue(v, k)),
      showSymbol: false,
      silent: true,
      clip: true,
      lineStyle: { width: 0 },
      areaStyle: { color: POS_COLOR, opacity: BAND_OPACITY[k] },
      z: k + 1,
    });
    series.push({
      type: "line",
      xAxisIndex: i,
      yAxisIndex: i,
      data: seriesValues[i].map((v) => bandValue(v == null ? null : -v, k)),
      showSymbol: false,
      silent: true,
      clip: true,
      lineStyle: { width: 0 },
      areaStyle: { color: NEG_COLOR, opacity: BAND_OPACITY[k] },
      z: k + 1,
    });
  }

  graphic.push({
    type: "text",
    left: 16,
    top: rowTop(i) + rowH / 2 - 8,
    style: {
      text: rowNames[i],
      fill: t.inkSoft,
      font: "500 15px sans-serif",
    },
  });
}

// --- Stepped legend: a piecewise visualMap, one swatch per band and sign ----
// Each swatch shows the colour a band takes after layering over the lower
// bands, so it matches the fill in the rows.
const hexToRgb = (c) => [0, 1, 2].map((k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16));
const layered = (hue) => {
  let rgb = hexToRgb(t.pageBg);
  return BAND_OPACITY.map((a) => {
    const h = hexToRgb(hue);
    rgb = rgb.map((v, k) => Math.round(v + (h[k] - v) * a));
    return "#" + rgb.map((v) => v.toString(16).padStart(2, "0")).join("");
  });
};
const posSteps = layered(POS_COLOR);
const negSteps = layered(NEG_COLOR);
const minus = "\u2212";
const pieces = [
  ...Array.from({ length: K }, (_, j) => {
    const k = K - 1 - j;
    return { min: -(k + 1) * BAND_H, max: -k * BAND_H, color: negSteps[k], label: `${minus}${(k + 1) * BAND_H} to ${minus}${k * BAND_H}` };
  }),
  ...Array.from({ length: K }, (_, k) => ({
    min: k * BAND_H, max: (k + 1) * BAND_H, color: posSteps[k], label: `+${k * BAND_H} to +${(k + 1) * BAND_H}`,
  })),
];
const legendX = Math.round(W * 0.5);
graphic.push({
  type: "text",
  left: legendX,
  top: titleH - 6,
  style: { text: DEVIATION, fill: t.inkSoft, font: "14px sans-serif" },
});
const visualMap = {
  type: "piecewise",
  pieces,
  orient: "horizontal",
  left: legendX,
  top: titleH + 12,
  itemWidth: 26,
  itemHeight: 16,
  itemGap: 14,
  seriesIndex: [],
  textStyle: { color: t.inkSoft, fontSize: 13 },
};

// --- Option -------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Sector Return Deviation · horizon-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: Math.round(titleH * 0.28),
    textStyle: { color: t.ink, fontSize: 26, fontWeight: 500 },
  },
  visualMap,
  grid,
  xAxis,
  yAxis,
  series,
  graphic,
});
