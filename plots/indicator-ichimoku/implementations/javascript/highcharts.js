// anyplot.ai
// indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-20
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Synthetic daily OHLC for a fictional robotics stock.
// The core Highcharts bundle has no candlestick series (that lives in the
// Highstock/highcharts-more modules, which aren't loaded), so candles and the
// Kumo cloud fill are drawn cell-by-cell with the SVG renderer instead — the
// same technique used for the heatmap grid in heatmap-basic. The five
// Ichimoku lines (Tenkan/Kijun/Senkou A/Senkou B/Chikou) are real Highcharts
// `line` series, so hovering them still shows a native tooltip.

// Constants: Ichimoku conventions that hold for any price series
const TENKAN_PERIOD = 9;
const KIJUN_PERIOD = 26;
const SENKOU_B_PERIOD = 52;
const CLOUD_SHIFT = 26;

// Columns: set these to your data's column names
const DATE = 'Trading Date'; // role: date
const OPEN = 'Open (USD)'; // role: open
const HIGH = 'High (USD)'; // role: high
const LOW = 'Low (USD)'; // role: low
const CLOSE = 'Close (USD)'; // role: close

// Data: replace this block with your own records, one object per row
// (dates as ISO strings, e.g. "2024-01-02")
const data = (() => {
  const rows = [];
  const N = 180; // trading days
  const BASE_PRICE = 182;
  // Deterministic LCG - the browser has no seeded RNG.
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const gaussian = () => {
    const u1 = Math.max(rand(), 1e-6);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const day = new Date(Date.UTC(2024, 0, 2));
  let price = BASE_PRICE;
  let prevClose = BASE_PRICE;
  for (let i = 0; i < N; i++) {
    // Two overlaid cycles give the price a slow bullish/bearish rhythm so the
    // cloud flips color a few times instead of drifting one way.
    const cyclical = 0.35 * Math.sin(i / 26) + 0.15 * Math.sin(i / 9 + 1.3);
    price = Math.max(20, price + 0.03 + cyclical * 0.05 + gaussian() * 1.1);
    const open = prevClose + gaussian() * 0.4;
    const range = Math.abs(gaussian()) * 1.6 + 0.6;
    rows.push({
      [DATE]: day.toISOString().slice(0, 10),
      [OPEN]: open,
      [HIGH]: Math.max(open, price) + range * 0.5 * rand(),
      [LOW]: Math.min(open, price) - range * 0.5 * rand(),
      [CLOSE]: price,
    });
    prevClose = price;
    do {
      day.setUTCDate(day.getUTCDate() + 1);
    } while (day.getUTCDay() % 6 === 0);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const N = data.length;
const opens = data.map((d) => d[OPEN]);
const highs = data.map((d) => d[HIGH]);
const lows = data.map((d) => d[LOW]);
const closes = data.map((d) => d[CLOSE]);

function rollingMidpoint(period, i) {
  const start = i - period + 1;
  if (start < 0) return null;
  let hi = -Infinity;
  let lo = Infinity;
  for (let k = start; k <= i; k++) {
    if (highs[k] != null && highs[k] > hi) hi = highs[k];
    if (lows[k] != null && lows[k] < lo) lo = lows[k];
  }
  return Number.isFinite(hi) && Number.isFinite(lo) ? (hi + lo) / 2 : null;
}

const tenkan = closes.map((_, i) => rollingMidpoint(TENKAN_PERIOD, i));
const kijun = closes.map((_, i) => rollingMidpoint(KIJUN_PERIOD, i));
const senkouB = closes.map((_, i) => rollingMidpoint(SENKOU_B_PERIOD, i));
const senkouA = closes.map((_, i) => (tenkan[i] != null && kijun[i] != null ? (tenkan[i] + kijun[i]) / 2 : null));

// Most recent Tenkan/Kijun crossover - the classic Ichimoku entry/exit signal.
let LAST_CROSS = null;
for (let i = 0; i < N - 1; i++) {
  if (tenkan[i] == null || kijun[i] == null || tenkan[i + 1] == null || kijun[i + 1] == null) continue;
  const d0 = tenkan[i] - kijun[i];
  const d1 = tenkan[i + 1] - kijun[i + 1];
  if (d0 !== 0 && ((d0 < 0 && d1 >= 0) || (d0 > 0 && d1 <= 0))) LAST_CROSS = { i: i + 1, bullish: d1 >= 0 };
}

// Chronological x-index: candles sit at i + CLOUD_SHIFT so the chikou span
// (i - CLOUD_SHIFT) and the leading spans (i + 2*CLOUD_SHIFT) never go
// negative on the axis, while the spacing still reflects the real shift.
const candleX = (i) => i + CLOUD_SHIFT;
const chikouX = (i) => i;
const senkouX = (i) => i + 2 * CLOUD_SHIFT;
const TOTAL_X = senkouX(N - 1);

// Axis labels: the trading day of candle k, walking weekdays (UTC) before
// the first and past the last candle.
function tradingDay(k) {
  const d = new Date(data[Math.min(Math.max(k, 0), N - 1)][DATE]);
  const step = k < 0 ? -1 : 1;
  for (let left = k < 0 ? -k : Math.max(k - (N - 1), 0); left > 0; ) {
    d.setUTCDate(d.getUTCDate() + step);
    if (d.getUTCDay() % 6 !== 0) left--;
  }
  return d;
}
const DATE_LABELS = [];
for (let x = 0; x <= TOTAL_X; x++) {
  DATE_LABELS.push(tradingDay(x - CLOUD_SHIFT).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }));
}

// --- Colors ------------------------------------------------------------------
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r},${g},${b},${alpha})`;
}
// Finance semantic exception: profit/up -> brand green, loss/down -> matte
// red (Imprint slot 5, the deferred semantic-red anchor for loss/error).
const CANDLE_UP = t.palette[0]; // #009E73
const CANDLE_DOWN = t.palette[4]; // #AE3030
const CLOUD_BULL = hexToRgba(t.palette[0], 0.22);
const CLOUD_BEAR = hexToRgba(t.palette[4], 0.22);

// Ichimoku line series follow the canonical Imprint order, skipping slot 4
// (red) since it is already spoken for by the bearish candle/cloud semantics.
const TENKAN_COLOR = t.palette[6]; // #954477 (distinct from the green candles)
const KIJUN_COLOR = t.palette[1]; // #C475FD
const SENKOU_A_COLOR = t.palette[2]; // #4467A3
const SENKOU_B_COLOR = t.palette[3]; // #BD8233
const CHIKOU_COLOR = t.palette[5]; // #2ABCCD

// --- Title (fontsize scaled off the 67-char baseline) -----------------------
const TITLE_TEXT = 'Solara Robotics (SLRA) · indicator-ichimoku · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// --- Manual rendering: candlesticks + Kumo cloud fill ------------------------
// Neither series type ships in the core bundle (see header note), so both are
// drawn straight into chart pixel space via the axes' own toPixels() — real
// Highcharts geometry, just not a registered series type.
const drawn = [];
function clearDrawn() {
  drawn.forEach((el) => {
    try {
      el.destroy();
    } catch (_err) {
      // already removed
    }
  });
  drawn.length = 0;
}

function drawAll() {
  const chart = this;
  clearDrawn();
  const r = chart.renderer;
  const xAxis = chart.xAxis[0];
  const yAxis = chart.yAxis[0];

  // Kumo cloud: one filled quad per candle-to-candle segment, colored by
  // which span leads at that segment (bullish = Senkou A above Senkou B).
  for (let i = TENKAN_PERIOD; i < N - 1; i++) {
    const a1 = senkouA[i];
    const b1 = senkouB[i];
    const a2 = senkouA[i + 1];
    const b2 = senkouB[i + 1];
    if (a1 == null || b1 == null || a2 == null || b2 == null) continue;
    const x1 = xAxis.toPixels(senkouX(i), false);
    const x2 = xAxis.toPixels(senkouX(i + 1), false);
    const ay1 = yAxis.toPixels(a1, false);
    const by1 = yAxis.toPixels(b1, false);
    const ay2 = yAxis.toPixels(a2, false);
    const by2 = yAxis.toPixels(b2, false);
    const bullish = a1 + a2 >= b1 + b2;
    drawn.push(
      r
        .path(['M', x1, ay1, 'L', x2, ay2, 'L', x2, by2, 'L', x1, by1, 'Z'])
        .attr({ fill: bullish ? CLOUD_BULL : CLOUD_BEAR, zIndex: 2 })
        .add()
    );
  }

  // Candlesticks — conventional green (close >= open) / red (close < open).
  const pxPerUnit = Math.abs(xAxis.toPixels(1, false) - xAxis.toPixels(0, false));
  const candleWidth = Math.max(pxPerUnit * 0.62, 2);
  for (let i = 0; i < N; i++) {
    if (opens[i] == null || highs[i] == null || lows[i] == null || closes[i] == null) continue;
    const x = xAxis.toPixels(candleX(i), false);
    const yOpen = yAxis.toPixels(opens[i], false);
    const yClose = yAxis.toPixels(closes[i], false);
    const yHigh = yAxis.toPixels(highs[i], false);
    const yLow = yAxis.toPixels(lows[i], false);
    const color = closes[i] >= opens[i] ? CANDLE_UP : CANDLE_DOWN;
    drawn.push(r.path(['M', x, yHigh, 'L', x, yLow]).attr({ stroke: color, 'stroke-width': 1.3, zIndex: 3 }).add());
    const bodyTop = Math.min(yOpen, yClose);
    const bodyHeight = Math.max(Math.abs(yClose - yOpen), 1.2);
    drawn.push(
      r
        .rect(x - candleWidth / 2, bodyTop, candleWidth, bodyHeight)
        .attr({ fill: color, zIndex: 4 })
        .add()
    );
  }

  // Callout: dot + leader line + label on the most recent Tenkan/Kijun cross.
  if (LAST_CROSS) {
    const cx = xAxis.toPixels(candleX(LAST_CROSS.i), false);
    const cy = yAxis.toPixels(kijun[LAST_CROSS.i], false);
    const dotColor = LAST_CROSS.bullish ? CANDLE_UP : CANDLE_DOWN;
    const label = LAST_CROSS.bullish ? 'Bullish cross' : 'Bearish cross';
    const minLabelY = chart.plotTop + 16;
    const labelY = Math.max(cy - 46, minLabelY);
    drawn.push(r.path(['M', cx, cy - 6, 'L', cx, labelY + 14]).attr({ stroke: dotColor, 'stroke-width': 1.2, zIndex: 6 }).add());
    drawn.push(
      r.circle(cx, cy, 5).attr({ fill: dotColor, stroke: t.elevatedBg, 'stroke-width': 1.5, zIndex: 7 }).add()
    );
    const text = r
      .text(label, cx, labelY)
      .attr({ align: 'center', zIndex: 9 })
      .css({ color: t.ink, fontSize: '12px', fontWeight: '600' })
      .add();
    const bbox = text.getBBox();
    drawn.push(
      r
        .rect(bbox.x - 6, bbox.y - 4, bbox.width + 12, bbox.height + 6, 4)
        .attr({ fill: t.elevatedBg, stroke: dotColor, 'stroke-width': 1, zIndex: 8 })
        .add()
    );
    drawn.push(text);
  }
}

// --- Chart -------------------------------------------------------------------
Highcharts.chart('container', {
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    events: { load: drawAll, redraw: drawAll },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE_TEXT,
    style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' },
  },
  subtitle: {
    text: 'Simulated daily OHLC price with the Ichimoku Kinko Hyo indicator (9, 26, 52 periods)',
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: {
    categories: DATE_LABELS,
    min: 0,
    max: TOTAL_X,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: '13px' }, step: 20, rotation: -35 },
    title: { text: DATE, style: { color: t.inkSoft, fontSize: '16px' } },
  },
  yAxis: {
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: '14px' }, format: '${value:.0f}' },
    title: { text: 'Price (USD)', style: { color: t.inkSoft, fontSize: '16px' } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: '14px' },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: '13px' },
    valueDecimals: 2,
    valuePrefix: '$',
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: [
    {
      type: 'line',
      name: 'Up Candle',
      data: [],
      color: CANDLE_UP,
      lineWidth: 6,
      showInLegend: true,
      enableMouseTracking: false,
    },
    {
      type: 'line',
      name: 'Down Candle',
      data: [],
      color: CANDLE_DOWN,
      lineWidth: 6,
      showInLegend: true,
      enableMouseTracking: false,
    },
    {
      type: 'line',
      name: 'Tenkan-sen',
      data: tenkan.map((y, i) => (y == null ? null : [candleX(i), y])).filter(Boolean),
      color: TENKAN_COLOR,
      lineWidth: 2.2,
      zIndex: 5,
    },
    {
      type: 'line',
      name: 'Kijun-sen',
      data: kijun.map((y, i) => (y == null ? null : [candleX(i), y])).filter(Boolean),
      color: KIJUN_COLOR,
      lineWidth: 2.2,
      zIndex: 5,
    },
    {
      type: 'line',
      name: 'Senkou Span A',
      data: senkouA.map((y, i) => (y == null ? null : [senkouX(i), y])).filter(Boolean),
      color: SENKOU_A_COLOR,
      lineWidth: 1.6,
      zIndex: 5,
    },
    {
      type: 'line',
      name: 'Senkou Span B',
      data: senkouB.map((y, i) => (y == null ? null : [senkouX(i), y])).filter(Boolean),
      color: SENKOU_B_COLOR,
      lineWidth: 1.6,
      zIndex: 5,
    },
    {
      type: 'line',
      name: 'Chikou Span',
      data: closes.map((y, i) => [chikouX(i), y]),
      color: CHIKOU_COLOR,
      lineWidth: 1.8,
      dashStyle: 'ShortDash',
      zIndex: 5,
    },
  ],
});
