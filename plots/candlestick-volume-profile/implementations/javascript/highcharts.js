// anyplot.ai
// candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Imprint palette: up = brand green, down = matte red (finance semantic), profile = blue
const UP_COLOR = t.palette[0];
const DOWN_COLOR = t.palette[4];
const PROFILE_COLOR = t.palette[2];

// Constants
const BIN_COUNT = 30; // equal-height price bins from the lowest low to the highest high
const VALUE_AREA_SHARE = 0.7; // the value area grows until it holds this share of the volume

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const OPEN = "Open (USD/FEU)"; // role: open
const HIGH = "High (USD/FEU)"; // role: high
const LOW = "Low (USD/FEU)"; // role: low
const CLOSE = "Close (USD/FEU)"; // role: close
const VOLUME = "Volume (contracts)"; // role: volume

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20250203;
  const rand = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
  const normal = () => Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand());
  // container freight future, Asia - North Europe lane: rally, sideways range, sharp drop, base
  const phases = [
    { days: 30, drift: 14, sd: 22, vol: 7200 },
    { days: 30, drift: 0, sd: 18, vol: 5200 },
    { days: 6, drift: -58, sd: 30, vol: 14500 },
    { days: 29, drift: 2, sd: 16, vol: 6100 },
  ];
  const rows = [];
  const day = new Date("2025-02-03T00:00:00Z");
  let close = 1860;
  let anchor = 0;
  for (const phase of phases) {
    for (let i = 0; i < phase.days; i++) {
      while (day.getUTCDay() === 0 || day.getUTCDay() === 6) day.setUTCDate(day.getUTCDate() + 1);
      if (phase.drift === 0 && i === 0) anchor = close;
      const pull = phase.drift === 0 ? (anchor - close) * 0.15 : 0;
      const open = close + normal() * 5;
      const next = open + phase.drift + pull + normal() * phase.sd;
      const high = Math.max(open, next) + Math.abs(normal()) * phase.sd * 0.7;
      const low = Math.min(open, next) - Math.abs(normal()) * phase.sd * 0.7;
      const move = Math.abs(next - open) / phase.sd;
      rows.push({
        [DATE]: day.toISOString().slice(0, 10),
        [OPEN]: Math.round(open),
        [HIGH]: Math.round(high),
        [LOW]: Math.round(low),
        [CLOSE]: Math.round(next),
        [VOLUME]: Math.round(phase.vol * (0.75 + 0.3 * rand() + 0.25 * move) / 10) * 10,
      });
      close = next;
      day.setUTCDate(day.getUTCDate() + 1);
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => [DATE, OPEN, HIGH, LOW, CLOSE, VOLUME].every((k) => d[k] != null));
const unit = (OPEN.match(/\(([^)]+)\)/) || [])[1] ?? "";
const priceTitle = unit ? `Price (${unit})` : "Price";
const fmtPrice = (v) => Highcharts.numberFormat(v, 2, ".", ",");

// Equal-height bins; each day's volume spread evenly from its low to its high
const lowest = Math.min(...rows.map((d) => d[LOW]));
const highest = Math.max(...rows.map((d) => d[HIGH]));
const binHeight = (highest - lowest) / BIN_COUNT || 1;
const binVolume = new Array(BIN_COUNT).fill(0);
for (const d of rows) {
  const [lo, hi] = [d[LOW], d[HIGH]];
  if (hi === lo) {
    binVolume[Math.min(BIN_COUNT - 1, Math.floor((lo - lowest) / binHeight))] += d[VOLUME];
    continue;
  }
  for (let b = 0; b < BIN_COUNT; b++) {
    const overlap = Math.min(lowest + (b + 1) * binHeight, hi) - Math.max(lowest + b * binHeight, lo);
    if (overlap > 0) binVolume[b] += (d[VOLUME] * overlap) / (hi - lo);
  }
}
const totalVolume = binVolume.reduce((a, b) => a + b, 0);
const binMid = (b) => lowest + (b + 0.5) * binHeight;

