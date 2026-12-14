// anyplot.ai
// heatmap-loss-triangle: Actuarial Loss Development Triangle
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-20

//# anyplot-orientation: square

// Columns: names of the fields in each record
const ACCIDENT_YEAR = "Accident year"; // role: accident_year
const DEV_PERIOD = "Development period"; // role: development_period
const AMOUNT = "Cumulative paid claims (USD)"; // role: cumulative_amount
const IS_PROJECTED = "Is projected"; // role: is_projected
const DEV_FACTOR = "Age-to-age factor"; // role: development_factor

// Data
// Chain-ladder style claim development: a fixed reporting pattern (the
// fraction of ultimate loss reported by each development period) applied
// to a per-accident-year ultimate loss estimate. A tiny seeded LCG adds
// accident-year variation without relying on Math.random().
let lcgSeed = 42;
function nextRandom() {
  lcgSeed = (lcgSeed * 1103515245 + 12345) & 0x7fffffff;
  return lcgSeed / 0x7fffffff;
}
const LATEST_CALENDAR_YEAR = 2024;
const reportPattern = [0.294, 0.512, 0.678, 0.792, 0.868, 0.918, 0.951, 0.972, 0.986, 1.0];
const ultimates = Array.from(
  { length: 10 },
  (_, i) => 4_000_000 * Math.pow(1.045, i) * (0.94 + nextRandom() * 0.12),
);
const data = ultimates.flatMap((ultimate, i) =>
  reportPattern.map((share, j) => ({
    [ACCIDENT_YEAR]: 2015 + i,
    [DEV_PERIOD]: j + 1,
    [AMOUNT]: Math.round((ultimate * share) / 100) * 100,
    [IS_PROJECTED]: 2015 + i + j > LATEST_CALENDAR_YEAR,
    [DEV_FACTOR]: j === 0 ? null : share / reportPattern[j - 1],
  })),
);

// Plot
const t = window.ANYPLOT_TOKENS;
const LIGHT_LABEL = "#FAF8F1"; // on-mark label candidates, chosen per cell
const DARK_LABEL = "#1A1A17";
const accidentYears = [...new Set(data.map((d) => d[ACCIDENT_YEAR]))];
const devPeriods = [...new Set(data.map((d) => d[DEV_PERIOD]))];
const devFactors = devPeriods.map(
  (p) => data.find((d) => d[DEV_PERIOD] === p && d[DEV_FACTOR] != null)?.[DEV_FACTOR] ?? null,
);
const amounts = data.map((d) => d[AMOUNT]);
const minAmount = Math.min(...amounts);
const maxAmount = Math.max(...amounts);

