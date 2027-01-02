// anyplot.ai
// timeseries-decomposition: Time Series Decomposition Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
// "muted" semantic anchor (other/rest) — not in ANYPLOT_TOKENS, derive from theme
// per prompts/default-style-guide.md "Theme-adaptive Chrome".
const INK_MUTED = t.theme === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
const PERIOD = 12; // seasonal period in observations (monthly data, yearly cycle)

// Columns: set these to your data's column names
const DATE = "Month"; // role: date
const VALUE = "Retail sales index"; // role: value

// Data: replace this block with your own records, one object per row
// Monthly retail sales index, 8 years — long enough for several seasonal cycles.
const N_MONTHS = 96;
const START_YEAR = 2017;
const BASE_LEVEL = 220;
const MONTHLY_GROWTH = 0.85;
// Holiday-retail seasonal shape: winter dip, autumn/holiday build-up.
const SEASONAL_PATTERN = [-9, -11, -5, 1, 3, 5, 2, 0, -3, 4, 14, 19];
let lcgSeed = 42;
const data = Array.from({ length: N_MONTHS }, (_, i) => {
  lcgSeed = (lcgSeed * 1664525 + 1013904223) % 4294967296;
  const noise = (lcgSeed / 4294967296 - 0.5) * 8;
  const day = new Date(Date.UTC(START_YEAR + Math.floor(i / PERIOD), i % PERIOD, 1));
  return {
    [DATE]: day.toISOString().slice(0, 10),
    [VALUE]: BASE_LEVEL + MONTHLY_GROWTH * i + SEASONAL_PATTERN[i % PERIOD] + noise,
  };
});

// Plot: reads only data and the constants above
// --- Additive decomposition (centered 2x12 moving average) -----------------
const rows = data.filter((d) => d[DATE] != null);
const n = rows.length;
const timestamps = rows.map((d) => new Date(d[DATE]).getTime());
const values = rows.map((d) => d[VALUE]);
const half = PERIOD / 2;
const trend = new Array(n).fill(null);
for (let i = half; i <= n - 1 - half; i++) {
  const win = values.slice(i - half, i + half + 1);
  if (win.some((v) => v == null)) continue;
  trend[i] = (0.5 * win[0] + 0.5 * win[PERIOD] + win.slice(1, PERIOD).reduce((a, b) => a + b, 0)) / PERIOD;
}

const seasonalSums = new Array(PERIOD).fill(0);
const seasonalCounts = new Array(PERIOD).fill(0);
for (let i = 0; i < n; i++) {
  if (trend[i] === null || values[i] == null) continue;
  seasonalSums[i % PERIOD] += values[i] - trend[i];
  seasonalCounts[i % PERIOD] += 1;
}
const seasonalRaw = seasonalSums.map((s, m) => (seasonalCounts[m] ? s / seasonalCounts[m] : 0));
const seasonalMean = seasonalRaw.reduce((a, b) => a + b, 0) / PERIOD;
const seasonalIndex = seasonalRaw.map((s) => s - seasonalMean);

const seasonal = timestamps.map((_, i) => seasonalIndex[i % PERIOD]);
const residual = values.map((v, i) => (trend[i] === null || v == null ? null : v - trend[i] - seasonal[i]));

const originalSeries = timestamps.map((ts, i) => [ts, values[i]]);
const trendSeries = timestamps.map((ts, i) => [ts, trend[i]]);
const seasonalSeries = timestamps.map((ts, i) => [ts, seasonal[i]]);
const residualSeries = timestamps.map((ts, i) => [ts, residual[i]]);

// One full seasonal cycle (the fourth year of the series) for the reference band.
const bandStart = Math.min(3 * PERIOD, Math.max(n - PERIOD - 1, 0));
const bandEnd = Math.min(bandStart + PERIOD, n - 1);

// Residual pane fitted to the residual extent, symmetric around zero.
const residualLimit = Math.max(...residual.filter((v) => v !== null).map(Math.abs)) * 1.15;

// --- Chart -------------------------------------------------------------------
// Typographic hierarchy: "Original" is the primary reference series, so its
// pane label reads bolder/larger; the three derived components share a
// lighter secondary style.
const paneTitlePrimary = { color: t.ink, fontSize: "17px", fontWeight: "700", whiteSpace: "nowrap" };
const paneTitleSecondary = { color: t.inkSoft, fontSize: "15px", fontWeight: "500" };
const axisLabelStyle = { color: t.inkSoft, fontSize: "14px" };

function pane(top, text, primary, extra = {}) {
  return {
    ...extra,
    top,
    height: "18%",
    offset: 0,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    lineWidth: 0,
    tickWidth: 0,
    labels: { style: axisLabelStyle },
    title: {
      text,
      align: "high",
      rotation: 0,
      textAlign: "left",
      x: 0,
      y: -14,
      reserveSpace: false,
      style: primary ? paneTitlePrimary : paneTitleSecondary,
    },
  };
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    spacingTop: 12,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "timeseries-decomposition · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Additive decomposition · 12-month centered moving average",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "datetime",
    units: [["year", [1]]],
    gridLineColor: t.grid,
    gridLineWidth: 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: axisLabelStyle },
    // Focal-point annotation: highlight one full seasonal cycle (2020) as a
    // reference band spanning all four panes — the "neutral" semantic anchor
    // (baseline/reference role) rendered as a low-opacity tint of the ink color.
    plotBands: [
      {
        from: timestamps[bandStart],
        to: timestamps[bandEnd],
        color: Highcharts.color(t.ink).setOpacity(0.05).get(),
        label: {
          text: "One full seasonal cycle",
          align: "center",
          verticalAlign: "top",
          y: 14,
          style: { color: t.inkSoft, fontSize: "12px", fontWeight: "600" },
        },
      },
    ],
  },
  yAxis: [
    pane("5%", `Original · ${VALUE}`, true),
    pane("28%", "Trend", false),
    pane("51%", "Seasonal", false),
    pane("74%", "Residual", false, { min: -residualLimit, max: residualLimit, startOnTick: false, endOnTick: false }),
  ],
  legend: { enabled: false },
  tooltip: {
    shared: true,
    valueDecimals: 1,
    valueSuffix: " index pts",
    xDateFormat: "%b %Y",
    backgroundColor: t.elevatedBg,
    style: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
    column: { borderWidth: 0 },
  },
  series: [
    {
      name: "Original",
      type: "line",
      yAxis: 0,
      data: originalSeries,
      color: t.palette[0],
      lineWidth: 2.5,
    },
    {
      name: "Trend",
      type: "line",
      yAxis: 1,
      data: trendSeries,
      color: t.palette[2],
      lineWidth: 3,
    },
    {
      name: "Seasonal",
      type: "line",
      yAxis: 2,
      data: seasonalSeries,
      color: t.palette[1],
      lineWidth: 2.5,
    },
    {
      name: "Residual",
      type: "column",
      yAxis: 3,
      data: residualSeries,
      color: INK_MUTED,
    },
  ],
});
