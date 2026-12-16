// anyplot.ai
// heatmap-loss-triangle: Actuarial Loss Development Triangle
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// --- Color helpers -----------------------------------------------------
// On-mark labels pick the light or the dark tone per cell from the luminance
// of the color actually shown, so they read on every part of the ramp.
const LIGHT_LABEL = "#FAF8F1";
const DARK_LABEL = "#1A1A17";

// Interpolate the theme's fields stops ([position, hex] pairs, low to high).
function rampColor(stops, frac) {
  for (let i = 1; i < stops.length; i++) {
    if (frac <= stops[i][0] || i === stops.length - 1) {
      const [p0, c0] = stops[i - 1];
      const [p1, c1] = stops[i];
      return mixRgb(c0, c1, Math.min(1, Math.max(0, (frac - p0) / (p1 - p0))));
    }
  }
}

function hexToRgb(hex) {
  const n = parseInt(hex.replace("#", ""), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function mixRgb(hexA, hexB, frac) {
  const a = hexToRgb(hexA);
  const b = hexToRgb(hexB);
  return a.map((ch, i) => Math.round(ch + (b[i] - ch) * frac));
}

function blendOver(rgb, alpha, bgHex) {
  const bg = hexToRgb(bgHex);
  return rgb.map((ch, i) => Math.round(ch * alpha + bg[i] * (1 - alpha)));
}

function relLuminance(rgb) {
  const srgb = rgb
    .map((ch) => ch / 255)
    .map((v) => (v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)));
  return 0.2126 * srgb[0] + 0.7152 * srgb[1] + 0.0722 * srgb[2];
}

function contrastRatio(rgb, hex) {
  const a = relLuminance(rgb);
  const b = relLuminance(hexToRgb(hex));
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}

function rgbStr(rgb) {
  return `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
}

function rgbaStr(rgb, alpha) {
  return `rgba(${rgb[0]}, ${rgb[1]}, ${rgb[2]}, ${alpha})`;
}

// Columns: the data's column names
const ACCIDENT_YEAR = "Accident Year"; // role: accident_year
const DEV_PERIOD = "Development Period"; // role: development_period
const AMOUNT = "Cumulative amount (USD)"; // role: cumulative_amount
const PROJECTED = "Projected"; // role: is_projected

// Data
// Chain-ladder style claim development: a fixed reporting pattern (the
// fraction of ultimate loss reported by each development period) applied
// to a per-accident-year ultimate loss estimate. A tiny seeded LCG adds
// realistic accident-year variation without relying on Math.random().
let lcgSeed = 42;
const reportPattern = [0.294, 0.512, 0.678, 0.792, 0.868, 0.918, 0.951, 0.972, 0.986, 1.0];
const ultimates = Array.from({ length: 10 }, (_, i) => {
  lcgSeed = (lcgSeed * 1103515245 + 12345) & 0x7fffffff;
  return 4_000_000 * Math.pow(1.045, i) * (0.94 + (lcgSeed / 0x7fffffff) * 0.12);
});
const data = ultimates.flatMap((ultimate, row) =>
  reportPattern.map((share, i) => ({
    [ACCIDENT_YEAR]: 2015 + row,
    [DEV_PERIOD]: i + 1,
    [AMOUNT]: Math.round((ultimate * share) / 100) * 100,
    [PROJECTED]: 2015 + row + i > 2024,
  })),
);

// Plot: everything below derives from data
const accidentYears = [...new Set(data.map((d) => d[ACCIDENT_YEAR]))].sort((a, b) => a - b);
const devPeriods = [...new Set(data.map((d) => d[DEV_PERIOD]))].sort((a, b) => a - b);
const columnTotal = (dev) => data.filter((d) => d[DEV_PERIOD] === dev).reduce((s, d) => s + d[AMOUNT], 0);
// Age-to-age development factor linking each period to the previous one
const devFactors = devPeriods.slice(1).map((dev, i) => columnTotal(dev) / columnTotal(devPeriods[i]));

const amounts = data.map((d) => d[AMOUNT]);
const minAmount = Math.min(...amounts);
const maxAmount = Math.max(...amounts);

function pointFor(d) {
  const frac = (d[AMOUNT] - minAmount) / (maxAmount - minAmount);
  const solidRgb = rampColor(t.seqFields, frac);
  const alpha = d[PROJECTED] ? 0.6 : 1;
  const displayedRgb = d[PROJECTED] ? blendOver(solidRgb, alpha, t.pageBg) : solidRgb;
  const labelColor =
    contrastRatio(displayedRgb, LIGHT_LABEL) > contrastRatio(displayedRgb, DARK_LABEL) ? LIGHT_LABEL : DARK_LABEL;

  return {
    x: devPeriods.indexOf(d[DEV_PERIOD]),
    y: accidentYears.indexOf(d[ACCIDENT_YEAR]),
    amount: d[AMOUNT],
    marker: {
      fillColor: d[PROJECTED] ? rgbaStr(solidRgb, alpha) : rgbStr(solidRgb),
      lineColor: d[PROJECTED] ? t.amber : t.pageBg,
      lineWidth: 2,
    },
    dataLabels: { style: { color: labelColor } },
  };
}

const actualPoints = data.filter((d) => !d[PROJECTED]).map(pointFor);
const projectedPoints = data.filter((d) => d[PROJECTED]).map(pointFor);

// --- Chart ---------------------------------------------------------------
// --- Chart ---------------------------------------------------------------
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
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        const idx = this.pos;
        if (idx < 0 || idx >= devPeriods.length) return "";
        return idx === 0
          ? `Dev ${devPeriods[idx]}`
          : `Dev ${devPeriods[idx]} ×${devFactors[idx - 1].toFixed(3)}`;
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
          return this.point.amount == null ? "" : "$" + this.point.amount.toLocaleString("en-US");
        },
        style: { fontSize: "13px", fontWeight: "600", textOutline: "none" },
      },
      animation: false,
      states: { hover: { enabled: false } },
    },
  },
  series: [
    { name: "Actual (observed)", color: t.palette[0], data: actualPoints },
    {
      name: "Projected (IBNR estimate)",
      color: t.amber,
      marker: { fillColor: rgbaStr(rampColor(t.seqFields, 0.5), 0.6), lineColor: t.amber, lineWidth: 2 },
      data: projectedPoints,
    },
  ],
});