// Interpolate the Imprint fields ramp ([position, hex] stops) at frac
function hexToRgb(hex) {
  const n = parseInt(hex.replace("#", ""), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function rampRgb(stops, frac) {
  const hit = stops.findIndex(([pos]) => pos >= frac);
  const k = hit < 1 ? (hit === 0 ? 1 : stops.length - 1) : hit;
  const [p0, h0] = stops[k - 1];
  const [p1, h1] = stops[k];
  const f = Math.min(1, Math.max(0, (frac - p0) / (p1 - p0)));
  const a = hexToRgb(h0);
  const b = hexToRgb(h1);
  return a.map((ch, i) => Math.round(ch + (b[i] - ch) * f));
}
function blendOver(rgb, alpha, bgHex) {
  const bg = hexToRgb(bgHex);
  return rgb.map((ch, i) => Math.round(ch * alpha + bg[i] * (1 - alpha)));
}
function relLuminance(rgb) {
  const [r, g, b] = rgb
    .map((ch) => ch / 255)
    .map((v) => (v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

// On-mark label: whichever fixed ink contrasts more with the displayed cell color
function labelInk(rgb) {
  const lum = relLuminance(rgb);
  const contrast = (hex) => {
    const l = relLuminance(hexToRgb(hex));
    return (Math.max(lum, l) + 0.05) / (Math.min(lum, l) + 0.05);
  };
  return contrast(LIGHT_LABEL) >= contrast(DARK_LABEL) ? LIGHT_LABEL : DARK_LABEL;
}

function pointFor(d) {
  const frac = (d[AMOUNT] - minAmount) / (maxAmount - minAmount);
  const solid = rampRgb(t.seqFields, frac);
  const projected = d[IS_PROJECTED];
  const shown = projected ? blendOver(solid, 0.4, t.pageBg) : solid;
  return {
    x: devPeriods.indexOf(d[DEV_PERIOD]),
    y: accidentYears.indexOf(d[ACCIDENT_YEAR]),
    amount: d[AMOUNT],
    marker: {
      fillColor: projected ? `rgba(${solid.join(", ")}, 0.4)` : `rgb(${solid.join(", ")})`,
      lineColor: projected ? t.amber : t.pageBg,
      lineWidth: 2,
    },
    dataLabels: { style: { color: labelInk(shown) } },
  };
}

const actualPoints = data.filter((d) => !d[IS_PROJECTED]).map(pointFor);
const projectedPoints = data.filter((d) => d[IS_PROJECTED]).map(pointFor);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [20, 30, 20, 20],
    events: {
      load: function () {
        // Size the square markers to the actual rendered grid so cells
        // tile edge-to-edge regardless of the auto-computed axis margins.
        const cellW = this.plotWidth / devPeriods.length;
        const cellH = this.plotHeight / accidentYears.length;
        const radius = Math.floor(Math.min(cellW, cellH) * 0.42);
        this.series.forEach((s) => {
          s.points.forEach((p) => {
            // point.update() replaces the whole marker object rather than
            // merging it, so re-spread the point's own fillColor/lineColor
            // or the radius-only update would wipe out its per-cell color.
            const marker = Object.assign({}, p.options.marker, { radius });
            p.update({ marker }, false);
          });
        });
        this.redraw(false);
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "heatmap-loss-triangle · javascript · highcharts · anyplot.ai",
    align: "left",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Cumulative paid claims by accident year & development period — chain-ladder (IBNR) projection",
    align: "left",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: -0.5,
    max: devPeriods.length - 0.5,
    tickInterval: 1,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    lineWidth: 0,
    tickLength: 0,
    title: { text: DEV_PERIOD, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: {
      style: { color: t.inkSoft, fontSize: "12px" },
      formatter: function () {
        const idx = this.pos;
        if (idx < 0 || idx >= devPeriods.length) return "";
        return devFactors[idx] == null
          ? `Dev ${devPeriods[idx]}`
          : `Dev ${devPeriods[idx]} ×${devFactors[idx].toFixed(3)}`;
      },
    },
  },
  yAxis: {
    min: -0.5,
    max: accidentYears.length - 0.5,
    reversed: true,
    tickInterval: 1,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    lineWidth: 0,
    tickLength: 0,
    title: { text: ACCIDENT_YEAR, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        const idx = this.pos;
        if (idx < 0 || idx >= accidentYears.length) return "";
        return String(accidentYears[idx]);
      },
    },
  },
  legend: {
    align: "left",
    verticalAlign: "top",
    layout: "horizontal",
    floating: false,
    margin: 24,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolWidth: 14,
    symbolHeight: 14,
    symbolRadius: 2,
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: {
      marker: { symbol: "square", radius: 40, states: { hover: { enabled: false } } },
      dataLabels: {
        enabled: true,
        formatter: function () {
          return Highcharts.numberFormat(this.point.amount, 0, ".", ",");
        },
        style: { fontSize: "13px", fontWeight: "600", textOutline: "none" },
      },
      animation: false,
      states: { hover: { enabled: false } },
    },
  },
  series: [
    { name: "Actual (observed)", color: t.palette[0], data: actualPoints },
    { name: "Projected (IBNR estimate)", color: t.amber, data: projectedPoints },
  ],
});
