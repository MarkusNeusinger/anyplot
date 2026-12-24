// anyplot.ai
// candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 89/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const UP_COLOR = t.palette[0]; // Imprint green: up day (finance semantic)
const DOWN_COLOR = t.palette[4]; // Imprint matte red: down day (finance semantic)
const PROFILE_COLOR = t.palette[2]; // Imprint blue: the histogram, neither candle color

// Constants
const VALUE_AREA_SHARE = 0.7; // share of the volume the value area holds
const MIN_BINS = 20;
const MAX_BINS = 40;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const OPEN = "Open (USD)"; // role: open
const HIGH = "High (USD)"; // role: high
const LOW = "Low (USD)"; // role: low
const CLOSE = "Close (USD)"; // role: close
const VOLUME = "Volume (shares)"; // role: volume

// Data: replace this block with your own records, one object per row
// An invented biotech share: a climb, a sideways stretch, a jump on a trial readout, then a pullback
let seed = 20240304;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
};
const gauss = () => rand() + rand() + rand() + rand() - 2;
const days = [];
let price = 41.2;
const day = new Date("2024-03-04T00:00:00Z");
for (let i = 0; i < 90; i++) {
  while (day.getUTCDay() === 0 || day.getUTCDay() === 6) day.setUTCDate(day.getUTCDate() + 1);
  let drift = 0;
  let spread = 0.9;
  let vol = 1.6e6;
  if (i < 30) drift = 0.22;
  else if (i < 62) drift = (46.8 - price) * 0.15;
  else if (i < 65) {
    drift = 2.9;
    spread = 2.6;
    vol = 6.5e6;
  } else drift = -0.12;
  const open = price + gauss() * 0.3;
  const close = open + drift + gauss() * spread;
  const high = Math.max(open, close) + rand() * 0.9;
  const low = Math.min(open, close) - rand() * 0.9;
  days.push({
    [DATE]: day.toISOString().slice(0, 10),
    [OPEN]: Math.round(open * 100) / 100,
    [HIGH]: Math.round(high * 100) / 100,
    [LOW]: Math.round(low * 100) / 100,
    [CLOSE]: Math.round(close * 100) / 100,
    [VOLUME]: Math.round(vol * (0.75 + rand() * 0.6) * (1 + Math.abs(close - open) / 3)),
  });
  price = close;
  day.setUTCDate(day.getUTCDate() + 1);
}
const data = days;

// Plot: reads only data and the constants above
const unit = (CLOSE.match(/\(([^)]+)\)/) || [])[1] || "";
const priceTitle = unit ? `Price (${unit})` : "Price";
const fmtDate = (s) => new Date(s).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
const dates = data.map((d) => d[DATE]);
const ohlcOk = (d) => [OPEN, HIGH, LOW, CLOSE].every((k) => d[k] != null);
const candle = (d) => [d[OPEN], d[CLOSE], d[LOW], d[HIGH]];
const upData = data.map((d) => (ohlcOk(d) && d[CLOSE] >= d[OPEN] ? candle(d) : "-"));
const downData = data.map((d) => (ohlcOk(d) && d[CLOSE] < d[OPEN] ? candle(d) : "-"));

// Volume profile: equal bins from the lowest low to the highest high; a day's volume is spread evenly over its range
const rows = data.filter((d) => d[LOW] != null && d[HIGH] != null && d[VOLUME] != null);
const lo = Math.min(...rows.map((d) => d[LOW]));
const hi = Math.max(...rows.map((d) => d[HIGH]));
const nBins = Math.min(MAX_BINS, Math.max(MIN_BINS, Math.round(data.length / 3)));
const binH = (hi - lo) / nBins;
const binVol = new Array(nBins).fill(0);
rows.forEach((d) => {
  if (d[HIGH] === d[LOW]) {
    binVol[Math.min(nBins - 1, Math.floor((d[LOW] - lo) / binH))] += d[VOLUME];
    return;
  }
  for (let b = 0; b < nBins; b++) {
    const overlap = Math.min(d[HIGH], lo + (b + 1) * binH) - Math.max(d[LOW], lo + b * binH);
    if (overlap > 0) binVol[b] += (d[VOLUME] * overlap) / (d[HIGH] - d[LOW]);
  }
});
const total = binVol.reduce((a, b) => a + b, 0);
const maxVol = Math.max(...binVol);
const mid = (b) => lo + (b + 0.5) * binH;

// Point of control: the largest bin; on a tie the one nearer the middle of the range, then the lower one
let poc = -1;
binVol.forEach((v, b) => {
  if (v !== maxVol) return;
  if (poc < 0 || Math.abs(mid(b) - (lo + hi) / 2) < Math.abs(mid(poc) - (lo + hi) / 2)) poc = b;
});

