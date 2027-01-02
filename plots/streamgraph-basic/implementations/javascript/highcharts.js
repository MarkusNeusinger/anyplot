// anyplot.ai
// streamgraph-basic: Basic Stream Graph
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: time
const PLATFORM = "Platform"; // role: category
const SUBSCRIBERS = "Subscribers (millions)"; // role: value

// Data: monthly subscriber base for 5 streaming platforms over 3 years —
// some rise, some fade, one is flat, so the stack shows genuine hand-off
// between layers instead of everything drifting in the same direction.
const platformParams = [
  { name: "Streamly", base: 28, trend: 0.75, amp: 6, phase: 0.3 }, // steady grower
  { name: "Wavecast", base: 20, trend: 1.05, amp: 5, phase: 1.6 }, // fast riser
  { name: "Orbit", base: 34, trend: -0.55, amp: 7, phase: 2.4 }, // fading incumbent
  { name: "Nimbus", base: 14, trend: 0.1, amp: 8, phase: 4.2 }, // seasonal, flat trend
  { name: "Pulse", base: 10, trend: 0.35, amp: 3, phase: 5.4 }, // small, slow climb
];
// Small deterministic LCG so the wobble is reproducible without a real RNG.
let seed = 42;
const rand = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
};
const data = Array.from({ length: 36 }, (_, m) =>
  platformParams.map((p) => {
    const seasonal = p.amp * Math.sin(m / 4.5 + p.phase);
    const noise = (rand() - 0.5) * 2.5;
    const value = Math.max(2, p.base + p.trend * m + seasonal + noise);
    return {
      [MONTH]: new Date(Date.UTC(2022, m, 1)).toISOString().slice(0, 10),
      [PLATFORM]: p.name,
      [SUBSCRIBERS]: Math.round(value * 10) / 10,
    };
  }),
).flat();

// Plot: reads only data and the constants above
const months = [...new Set(data.map((d) => d[MONTH]))];
const platforms = [...new Set(data.map((d) => d[PLATFORM]))];
const monthCount = months.length;
const monthLabels = months.map((iso) => {
  const day = new Date(iso);
  const mon = day.toLocaleString("en-US", { month: "short", timeZone: "UTC" });
  return `${mon} '${String(day.getUTCFullYear()).slice(2)}`;
});
const seriesData = platforms.map((name) =>
  months.map((iso) => data.find((d) => d[MONTH] === iso && d[PLATFORM] === name)[SUBSCRIBERS]),
);
const yearSpan = `${months[0].slice(0, 4)}–${months[monthCount - 1].slice(0, 4)}`;

// --- Streamgraph baseline ------------------------------------------------
// A transparent first series lifts each month's stack by (maxTotal - total) / 2,
// so the stream stays centered on a middle line while its width follows the total.
const totals = months.map((_, m) => seriesData.reduce((sum, s) => sum + s[m], 0));
const maxTotal = Math.max(...totals);
const offsetSeries = {
  name: "offset",
  data: totals.map((total) => (maxTotal - total) / 2),
  color: "transparent",
  lineWidth: 0,
  enableMouseTracking: false,
  showInLegend: false,
};
const bandSeries = platforms.map((name, i) => ({ name, color: t.palette[i], data: seriesData[i] }));

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "areaspline",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "streamgraph-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Monthly subscriber base by streaming platform (millions)",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: monthLabels,
    tickInterval: 3,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: "transparent",
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: {
      text: `${MONTH} (${yearSpan})`,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
  },
  yAxis: {
    visible: false,
    reversedStacks: false,
    startOnTick: false,
    endOnTick: false,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    shared: false,
    formatter: function () {
      return `<b>${this.point.category}</b><br/><span style="color:${this.color}">●</span> ${this.series.name}: <b>${this.y}M</b> subscribers`;
    },
  },
  plotOptions: {
    series: {
      // The whole filled layer answers the pointer, so the tooltip names the layer under it.
      trackByArea: true,
      stickyTracking: false,
      animation: false,
      marker: { enabled: false },
      lineWidth: 1.5,
      lineColor: t.pageBg,
      stacking: "normal",
      fillOpacity: 1,
    },
  },
  series: [offsetSeries, ...bandSeries],
});