// Point of control: the largest bin; ties go to the bin nearest the range middle, then the lower one
const maxVolume = Math.max(...binVolume);
const middle = (lowest + highest) / 2;
const poc = binVolume
  .map((v, b) => b)
  .filter((b) => binVolume[b] === maxVolume)
  .sort((a, b) => Math.abs(binMid(a) - middle) - Math.abs(binMid(b) - middle) || a - b)[0];

// Value area: grow from the POC by the larger neighbour until the share is reached
let [vaLow, vaHigh] = [poc, poc];
let vaVolume = binVolume[poc];
while (vaVolume < VALUE_AREA_SHARE * totalVolume && (vaLow > 0 || vaHigh < BIN_COUNT - 1)) {
  const above = vaHigh < BIN_COUNT - 1 ? binVolume[vaHigh + 1] : -1;
  const below = vaLow > 0 ? binVolume[vaLow - 1] : -1;
  const nearerAbove = vaHigh + 1 - poc <= poc - (vaLow - 1);
  if (above > below || (above === below && nearerAbove)) vaVolume += binVolume[++vaHigh];
  else vaVolume += binVolume[--vaLow];
}
const vaShare = (100 * vaVolume) / totalVolume;
const binClass = (b) => (b === poc ? "poc" : b >= vaLow && b <= vaHigh ? "va" : "out");
// the blue sits darker on the dark page, so its translucent tones need more opacity there
const dark = t.theme === "dark";
const classStyle = {
  out: { name: "Volume outside value area", opacity: dark ? 0.5 : 0.32, legendIndex: 2 },
  va: { name: `Value area · ${vaShare.toFixed(1)} % of volume`, opacity: dark ? 0.78 : 0.68, legendIndex: 3 },
  poc: { name: "Point of control", opacity: 1, legendIndex: 4 },
};

// One rectangle per non-empty bin: an area from 0 to its volume, filled down to the bin's lower edge
const profileSeries = binVolume
  .map((v, b) => ({ v, b }))
  .filter(({ v }) => v > 0)
  .map(({ v, b }, i, all) => {
    const cls = binClass(b);
    const first = all.findIndex(({ b: other }) => binClass(other) === cls) === i;
    return {
      type: "area",
      xAxis: 1,
      id: first ? cls : undefined,
      linkedTo: first ? undefined : cls,
      name: classStyle[cls].name,
      legendIndex: classStyle[cls].legendIndex,
      color: PROFILE_COLOR,
      fillOpacity: classStyle[cls].opacity,
      lineWidth: 1,
      lineColor: t.pageBg,
      threshold: lowest + b * binHeight,
      marker: { enabled: false },
      states: { inactive: { opacity: 1 } },
      custom: { label: `${fmtPrice(lowest + b * binHeight)} – ${fmtPrice(lowest + (b + 1) * binHeight)}` },
      data: [
        [0, lowest + (b + 1) * binHeight],
        [v, lowest + (b + 1) * binHeight],
      ],
    };
  });

const candleX = (d) => new Date(d[DATE]).getTime();
const isUp = (d) => d[CLOSE] >= d[OPEN];
const wicks = (up) =>
  rows.filter((d) => isUp(d) === up).flatMap((d) => [[candleX(d), d[LOW]], [candleX(d), d[HIGH]], [candleX(d), null]]);
