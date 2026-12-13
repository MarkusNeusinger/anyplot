// anyplot.ai
// indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Tiny LCG for reproducible pseudo-random prices (no seeded RNG in the browser)
function lcg(seed) {
  let s = seed >>> 0;
  return () => { s = (Math.imul(1664525, s) + 1013904223) >>> 0; return s / 0xffffffff; };
}

// Columns: set these to your data's column names
const DATE = "Trading date";  // role: date
const OPEN = "Open (USD)";  // role: open
const HIGH = "High (USD)";  // role: high
const LOW = "Low (USD)";  // role: low
const CLOSE = "Close (USD)";  // role: close
const TENKAN = "Tenkan-sen";  // role: tenkan_sen
const KIJUN = "Kijun-sen";  // role: kijun_sen
const SPAN_A = "Senkou Span A";  // role: senkou_span_a
const SPAN_B = "Senkou Span B";  // role: senkou_span_b
const SHIFT = 26; // Ichimoku displacement in periods

// Data: ~200 trading days of OHLC plus the Ichimoku components (9/26/52), one row per day
const data = (() => {
  const rng = lcg(42);
  const rows = [];
  let price = 148.0;
  for (let k = 0; rows.length < 200; k++) {
    const d = new Date(Date.UTC(2023, 0, 2 + k));
    if (d.getUTCDay() % 6 === 0) continue; // skip Sunday (0) and Saturday (6)
    const open = price;
    const close = Math.max(80, Math.min(300, open + (rng() - 0.48) * 3.8));
    const wick = rng() * 2.8 + 0.4;
    rows.push({
      [DATE]: d.toISOString().slice(0, 10),
      [OPEN]: open,
      [HIGH]: Math.max(open, close) + wick,
      [LOW]: Math.min(open, close) - wick,
      [CLOSE]: close,
    });
    price = close;
  }
  const mid = (i, period) => {
    if (i < period - 1) return null; // lookback not yet filled
    const win = rows.slice(Math.max(0, i - period + 1), i + 1);
    return (Math.max(...win.map((r) => r[HIGH])) + Math.min(...win.map((r) => r[LOW]))) / 2;
  };
  rows.forEach((r, i) => {
    r[TENKAN] = mid(i, 9);
    r[KIJUN] = mid(i, 26);
    r[SPAN_A] = r[TENKAN] == null || r[KIJUN] == null ? null : (r[TENKAN] + r[KIJUN]) / 2;
    r[SPAN_B] = mid(i, 52);
  });
  return rows;
})();

// Plot
const N = data.length;
const dates = data.map((d) => d[DATE]);

// Time axis: N history days plus SHIFT projected trading days for the displaced cloud
const futureDates = [];
const lastDay = new Date(dates[N - 1] + "T00:00:00Z");
while (futureDates.length < SHIFT) {
  lastDay.setUTCDate(lastDay.getUTCDate() + 1);
  if (lastDay.getUTCDay() % 6 !== 0) futureDates.push(lastDay.toISOString().slice(0, 10));
}
const allDates = [...dates, ...futureDates];

// Cloud fill: differential stacking so the fill sits only between Span A and Span B.
// Bullish band (A >= B): base = B, fill = A - B. Bearish band: base = A, fill = B - A.
// Each series carries null for the other state so the fill breaks at transitions.
const cloudBaseBull = [], cloudFillBull = [];
const cloudBaseBear = [], cloudFillBear = [];
const spanAData = [], spanBData = [];
const cloudRows = data.map((d, i) => ({ i, a: d[SPAN_A], b: d[SPAN_B] })).filter((r) => r.a != null && r.b != null);
data.forEach((d, i) => {
  spanAData.push([i + SHIFT, d[SPAN_A]]);
  spanBData.push([i + SHIFT, d[SPAN_B]]);
});
cloudRows.forEach((r, k) => {
  const xi = r.i + SHIFT; // displaced forward
  const bull = r.a >= r.b;
  const prev = cloudRows[k - 1], next = cloudRows[k + 1];
  // A neighbouring row of the other tint gets a zero-width point, so each band tapers to the
  // crossing and the cloud stays continuous while the tint switches.
  const edgeBull = !bull && ((prev && prev.a >= prev.b) || (next && next.a >= next.b));
  const edgeBear = bull && ((prev && prev.a < prev.b) || (next && next.a < next.b));
  cloudBaseBull.push([xi, bull || edgeBull ? r.b : null]);
  cloudFillBull.push([xi, bull ? r.a - r.b : edgeBull ? 0 : null]);
  cloudBaseBear.push([xi, !bull || edgeBear ? r.a : null]);
  cloudFillBear.push([xi, !bull ? r.b - r.a : edgeBear ? 0 : null]);
});

const tenkanData = data.map((d, i) => [i, d[TENKAN]]);
const kijunData = data.map((d, i) => [i, d[KIJUN]]);
// Chikou span: close plotted SHIFT periods in the past (skip positions before the axis start)
const chikouData = data.map((d, i) => [i - SHIFT, d[CLOSE]]).filter((p) => p[0] >= 0);

// --- Colors -----------------------------------------------------------------
const BULL_GREEN   = t.palette[0]; // #009E73 — up candles, bullish cloud
const BEAR_RED     = t.palette[4]; // #AE3030 — down candles, bearish cloud
const TENKAN_COLOR = t.palette[6]; // #954477 rose
const KIJUN_COLOR  = t.palette[2]; // #4467A3 blue
const CHIKOU_COLOR = t.palette[3]; // #BD8233 ochre
const SPAN_A_COLOR = t.palette[1]; // purple
const SPAN_B_COLOR = t.palette[5]; // cyan
const CLOUD_BULL_FILL = "rgba(0,158,115,0.22)";
const CLOUD_BEAR_FILL = "rgba(174,48,48,0.22)";
const TRANSPARENT  = "rgba(0,0,0,0)";

