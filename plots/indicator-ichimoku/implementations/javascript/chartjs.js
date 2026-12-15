// anyplot.ai
// indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants: standard Ichimoku parameters, true for any data
const TENKAN_PERIOD = 9;
const KIJUN_PERIOD = 26;
const SPAN_B_PERIOD = 52;
const WEEKEND = [0, 6]; // UTC weekdays with no trading (Sunday, Saturday)
const SHIFT = 26; // spans run this many periods ahead, the Chikou Span this many behind

// Columns: set these to your data's column names
const DATE = "Trading Date";  // role: date
const OPEN = "Open";  // role: open
const HIGH = "High";  // role: high
const LOW = "Low";  // role: low
const CLOSE = "Close";  // role: close
const TENKAN = "Tenkan-sen";  // role: tenkan_sen
const KIJUN = "Kijun-sen";  // role: kijun_sen
const SPAN_A = "Senkou Span A";  // role: senkou_span_a
const SPAN_B = "Senkou Span B";  // role: senkou_span_b
const CHIKOU = "Chikou Span";  // role: chikou_span
const PRICE = "Price (USD)";  // role: extra

// Data: replace this block with your own records, one object per row.
// Each indicator value sits on the row it is computed at; the plot shifts it.
const data = (() => {
  // Seeded LCG for reproducible pseudo-random data
  let seed = 42;
  const rng = () => {
    seed = (seed * 1664525 + 1013904223) & 0xffffffff;
    return (seed >>> 0) / 0xffffffff;
  };
  const randn = () => Math.sqrt(-2 * Math.log(rng() + 1e-10)) * Math.cos(2 * Math.PI * rng());

  // i-th business day from Tue 2023-01-03: weekends are skipped
  const businessDay = (i) => {
    const d = new Date(Date.UTC(2023, 0, 3 + i + 2 * Math.floor((i + 1) / 5)));
    return d.toISOString().slice(0, 10);
  };

  const n = 180;
  const opens = [], closes = [], highs = [], lows = [];
  let price = 150;
  for (let i = 0; i < n; i++) {
    const range = (Math.abs(randn()) + 0.5) * 1.8;
    opens.push(price);
    closes.push(price + randn() * 2.5);
    highs.push(Math.max(opens[i], closes[i]) + range * rng());
    lows.push(Math.min(opens[i], closes[i]) - range * rng());
    price = closes[i];
  }

  // Midpoint of the highest high and lowest low over the last `period` rows
  const mid = (end, period) =>
    (Math.max(...highs.slice(Math.max(0, end - period + 1), end + 1)) +
      Math.min(...lows.slice(Math.max(0, end - period + 1), end + 1))) / 2;
  const tenkan = closes.map((_, i) => (i >= TENKAN_PERIOD - 1 ? mid(i, TENKAN_PERIOD) : null));
  const kijun = closes.map((_, i) => (i >= KIJUN_PERIOD - 1 ? mid(i, KIJUN_PERIOD) : null));

  return closes.map((_, i) => ({
    [DATE]: businessDay(i),
    [OPEN]: opens[i],
    [HIGH]: highs[i],
    [LOW]: lows[i],
    [CLOSE]: closes[i],
    [TENKAN]: tenkan[i],
    [KIJUN]: kijun[i],
    [SPAN_A]: tenkan[i] !== null && kijun[i] !== null ? (tenkan[i] + kijun[i]) / 2 : null,
    [SPAN_B]: i >= SPAN_B_PERIOD - 1 ? mid(i, SPAN_B_PERIOD) : null,
    [CHIKOU]: closes[i],
  }));
})();

// Plot: reads only data and the constants above
const n = data.length;
const total = n + SHIFT;

// Business-day axis in UTC: the rows' dates, then SHIFT more business days for the cloud
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const axisDates = data.map((d) => new Date(d[DATE]));
while (axisDates.length < total) {
  let next = new Date(axisDates[axisDates.length - 1].getTime() + 86400000);
  while (WEEKEND.includes(next.getUTCDay())) next = new Date(next.getTime() + 86400000);
  axisDates.push(next);
}
const labels = axisDates.map((d) => {
  return MONTHS[d.getUTCMonth()] + " " + d.getUTCDate();
});

// Place a column on the axis, `shift` periods later (negative = earlier)
const placed = (key, shift) =>
  Array.from({ length: total }, (_, i) => data[i - shift]?.[key] ?? null);
const floating = (lo, hi, keep) =>
  Array.from({ length: total }, (_, i) => {
    const d = data[i];
    return d && d[OPEN] != null && d[CLOSE] != null && keep(d) ? [d[lo], d[hi]] : null;
  });