const axisStyle = { color: t.inkSoft, fontSize: "14px" };
const titleStyle = { color: t.inkSoft, fontSize: "16px" };
const padding = (highest - lowest) * 0.03;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [24, 24, 20, 20],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "candlestick-volume-profile · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Container freight future, Asia – North Europe lane · daily candles and volume by price in ${BIN_COUNT} bins of ${fmtPrice(binHeight)} ${unit}`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: [
    {
      type: "datetime",
      width: "66%",
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      labels: { format: "{value:%b %e}", style: axisStyle },
      title: { text: DATE, style: titleStyle },
    },
    {
      left: "69%",
      width: "31%",
      min: 0,
      max: maxVolume * 1.04,
      endOnTick: false,
      offset: 0,
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      tickAmount: 4,
      labels: {
        style: axisStyle,
        formatter() {
          return Highcharts.numberFormat(this.value / 1000, 0, ".", ",") + "k";
        },
      },
      title: { text: `${VOLUME} by price`, style: titleStyle },
    },
  ],
  yAxis: [
    {
      min: lowest - padding,
      max: highest + padding,
      startOnTick: false,
      endOnTick: false,
      gridLineColor: t.grid,
      lineColor: t.inkSoft,
      lineWidth: 1,
      labels: { style: axisStyle, formatter() { return Highcharts.numberFormat(this.value, 0, ".", ","); } },
      title: { text: priceTitle, style: titleStyle },
      reversedStacks: false,
      plotLines: [
        { value: binMid(poc), color: t.ink, width: 1.5, dashStyle: "Dash", zIndex: 5 },
      ],
    },
    {
      linkedTo: 0,
      opposite: true,
      gridLineWidth: 0,
      title: { text: null },
      tickPositions: [binMid(poc)],
      tickLength: 0,
      labels: {
        style: { color: t.ink, fontSize: "15px", fontWeight: "600" },
        formatter() {
          return `POC ${fmtPrice(this.value)} ${unit}`;
        },
      },
    },
  ],
  legend: {
    align: "left",
    verticalAlign: "top",
    layout: "horizontal",
    x: 60,
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" },
    itemHoverStyle: { color: t.ink },
    symbolRadius: 0,
  },
  tooltip: {
    formatter() {
      if (this.series.options.custom) {
        return `${this.series.options.custom.label} ${unit}<br>${Highcharts.numberFormat(this.x, 0, ".", ",")} contracts`;
      }
      const d = rows.find((r) => candleX(r) === this.x);
      return d
        ? `${d[DATE]}<br>O ${d[OPEN]} · H ${d[HIGH]} · L ${d[LOW]} · C ${d[CLOSE]}<br>${VOLUME}: ${Highcharts.numberFormat(d[VOLUME], 0, ".", ",")}`
        : false;
    },
  },
  plotOptions: {
    series: { animation: false },
    column: {
      stacking: "normal",
      grouping: false,
      borderWidth: 0,
      pointPadding: 0.12,
      groupPadding: 0,
      minPointLength: 2,
    },
    line: { lineWidth: 1.6, cropThreshold: Infinity, marker: { enabled: false }, showInLegend: false },
  },
  series: [
    {
      type: "line",
      name: "Up wicks",
      color: UP_COLOR,
      linkedTo: "up",
      enableMouseTracking: false,
      data: wicks(true),
    },
    {
      type: "line",
      name: "Down wicks",
      color: DOWN_COLOR,
      linkedTo: "down",
      enableMouseTracking: false,
      data: wicks(false),
    },
    {
      type: "column",
      name: "body base",
      color: "transparent",
      showInLegend: false,
      enableMouseTracking: false,
      data: rows.map((d) => [candleX(d), Math.min(d[OPEN], d[CLOSE])]),
    },
    {
      type: "column",
      id: "up",
      name: "Up day (close ≥ open)",
      legendIndex: 0,
      color: UP_COLOR,
      data: rows.map((d) => [candleX(d), isUp(d) ? d[CLOSE] - d[OPEN] : null]),
    },
    {
      type: "column",
      id: "down",
      name: "Down day (close < open)",
      legendIndex: 1,
      color: DOWN_COLOR,
      data: rows.map((d) => [candleX(d), isUp(d) ? null : d[OPEN] - d[CLOSE]]),
    },
    ...profileSeries,
  ],
});