// Title fontsize scaling
const titleText = "indicator-ichimoku · javascript · echarts · anyplot.ai";
const titleFs   = Math.max(14, Math.round(22 * Math.min(1, 67 / titleText.length)));

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: t.pageBg,

  title: {
    text: titleText,
    left: "center",
    top: 14,
    textStyle: { color: t.ink, fontSize: titleFs, fontWeight: "500" }
  },

  legend: {
    top: 52,
    left: "center",
    itemGap: 18,
    textStyle: { color: t.inkSoft, fontSize: 16 },
    data: [
      { name: "OHLC", icon: "rect" },
      { name: TENKAN },
      { name: KIJUN },
      { name: "Chikou Span" },
      { name: SPAN_A },
      { name: SPAN_B },
      { name: "Kumo (Bull)", icon: "rect", itemStyle: { color: CLOUD_BULL_FILL, borderColor: BULL_GREEN, borderWidth: 1 } },
      { name: "Kumo (Bear)", icon: "rect", itemStyle: { color: CLOUD_BEAR_FILL, borderColor: BEAR_RED, borderWidth: 1 } }
    ]
  },

  grid: { left: 96, right: 40, top: 112, bottom: 110 },

  xAxis: {
    type: "category",
    data: allDates,
    name: DATE,
    nameLocation: "middle",
    nameGap: 62,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      rotate: 30,
      interval: Math.floor(allDates.length / 8)
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false }
  },

  yAxis: {
    scale: true,
    name: "Price (USD)",
    nameLocation: "middle",
    nameGap: 58,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } }
  },

  series: [
    // ── Cloud fill: differential stacking (base transparent, diff colored) ──
    // Bullish base — transparent fill from axis to SpanB; breaks where null
    {
      name: "_cb_base",
      type: "line", symbol: "none", silent: true, z: 1,
      data: cloudBaseBull,
      connectNulls: false,
      stack: "cloud_bull",
      lineStyle: { opacity: 0, width: 0 },
      areaStyle: { color: TRANSPARENT, origin: "auto" }
    },
    // Bullish fill — SpanA - SpanB stacked on top of SpanB → fills cloud band
    {
      name: "Kumo (Bull)",
      type: "line", symbol: "none", silent: true, z: 1,
      data: cloudFillBull,
      connectNulls: false,
      stack: "cloud_bull",
      lineStyle: { opacity: 0, width: 0 },
      areaStyle: { color: CLOUD_BULL_FILL, origin: "auto" }
    },
    // Bearish base — transparent fill from axis to SpanA
    {
      name: "_cb_base2",
      type: "line", symbol: "none", silent: true, z: 1,
      data: cloudBaseBear,
      connectNulls: false,
      stack: "cloud_bear",
      lineStyle: { opacity: 0, width: 0 },
      areaStyle: { color: TRANSPARENT, origin: "auto" }
    },
    // Bearish fill — SpanB - SpanA stacked on SpanA → fills cloud band
    {
      name: "Kumo (Bear)",
      type: "line", symbol: "none", silent: true, z: 1,
      data: cloudFillBear,
      connectNulls: false,
      stack: "cloud_bear",
      lineStyle: { opacity: 0, width: 0 },
      areaStyle: { color: CLOUD_BEAR_FILL, origin: "auto" }
    },
    // ── OHLC Candlesticks ──────────────────────────────────────────────────
    {
      name: "OHLC",
      type: "candlestick",
      z: 3,
      data: data.map((d) => [d[OPEN], d[CLOSE], d[LOW], d[HIGH]]),
      itemStyle: {
        color: BULL_GREEN,
        color0: BEAR_RED,
        borderColor: BULL_GREEN,
        borderColor0: BEAR_RED,
        borderWidth: 1
      }
    },
    // ── Ichimoku lines ─────────────────────────────────────────────────────
    {
      name: TENKAN,
      itemStyle: { color: TENKAN_COLOR },
      type: "line", symbol: "none", z: 4,
      data: tenkanData,
      lineStyle: { color: TENKAN_COLOR, width: 1.5 }
    },
    {
      name: KIJUN,
      itemStyle: { color: KIJUN_COLOR },
      type: "line", symbol: "none", z: 4,
      data: kijunData,
      lineStyle: { color: KIJUN_COLOR, width: 2, type: "dashed" }
    },
    {
      name: SPAN_A,
      itemStyle: { color: SPAN_A_COLOR },
      type: "line", symbol: "none", z: 4,
      data: spanAData,
      lineStyle: { color: SPAN_A_COLOR, width: 1.5 }
    },
    {
      name: SPAN_B,
      itemStyle: { color: SPAN_B_COLOR },
      type: "line", symbol: "none", z: 4,
      data: spanBData,
      lineStyle: { color: SPAN_B_COLOR, width: 1.5 }
    },
    {
      name: "Chikou Span",
      itemStyle: { color: CHIKOU_COLOR },
      type: "line", symbol: "none", z: 4,
      data: chikouData,
      lineStyle: { color: CHIKOU_COLOR, width: 1.5, type: "dotted" }
    }
  ]
});
