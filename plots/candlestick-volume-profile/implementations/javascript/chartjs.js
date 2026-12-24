// anyplot.ai
// candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const BIN_COUNT = 30; // equal price bins from the lowest low to the highest high
const VALUE_AREA_SHARE = 0.7; // the value area grows until it holds this share of the volume
const PRICE_UNIT = "USD";

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const OPEN = "Open"; // role: open
const HIGH = "High"; // role: high
const LOW = "Low"; // role: low
const CLOSE = "Close"; // role: close
const VOLUME = "Volume (shares)"; // role: volume

// Data: replace this block with your own records, one object per row
// An invented share of a hobby and craft-supplies retailer, March to July 2024:
// a steady climb, a long sideways range, a sharp drop after earnings and a slow recovery
const data = (() => {
  let seed = 20240304;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const noise = () => rand() + rand() + rand() - 1.5;
  const rows = [];
  const day = new Date("2024-03-04T00:00:00Z");
  let close = 38.2;
  let range = 46;
  while (rows.length < 96) {
    const weekday = day.getUTCDay();
    if (weekday !== 0 && weekday !== 6) {
      const i = rows.length;
      let drift = 0;
      let swing = 0.55;
      let crowd = 1;
      if (i < 26) drift = 0.32;
      else if (i < 60) drift = (range - close) * 0.25;
      else if (i < 66) [drift, swing, crowd] = [-1.15, 0.9, 2.4];
      else if (i === 66) [drift, swing, crowd] = [0.2, 0.7, 1.6];
      else drift = 0.07;
      if (i === 26) range = close;
      const open = close + noise() * 0.25;
      close = open + drift + noise() * swing;
      const high = Math.max(open, close) + rand() * swing * 0.9;
      const low = Math.min(open, close) - rand() * swing * 0.9;
      const volume = Math.round((1.1e6 + rand() * 0.6e6) * crowd * (1 + Math.abs(close - open) * 0.35));
      rows.push({
        [DATE]: day.toISOString().slice(0, 10),
        [OPEN]: +open.toFixed(2),
        [HIGH]: +high.toFixed(2),
        [LOW]: +low.toFixed(2),
        [CLOSE]: +close.toFixed(2),
        [VOLUME]: volume,
      });
    }
    day.setUTCDate(day.getUTCDate() + 1);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const days = data.filter(
  (d) => d[DATE] != null && [OPEN, HIGH, LOW, CLOSE].every((k) => Number.isFinite(d[k]))
);
const candles = days.map((d) => ({
  x: new Date(d[DATE]).getTime(),
  open: d[OPEN],
  high: d[HIGH],
  low: d[LOW],
  close: d[CLOSE],
  volume: Number.isFinite(d[VOLUME]) ? d[VOLUME] : 0,
  up: d[CLOSE] >= d[OPEN],
}));

// Volume profile: each day's volume spread evenly from its low to its high, split over the bins by overlap
const priceLow = Math.min(...candles.map((c) => c.low));
const priceHigh = Math.max(...candles.map((c) => c.high));
const binHeight = (priceHigh - priceLow) / BIN_COUNT || 1;
const binVolume = new Array(BIN_COUNT).fill(0);
const binOf = (price) => Math.min(BIN_COUNT - 1, Math.floor((price - priceLow) / binHeight));
candles.forEach((c) => {
  if (c.high === c.low) {
    binVolume[binOf(c.low)] += c.volume;
    return;
  }
  for (let b = binOf(c.low); b <= binOf(c.high); b++) {
    const overlap = Math.min(c.high, priceLow + (b + 1) * binHeight) - Math.max(c.low, priceLow + b * binHeight);
    if (overlap > 0) binVolume[b] += (c.volume * overlap) / (c.high - c.low);
  }
});
const binMid = (b) => priceLow + (b + 0.5) * binHeight;
const totalVolume = binVolume.reduce((a, v) => a + v, 0);

// Point of control: the largest bin; a tie goes to the bin nearest the middle of the range, then the lower one
const rangeMid = (priceLow + priceHigh) / 2;
const poc = binVolume.reduce((best, v, b) => {
  if (v > binVolume[best]) return b;
  if (v === binVolume[best] && Math.abs(binMid(b) - rangeMid) < Math.abs(binMid(best) - rangeMid)) return b;
  return best;
}, 0);

// Value area: grow from the POC by the larger neighbor until the share is reached; a tie goes to the one above
let [vaLow, vaHigh] = [poc, poc];
let vaVolume = binVolume[poc];
while (vaVolume < VALUE_AREA_SHARE * totalVolume && (vaLow > 0 || vaHigh < BIN_COUNT - 1)) {
  const below = vaLow > 0 ? binVolume[vaLow - 1] : -Infinity;
  const above = vaHigh < BIN_COUNT - 1 ? binVolume[vaHigh + 1] : -Infinity;
  if (above >= below) vaVolume += binVolume[++vaHigh];
  else vaVolume += binVolume[--vaLow];
}
const vaPercent = ((100 * vaVolume) / totalVolume).toFixed(1);
const pocPrice = binMid(poc);
const pocLabel = `POC ${pocPrice.toFixed(2)} ${PRICE_UNIT}`;

const UP = t.palette[0];
const DOWN = t.palette[4];
const PROFILE = t.palette[2];
const alpha = (hex, a) => hex + Math.round(a * 255).toString(16).padStart(2, "0");
const inArea = (b) => b >= vaLow && b <= vaHigh;
const profileBar = (keep) =>
  binVolume.map((v, b) => ({ y: binMid(b), x: keep(b) && v > 0 ? v : null }));

const firstDay = candles[0].x;
const lastDay = candles[candles.length - 1].x;
const dayMs = 86400000;
const pricePad = (priceHigh - priceLow) * 0.04;
const weekStep = 7 * dayMs * Math.max(1, Math.round((lastDay - firstDay) / (7 * dayMs) / 6));
const fmtVolume = (v) =>
  v >= 1e6 ? `${+(v / 1e6).toFixed(1)}M` : v > 0 ? `${Math.round(v / 1e3)}k` : "0";
// the axis bounds are padded values, so their ticks are dropped and only the round steps stay
const innerTicks = (axis) => {
  axis.ticks = axis.ticks.slice(axis.options.min > 0 ? 1 : 0, -1);
};
const priceMin = priceLow - pricePad;
const priceMax = priceHigh + pricePad;

// Writes the POC price in the right margin of the candle panel, next to the end of its line
const pocLabelPlugin = {
  id: "pocLabel",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const x = scales.x.getPixelForValue(lastDay + dayMs) + 10;
    const y = scales.y.getPixelForValue(pocPrice);
    ctx.save();
    ctx.font = "600 15px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(pocLabel, x, y);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  data: {
    datasets: [
      {
        type: "bar",
        label: "Wick",
        data: candles.map((c) => ({ x: c.x, y: [c.low, c.high] })),
        backgroundColor: candles.map((c) => (c.up ? UP : DOWN)),
        barThickness: 2,
        grouped: false,
        xAxisID: "x",
        order: 2,
      },
      {
        type: "bar",
        label: "Up day (close ≥ open)",
        data: candles.map((c) => ({ x: c.x, y: c.up ? [c.open, c.close] : null })),
        backgroundColor: UP,
        borderColor: UP,
        grouped: false,
        minBarLength: 2,
        barPercentage: 0.75,
        categoryPercentage: 1,
        xAxisID: "x",
        order: 1,
      },
      {
        type: "bar",
        label: "Down day (close < open)",
        data: candles.map((c) => ({ x: c.x, y: c.up ? null : [c.close, c.open] })),
        backgroundColor: DOWN,
        borderColor: DOWN,
        grouped: false,
        minBarLength: 2,
        barPercentage: 0.75,
        categoryPercentage: 1,
        xAxisID: "x",
        order: 1,
      },
      {
        type: "bar",
        label: `Value area · ${vaPercent} % of volume`,
        indexAxis: "y",
        data: profileBar(inArea),
        backgroundColor: binVolume.map((_, b) => (b === poc ? PROFILE : alpha(PROFILE, 0.72))),
        borderColor: binVolume.map((_, b) => (b === poc ? t.ink : t.pageBg)),
        borderWidth: binVolume.map((_, b) => (b === poc ? 2 : 1)),
        barPercentage: 1,
        categoryPercentage: 1,
        grouped: false,
        xAxisID: "volume",
        yAxisID: "profile",
        order: 3,
      },
      {
        type: "bar",
        label: "Volume outside value area",
        indexAxis: "y",
        data: profileBar((b) => !inArea(b)),
        backgroundColor: alpha(PROFILE, 0.35),
        borderColor: t.pageBg,
        borderWidth: 1,
        barPercentage: 1,
        categoryPercentage: 1,
        grouped: false,
        xAxisID: "volume",
        yAxisID: "profile",
        order: 3,
      },
      {
        type: "line",
        label: `Point of control (largest bin) · ${pocLabel}`,
        data: [
          { x: firstDay - dayMs, y: pocPrice },
          { x: lastDay + dayMs, y: pocPrice },
        ],
        borderColor: t.ink,
        borderWidth: 2,
        borderDash: [10, 6],
        pointRadius: 0,
        pointHoverRadius: 0,
        xAxisID: "x",
        order: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 6, right: 24, bottom: 6, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "candlestick-volume-profile · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
      },
      subtitle: {
        display: true,
        text: `Hobby and craft-supplies retailer, daily share price with volume by price over ${candles.length} trading days`,
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 8 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 15 },
          boxWidth: 26,
          boxHeight: 14,
          padding: 18,
          usePointStyle: true,
          pointStyleWidth: 26,
          filter: (item) => item.text !== "Wick",
          // boxes for the filled marks, a short dashed line for the point-of-control line
          generateLabels: (chart) =>
            Chart.defaults.plugins.legend.labels.generateLabels(chart).map((item) => {
              const isLine = chart.data.datasets[item.datasetIndex].type === "line";
              return { ...item, pointStyle: isLine ? "line" : "rect", borderRadius: 0 };
            }),
        },
      },
      tooltip: {
        callbacks: {
          label: (ctx) =>
            ctx.dataset.xAxisID === "volume"
              ? `${fmtVolume(ctx.parsed.x)} shares`
              : `${ctx.dataset.label}: ${ctx.formattedValue}`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        position: "bottom",
        stack: "panels",
        stackWeight: 2.6,
        offset: false,
        min: firstDay - 2 * dayMs,
        // room right of the last candle for the POC label
        max: lastDay + (lastDay - firstDay) * 0.2,
        grid: { display: false },
        border: { color: t.inkSoft },
        // date ticks start on the first trading day and follow at even steps
        afterBuildTicks: (axis) => {
          const ticks = [];
          for (let v = firstDay; v <= lastDay + dayMs; v += weekStep) ticks.push({ value: v });
          axis.ticks = ticks;
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          maxRotation: 0,
          callback: (v) => (v <= lastDay + dayMs ? new Date(v).toISOString().slice(0, 10) : ""),
        },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      volume: {
        type: "linear",
        position: "bottom",
        stack: "panels",
        stackWeight: 1,
        offset: false,
        min: 0,
        max: Math.max(...binVolume) * 1.08,
        grid: { color: t.grid },
        border: { color: t.inkSoft },
        afterBuildTicks: innerTicks,
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 6, callback: (v) => fmtVolume(v) },
        title: { display: true, text: "Volume at price (shares)", color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: priceMin,
        max: priceMax,
        afterBuildTicks: innerTicks,
        grid: { color: t.grid },
        border: { display: false },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => v.toFixed(2) },
        title: { display: true, text: `Share price (${PRICE_UNIT})`, color: t.ink, font: { size: 16 } },
      },
      // the profile's own index axis, identical to the price axis, so its bars take the bin height
      // offset: false, because a bar chart's index axis pads both ends by half a bar by default
      profile: { type: "linear", display: false, offset: false, min: priceMin, max: priceMax },
    },
  },
  plugins: [pocLabelPlugin],
});
