// anyplot.ai
// candlestick-volume: Stock Candlestick Chart with Volume
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;
const upColor = t.palette[0]; // #009E73 brand green — bullish (close >= open)
const downColor = t.palette[4]; // #AE3030 matte red — bearish (close < open), finance semantic exception

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const OPEN = "Open (USD)"; // role: open
const HIGH = "High (USD)"; // role: high
const LOW = "Low (USD)"; // role: low
const CLOSE = "Close (USD)"; // role: close
const VOLUME = "Volume (shares)"; // role: volume

// Data: replace this block with your own records, one object per trading day
// (dates as ISO strings, absent values as null)
const data = (() => {
  // deterministic LCG walk, seed 42
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const records = [];
  const cursor = new Date(Date.UTC(2025, 0, 2));
  let prevClose = 182.5;
  while (records.length < 60) {
    const weekday = cursor.getUTCDay();
    if (weekday !== 0 && weekday !== 6) {
      const open = prevClose + (rand() - 0.5) * 1.6;
      const drift = (rand() - 0.47) * 4.2;
      const close = open + drift;
      const high = Math.max(open, close) + rand() * 1.9;
      const low = Math.min(open, close) - rand() * 1.9;
      records.push({
        [DATE]: cursor.toISOString().slice(0, 10),
        [OPEN]: Math.round(open * 100) / 100,
        [HIGH]: Math.round(high * 100) / 100,
        [LOW]: Math.round(low * 100) / 100,
        [CLOSE]: Math.round(close * 100) / 100,
        [VOLUME]: Math.round(1.1e6 + Math.abs(drift) * 3.6e5 + rand() * 5.5e5),
      });
      prevClose = close;
    }
    cursor.setUTCDate(cursor.getUTCDate() + 1);
  }
  return records;
})();

// Plot: reads only data and the constants above
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dateLabels = data.map((d) => {
  const day = new Date(d[DATE]);
  return `${MONTHS[day.getUTCMonth()]} ${day.getUTCDate()}`;
});
const barColors = data.map((d) => (d[CLOSE] >= d[OPEN] ? upColor : downColor));

// Zoom the price axis to the data range instead of $0 — standard OHLC
// convention, and it keeps the candle bodies/wicks legible on a 60-day span.
const dataHigh = Math.max(...data.map((d) => d[HIGH]).filter((v) => v != null));
const dataLow = Math.min(...data.map((d) => d[LOW]).filter((v) => v != null));
const pricePad = (dataHigh - dataLow) * 0.12;
const priceMin = Math.floor(dataLow - pricePad);
const priceMax = Math.ceil(dataHigh + pricePad);

// Both panes share the same category count but only every Nth label is
// shown — pruning identical tick indices on both x-scales keeps gridlines
// pixel-aligned across the two panes (spec: "grid lines ... aligned").
const TICK_STEP = 8;
// Candle body and volume bar take the same share of a day's slot, so they
// share one width and one center line and neighbors stay clear at any count.
const BODY_SHARE = 0.6;
function pruneTicks(scale) {
  scale.ticks = scale.ticks.filter((_, i) => i % TICK_STEP === 0);
}

// --- Mount: two stacked panes sharing a category axis ----------------------
const wrapper = document.createElement("div");
wrapper.style.display = "flex";
wrapper.style.flexDirection = "column";
wrapper.style.width = "100%";
wrapper.style.height = "100%";
document.getElementById("container").appendChild(wrapper);

const pricePane = document.createElement("div");
pricePane.style.flex = "0 0 72%";
pricePane.style.minHeight = "0";
wrapper.appendChild(pricePane);

const volumePane = document.createElement("div");
volumePane.style.flex = "0 0 28%";
volumePane.style.minHeight = "0";
wrapper.appendChild(volumePane);

const priceCanvas = document.createElement("canvas");
pricePane.appendChild(priceCanvas);
const volumeCanvas = document.createElement("canvas");
volumePane.appendChild(volumeCanvas);

// --- Title, sized to the mandated title-length formula ---------------------
const TITLE = "Ombrivale Inc. (OMBV) · candlestick-volume · javascript · chartjs · anyplot.ai";
const titleFontSize = TITLE.length > 67 ? Math.round(22 * (67 / TITLE.length)) : 22;

// --- Tooltip text, identical in both panes ---------------------------------
const fullDate = (i) => {
  const day = new Date(data[i][DATE]);
  return `${MONTHS[day.getUTCMonth()]} ${day.getUTCDate()}, ${day.getUTCFullYear()}`;
};
const tooltipLines = (i) => {
  const d = data[i];
  return [
    `Open ${d[OPEN].toFixed(2)}`,
    `High ${d[HIGH].toFixed(2)}`,
    `Low ${d[LOW].toFixed(2)}`,
    `Close ${d[CLOSE].toFixed(2)}`,
    `Volume ${(d[VOLUME] / 1e6).toFixed(2)}M`,
  ];
};
const tooltipOptions = {
  // the price pane holds two datasets per day; one box per day is enough
  filter: (item) => item.datasetIndex === 0,
  backgroundColor: t.elevatedBg,
  titleColor: t.ink,
  bodyColor: t.inkSoft,
  borderColor: t.grid,
  borderWidth: 1,
  callbacks: {
    title: (items) => fullDate(items[0].dataIndex),
    label: (item) => tooltipLines(item.dataIndex),
  },
};