// Value area: grow from the POC by the larger neighbour (tie: the nearer, then the upper) until 70 % is inside
let vaLo = poc;
let vaHi = poc;
let inside = binVol[poc];
while (inside < VALUE_AREA_SHARE * total && (vaLo > 0 || vaHi < nBins - 1)) {
  const up = vaHi < nBins - 1 ? binVol[vaHi + 1] : -1;
  const down = vaLo > 0 ? binVol[vaLo - 1] : -1;
  const takeUp = up > down || (up === down && vaHi + 1 - poc <= poc - (vaLo - 1));
  if (takeUp) inside += binVol[++vaHi];
  else inside += binVol[--vaLo];
}
const vaLabel = `Value area · ${((inside / total) * 100).toFixed(1)} % of volume`;
const pocPrice = mid(poc);

// One custom series per tone, so each legend glyph matches its bars
const binsWhere = (keep) =>
  binVol.map((v, b) => [b, v]).filter(([b, v]) => v > 0 && keep(b)).map(([b, v]) => [v, lo + b * binH, lo + (b + 1) * binH]);
const renderBin = (params, api) => {
  const [x0, y0] = api.coord([0, api.value(1)]);
  const [x1, y1] = api.coord([api.value(0), api.value(2)]);
  const rect = echarts.graphic.clipRectByRect(
    { x: x0, y: y1 + 1, width: x1 - x0, height: Math.max(1, y0 - y1 - 2) },
    params.coordSys
  );
  return rect && { type: "rect", shape: rect, style: api.style() };
};
const tint = (hex, a) => `rgba(${[1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16)).join(",")},${a})`;
const profileSeries = (name, binData, alpha, extra) => ({
  type: "custom",
  name,
  xAxisIndex: 1,
  yAxisIndex: 1,
  renderItem: renderBin,
  encode: { x: 0, y: [1, 2] },
  data: binData,
  itemStyle: { color: tint(PROFILE_COLOR, alpha), borderColor: PROFILE_COLOR, borderWidth: 1.5, ...extra },
  z: 2,
});

const pad = (hi - lo) * 0.03;
const priceAxis = {
  type: "value",
  min: lo - pad,
  max: hi + pad,
  splitLine: { lineStyle: { color: t.grid } },
  axisLine: { show: false },
  axisTick: { show: false },
};
const pocLine = (label) => ({
  silent: true,
  symbol: "none",
  lineStyle: { color: t.ink, type: "dashed", width: 1.5 },
  label,
  data: [{ yAxis: pocPrice }],
});

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  useUTC: true,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: "candlestick-volume-profile · javascript · echarts · anyplot.ai",
    left: "center",
    top: 16,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
  },
  legend: {
    top: 58,
    left: "center",
    itemWidth: 26,
    itemHeight: 16,
    itemGap: 28,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    data: ["Up day", "Down day", vaLabel, "Outside value area", "Point of control"],
  },
  grid: [
    { left: 96, right: 600, top: 110, bottom: 82 },
    { left: 1018, right: 168, top: 110, bottom: 82 },
  ],
  xAxis: [
    {
      type: "category",
      gridIndex: 0,
      data: dates,
      name: DATE,
      nameLocation: "middle",
      nameGap: 44,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14, formatter: fmtDate, interval: Math.ceil(data.length / 9) - 1 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    {
      type: "value",
      gridIndex: 1,
      min: 0,
      max: maxVol * 1.04,
      name: `${VOLUME.replace(/\s*\(.*\)$/, "")} at price (millions)`,
      nameLocation: "middle",
      nameGap: 44,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      splitNumber: 4,
      axisLabel: {
        color: t.inkSoft,
        fontSize: 14,
        showMaxLabel: false,
        formatter: (v) => (v === 0 ? "0" : `${+(v / 1e6).toFixed(1)}M`),
      },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
  ],
  yAxis: [
    {
      ...priceAxis,
      gridIndex: 0,
      name: priceTitle,
      nameLocation: "middle",
      nameGap: 62,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14, showMinLabel: false, showMaxLabel: false },
    },
    { ...priceAxis, gridIndex: 1, axisLabel: { show: false } },
  ],
  series: [
    {
      type: "candlestick",
      name: "Up day",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: upData,
      barMaxWidth: 14,
      itemStyle: { color: UP_COLOR, color0: UP_COLOR, borderColor: UP_COLOR, borderColor0: UP_COLOR, borderWidth: 1.5 },
      markLine: pocLine({ show: false }),
      z: 3,
    },
    {
      type: "candlestick",
      name: "Down day",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: downData,
      barMaxWidth: 14,
      itemStyle: { color: DOWN_COLOR, color0: DOWN_COLOR, borderColor: DOWN_COLOR, borderColor0: DOWN_COLOR, borderWidth: 1.5 },
      z: 3,
    },
    profileSeries(vaLabel, binsWhere((b) => b >= vaLo && b <= vaHi && b !== poc), 0.7),
    profileSeries("Outside value area", binsWhere((b) => b < vaLo || b > vaHi), 0.22),
    {
      ...profileSeries("Point of control", binsWhere((b) => b === poc), 1, { borderColor: t.ink, borderWidth: 2 }),
      markLine: pocLine({
        show: true,
        position: "end",
        formatter: `POC ${pocPrice.toFixed(2)} ${unit}`.trim(),
        color: t.ink,
        fontSize: 15,
        fontWeight: 600,
      }),
    },
  ],
});
