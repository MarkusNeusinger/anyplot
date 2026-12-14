// anyplot.ai
// indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Synthetic daily OHLC for a fictional robotics stock.
// The core Highcharts bundle has no candlestick series, so the candles are
// null-separated `line` series (thin wicks, thick bodies) and the Kumo cloud
// is a stacked `area` pair (transparent base + a band tinted by x zones).
// All five Ichimoku lines are plain `line` series.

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
// Finance semantic exception: profit/up -> brand green, loss/down -> matte
// red (Imprint slot 5, the deferred semantic-red anchor for loss/error).
const CANDLE_UP = t.palette[0]; // #009E73
const CANDLE_DOWN = t.palette[4]; // #AE3030
const CLOUD_BULL = Highcharts.color(CANDLE_UP).setOpacity(0.22).get('rgba');
const CLOUD_BEAR = Highcharts.color(CANDLE_DOWN).setOpacity(0.22).get('rgba');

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

// --- Series data -------------------------------------------------------------
const line = (values, xOf) => values.map((y, i) => (y == null ? null : [xOf(i), y])).filter(Boolean);

// Candles: one null-separated path per kind. Wicks run low -> high, bodies
// run open -> close; both are vertical segments at the candle's x.
const isUp = (i) => closes[i] >= opens[i];
const segments = (pick, up) => {
  const out = [];
  for (let i = 0; i < N; i++) {
    if (isUp(i) !== up || opens[i] == null || closes[i] == null) continue;
    const [y1, y2] = pick(i);
    out.push([candleX(i), y1], [candleX(i), y2], null);
  }
  return out;
};
const wick = (i) => [lows[i], highs[i]];
const body = (i) => [opens[i], closes[i]];

// Kumo: stacked transparent base (lower span) + band (|A - B|); the band's
// tint comes from x zones that flip where Span A and Span B cross.
const cloudIdx = [];
for (let i = 0; i < N; i++) if (senkouA[i] != null && senkouB[i] != null) cloudIdx.push(i);
const cloudBase = cloudIdx.map((i) => [senkouX(i), Math.min(senkouA[i], senkouB[i])]);
const cloudBand = cloudIdx.map((i) => [senkouX(i), Math.abs(senkouA[i] - senkouB[i])]);
const tint = (i) => (senkouA[i] >= senkouB[i] ? CLOUD_BULL : CLOUD_BEAR);
const cloudZones = [];
for (let k = 1; k < cloudIdx.length; k++) {
  if (tint(cloudIdx[k]) !== tint(cloudIdx[k - 1])) {
    cloudZones.push({ value: (senkouX(cloudIdx[k]) + senkouX(cloudIdx[k - 1])) / 2, color: 'transparent', fillColor: tint(cloudIdx[k - 1]) });
  }
}
cloudZones.push({ color: 'transparent', fillColor: tint(cloudIdx[cloudIdx.length - 1]) });

// Y range from the data (the stacked areas would otherwise pull it to zero).
const yMin = Math.floor(Math.min(...lows.filter((v) => v != null))) - 1;
const yMax = Math.ceil(Math.max(...highs.filter((v) => v != null))) + 1;

// --- Chart -------------------------------------------------------------------
Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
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
    min: yMin,
    max: yMax,
    reversedStacks: false,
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
    series: { animation: false, marker: { enabled: false }, cropThreshold: Infinity, turboThreshold: 0 },
    area: { stacking: 'normal', lineWidth: 0, threshold: null, enableMouseTracking: false },
  },
  series: [
    {
      type: 'area',
      name: 'Kumo base',
      data: cloudBase,
      color: 'transparent',
      fillOpacity: 0,
      showInLegend: false,
      zIndex: 1,
    },
    {
      type: 'area',
      name: 'Kumo (cloud)',
      data: cloudBand,
      color: CLOUD_BULL,
      zoneAxis: 'x',
      zones: cloudZones,
      legendSymbolColor: CANDLE_UP,
      zIndex: 1,
    },
    {
      type: 'line',
      name: 'Up Candle',
      data: segments(body, true),
      color: CANDLE_UP,
      lineWidth: 4,
      linecap: 'butt',
      enableMouseTracking: false,
      zIndex: 4,
    },
    {
      type: 'line',
      name: 'Up wick',
      linkedTo: ':previous',
      data: segments(wick, true),
      color: CANDLE_UP,
      lineWidth: 1.3,
      enableMouseTracking: false,
      zIndex: 3,
    },
    {
      type: 'line',
      name: 'Down Candle',
      data: segments(body, false),
      color: CANDLE_DOWN,
      lineWidth: 4,
      linecap: 'butt',
      enableMouseTracking: false,
      zIndex: 4,
    },
    {
      type: 'line',
      name: 'Down wick',
      linkedTo: ':previous',
      data: segments(wick, false),
      color: CANDLE_DOWN,
      lineWidth: 1.3,
      enableMouseTracking: false,
      zIndex: 3,
    },
    {
      type: 'line',
      name: 'Tenkan-sen',
      data: line(tenkan, candleX),
      color: TENKAN_COLOR,
      lineWidth: 2.2,
      zIndex: 5,
    },
    {
      type: 'line',
      name: 'Kijun-sen',
      data: line(kijun, candleX),
      color: KIJUN_COLOR,
      lineWidth: 2.2,
      zIndex: 5,
    },
    {
      type: 'line',
      name: 'Senkou Span A',
      data: line(senkouA, senkouX),
      color: SENKOU_A_COLOR,
      lineWidth: 1.6,
      zIndex: 5,
    },
    {
      type: 'line',
      name: 'Senkou Span B',
      data: line(senkouB, senkouX),
      color: SENKOU_B_COLOR,
      lineWidth: 1.6,
      zIndex: 5,
    },
    {
      type: 'line',
      name: 'Chikou Span',
      data: line(closes, chikouX),
      color: CHIKOU_COLOR,
      lineWidth: 1.8,
      dashStyle: 'ShortDash',
      zIndex: 5,
    },
    ...(LAST_CROSS
      ? [
          {
            type: 'scatter',
            name: 'Last Tenkan/Kijun cross',
            showInLegend: false,
            enableMouseTracking: false,
            zIndex: 7,
            color: LAST_CROSS.bullish ? CANDLE_UP : CANDLE_DOWN,
            marker: { enabled: true, radius: 5, lineWidth: 1.5, lineColor: t.elevatedBg },
            data: [
              {
                x: candleX(LAST_CROSS.i),
                y: kijun[LAST_CROSS.i],
                dataLabels: {
                  enabled: true,
                  format: LAST_CROSS.bullish ? 'Bullish cross' : 'Bearish cross',
                  y: -34,
                  shape: 'callout',
                  backgroundColor: t.elevatedBg,
                  borderColor: LAST_CROSS.bullish ? CANDLE_UP : CANDLE_DOWN,
                  borderWidth: 1,
                  style: { color: t.ink, fontSize: '12px', fontWeight: '600', textOutline: 'none' },
                },
              },
            ],
          },
        ]
      : []),
  ],
});