const wickData = Array.from({ length: total }, (_, i) =>
  data[i] && data[i][LOW] != null && data[i][HIGH] != null ? [data[i][LOW], data[i][HIGH]] : null);
const bodyUpData = floating(OPEN, CLOSE, (d) => d[CLOSE] >= d[OPEN]);
const bodyDnData = floating(CLOSE, OPEN, (d) => d[CLOSE] < d[OPEN]);

// Per-bar wick colour (Imprint: green = up / matte-red = down, semantic exception)
const wickColors = Array.from({ length: total }, (_, i) =>
  data[i] ? (data[i][CLOSE] >= data[i][OPEN] ? t.palette[0] : t.palette[4]) : "transparent");

// Mount
document.getElementById("container").style.backgroundColor = t.pageBg;
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const titleText = "indicator-ichimoku · javascript · chartjs · anyplot.ai";
const titleSize = Math.max(14, Math.round(22 * Math.min(1, 67 / titleText.length)));

new Chart(canvas, {
  type: "bar",
  plugins: [{
    id: "bgFill",
    beforeDraw(chart) {
      const ctx = chart.ctx;
      ctx.save();
      ctx.fillStyle = t.pageBg;
      ctx.fillRect(0, 0, chart.width, chart.height);
      ctx.restore();
    },
  }],
  data: {
    labels,
    datasets: [
      // Signal lines first, so the brand green leads the legend
      {
        type: "line",
        label: TENKAN,
        data: placed(TENKAN, 0),
        borderColor: t.palette[0],        // #009E73 brand green
        borderWidth: 2,
        pointRadius: 0,
        pointStyle: "line",
        spanGaps: false,
        fill: false,
        order: 1,
      },
      {
        type: "line",
        label: KIJUN,
        data: placed(KIJUN, 0),
        borderColor: t.palette[1],        // #C475FD lavender
        borderWidth: 2,
        pointRadius: 0,
        pointStyle: "line",
        spanGaps: false,
        fill: false,
        order: 1,
      },
      // Chikou Span: close plotted SHIFT periods in the past
      {
        type: "line",
        label: CHIKOU,
        data: placed(CHIKOU, -SHIFT),
        borderColor: t.palette[5],        // #2ABCCD cyan
        borderWidth: 1.5,
        borderDash: [6, 3],
        pointRadius: 0,
        pointStyle: "line",
        spanGaps: false,
        fill: false,
        order: 1,
      },
      // Kumo cloud boundaries, drawn behind the price data
      {
        type: "line",
        label: SPAN_B,
        data: placed(SPAN_B, SHIFT),
        borderColor: t.palette[3],        // #BD8233 ochre
        borderWidth: 1,
        borderDash: [4, 4],
        pointRadius: 0,
        pointStyle: "line",
        spanGaps: false,
        fill: false,
        order: 10,
      },
      {
        type: "line",
        label: SPAN_A,
        data: placed(SPAN_A, SHIFT),
        borderColor: t.palette[7],        // #99B314 lime
        borderWidth: 1,
        borderDash: [4, 4],
        pointRadius: 0,
        pointStyle: "line",
        spanGaps: false,
        // Fill between Span A and Span B (dataset index 3):
        // above = Span A > Span B = bullish Kumo (green), below = bearish (red)
        fill: {
          target: 3,
          above: "rgba(0,158,115,0.22)",
          below: "rgba(174,48,48,0.22)",
        },
        order: 10,
      },
      // Candlestick wicks (thin floating bars: low to high)
      {
        type: "bar",
        label: "_wick",
        data: wickData,
        backgroundColor: wickColors,
        borderWidth: 0,
        barThickness: 1,
        order: 5,
      },
      // Candlestick bodies (floating bars: open to close)
      {
        type: "bar",
        label: "Bullish",
        data: bodyUpData,
        backgroundColor: "rgba(0,158,115,0.85)",
        borderColor: t.palette[0],
        borderWidth: 1,
        barThickness: 6,
        pointStyle: "rect",
        order: 4,
      },
      {
        type: "bar",
        label: "Bearish",
        data: bodyDnData,
        backgroundColor: "rgba(174,48,48,0.85)",
        borderColor: t.palette[4],
        borderWidth: 1,
        barThickness: 6,
        pointStyle: "rect",
        order: 4,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 20, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: titleText,
        color: t.ink,
        font: { size: titleSize },
        padding: { top: 10, bottom: 16 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 14 },
          filter: (item) => !item.text.startsWith("_"),
          usePointStyle: true,
          pointStyleWidth: 32,
          boxHeight: 10,
        },
      },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          maxTicksLimit: 12,
          maxRotation: 0,
        },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: DATE,
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        beginAtZero: false,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => "$" + v.toFixed(0),
        },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: PRICE,
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
});