// --- Synced crosshair: a local plugin, no chartjs-chart-* package ----------
// Only draws once a real mousemove event fires on either pane — never baked
// into the static screenshot, so the light/dark PNGs stay crosshair-free.
const sharedHover = { index: null };
let priceChart;
let volumeChart;

const syncCrosshair = {
  id: "syncCrosshair",
  afterEvent(chart, args) {
    const event = args.event;
    let next = sharedHover.index;
    if (event.type === "mousemove") {
      const points = chart.getElementsAtEventForMode(event, "index", { intersect: false }, true);
      if (points.length) next = points[0].index;
    } else if (event.type === "mouseout") {
      next = null;
    }
    if (next === sharedHover.index) return;
    sharedHover.index = next;
    args.changed = true;
    const other = chart === priceChart ? volumeChart : priceChart;
    if (other) other.draw();
  },
  afterDraw(chart) {
    if (sharedHover.index === null) return;
    const el = chart.getDatasetMeta(0).data[sharedHover.index];
    if (!el) return;
    const { ctx, chartArea } = chart;
    ctx.save();
    ctx.strokeStyle = t.ink;
    ctx.globalAlpha = 0.35;
    ctx.lineWidth = 1;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(el.x, chartArea.top);
    ctx.lineTo(el.x, chartArea.bottom);
    ctx.stroke();
    ctx.restore();
  },
};

// --- Price pane: candlestick built from two overlaid floating-bar datasets -
priceChart = new Chart(priceCanvas, {
  type: "bar",
  data: {
    labels: dateLabels,
    datasets: [
      {
        label: "High-Low",
        data: data.map((d) => [d[LOW], d[HIGH]]),
        backgroundColor: barColors,
        barThickness: 2,
        grouped: false,
        order: 1,
      },
      {
        label: "Open-Close",
        data: data.map((d) => [Math.min(d[OPEN], d[CLOSE]), Math.max(d[OPEN], d[CLOSE])]),
        backgroundColor: barColors,
        barPercentage: BODY_SHARE,
        categoryPercentage: 1,
        grouped: false,
        order: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 28 } },
    interaction: { mode: "index", intersect: false },
    plugins: {
      title: { display: true, text: TITLE, color: t.ink, font: { size: titleFontSize, weight: "500" } },
      legend: {
        display: true,
        position: "top",
        align: "end",
        onClick: () => {},
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          boxWidth: 14,
          generateLabels: () => [
            { text: "Bullish (close ≥ open)", fillStyle: upColor, strokeStyle: upColor, fontColor: t.inkSoft },
            { text: "Bearish (close < open)", fillStyle: downColor, strokeStyle: downColor, fontColor: t.inkSoft },
          ],
        },
      },
      tooltip: tooltipOptions,
    },
    scales: {
      x: {
        ticks: { display: false },
        grid: { color: t.grid, offset: false },
        afterBuildTicks: pruneTicks,
      },
      y: {
        min: priceMin,
        max: priceMax,
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `$${v}` },
        grid: { color: t.grid },
        title: { display: true, text: "Price (USD)", color: t.ink, font: { size: 16 } },
        afterFit: (scale) => {
          scale.width = 76;
        },
      },
    },
  },
  plugins: [syncCrosshair],
});

// --- Volume pane: bars colored by the same day's up/down direction ---------
volumeChart = new Chart(volumeCanvas, {
  type: "bar",
  data: {
    labels: dateLabels,
    datasets: [
      {
        label: VOLUME,
        data: data.map((d) => d[VOLUME]),
        backgroundColor: barColors,
        barPercentage: BODY_SHARE,
        categoryPercentage: 1,
        grouped: false,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 28 } },
    interaction: { mode: "index", intersect: false },
    plugins: {
      title: { display: false },
      legend: { display: false },
      tooltip: tooltipOptions,
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 13 }, maxRotation: 0 },
        grid: { color: t.grid, offset: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
        afterBuildTicks: pruneTicks,
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 13 }, callback: (v) => `${(v / 1e6).toFixed(1)}M`, maxTicksLimit: 4 },
        grid: { color: t.grid },
        title: { display: true, text: VOLUME, color: t.ink, font: { size: 14 } },
        afterFit: (scale) => {
          scale.width = 76;
        },
      },
    },
  },
  plugins: [syncCrosshair],
});
