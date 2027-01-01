// anyplot.ai
// line-load-duration: Load Duration Curve for Energy Systems
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const BASE_CAP  = 600;   // MW, generation capacity tiers
const INTER_CAP = 900;
const PEAK_CAP  = 1200;

// Columns: set these to your data's column names
const HOUR = "Hours of the Year (sorted by descending demand)";  // role: hour
const LOAD = "Power Demand (MW)";  // role: load_mw

// Data: replace this block with your own records, one object per hour, sorted by descending load
let _seed = 42;
function rand() {
  _seed = (_seed * 1664525 + 1013904223) >>> 0;
  return _seed / 4294967296;
}
const data = Array.from({ length: 8760 }, (_, h) => {
  const dayOfYear = Math.floor(h / 24);
  const hourOfDay = h % 24;
  const seasonal = 200 * Math.cos((2 * Math.PI * dayOfYear) / 365);
  const morning = 250 * Math.exp(-0.5 * Math.pow((hourOfDay - 9) / 2, 2));
  const evening = 220 * Math.exp(-0.5 * Math.pow((hourOfDay - 19) / 2, 2));
  const noise = 60 * (rand() * 2 - 1);
  return 700 + seasonal + morning + evening + noise;
})
  .sort((a, b) => b - a)
  .map((load, rank) => ({ [HOUR]: rank, [LOAD]: load }));

// Plot: reads only data and the constants above
const rawLoads = data.map((d) => d[LOAD]);

// Hour indices where the load first drops below each threshold
const interHour = rawLoads.findIndex(v => v < INTER_CAP);
const baseHour  = rawLoads.findIndex(v => v < BASE_CAP);

// Stacked series data — each layer's sum equals the total load
const baseData  = rawLoads.map(v => Math.min(v, BASE_CAP));
const interData = rawLoads.map(v => Math.max(0, Math.min(v, INTER_CAP) - BASE_CAP));
const peakData  = rawLoads.map(v => Math.max(0, v - INTER_CAP));

// Total annual energy (sum of hourly MWh → TWh)
const totalTWh = rawLoads.reduce((s, v) => s + v, 0) / 1e6;

// Axis top leaves room above the highest of capacity line and load
const yTop = Math.ceil(Math.max(PEAK_CAP, ...rawLoads) / 100) * 100;

// Ordered tiers (base < intermediate < peak): steps of the Imprint seq ramp (marks stops)
function rampColor(pos) {
  const i = t.seqMarks.findIndex(([p]) => p >= pos);
  const [p0, c0] = t.seqMarks[i - 1], [p1, c1] = t.seqMarks[i];
  const k = (pos - p0) / (p1 - p0);
  const ch = (c, j) => parseInt(c.slice(1 + 2 * j, 3 + 2 * j), 16);
  return "#" + [0, 1, 2].map(j => Math.round(ch(c0, j) + k * (ch(c1, j) - ch(c0, j))).toString(16).padStart(2, "0")).join("");
}
const GREEN = rampColor(0.05);  // base
const OCHRE = rampColor(0.45);  // intermediate
const RED   = rampColor(0.9);   // peak

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "line-load-duration · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Total annual energy consumption: " + totalTWh.toFixed(2) + " TWh",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: {
      text: HOUR,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    // Vertical dashed dividers at region boundaries
    plotLines: [
      { value: interHour, color: t.inkSoft, dashStyle: "ShortDash", width: 1, zIndex: 3 },
      { value: baseHour,  color: t.inkSoft, dashStyle: "ShortDash", width: 1, zIndex: 3 },
    ],
  },
  yAxis: {
    min: 0,
    max: yTop,
    title: {
      text: LOAD,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    // Horizontal dashed lines at capacity tiers
    plotLines: [
      {
        value: BASE_CAP,
        color: GREEN,
        dashStyle: "Dash",
        width: 2,
        zIndex: 4,
        label: {
          text: "Base capacity — " + BASE_CAP + " MW",
          style: { color: GREEN, fontSize: "13px", fontWeight: "600" },
          align: "right",
          x: -5,
          y: -6,
        },
      },
      {
        value: INTER_CAP,
        color: OCHRE,
        dashStyle: "Dash",
        width: 2,
        zIndex: 4,
        label: {
          text: "Intermediate capacity — " + INTER_CAP + " MW",
          style: { color: OCHRE, fontSize: "13px", fontWeight: "600" },
          align: "right",
          x: -5,
          y: -6,
        },
      },
      {
        value: PEAK_CAP,
        color: RED,
        dashStyle: "Dash",
        width: 2,
        zIndex: 4,
        label: {
          text: "Peak capacity — " + PEAK_CAP + " MW",
          style: { color: RED, fontSize: "13px", fontWeight: "600" },
          align: "right",
          x: -5,
          y: -6,
        },
      },
    ],
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "<span style=\"font-size: 12px\">Hour of year (ranked): {point.x}</span><br/>",
    pointFormat: "<span style=\"color:{point.color}\">●</span> {series.name}: <b>{point.y:.2f} MW</b><br/>" +
      "Total demand at this hour: <b>{point.stackTotal:.2f} MW</b>",
  },
  plotOptions: {
    series: { animation: false, turboThreshold: 0 },
    area: {
      stacking: "normal",
      lineWidth: 0,
      marker: { enabled: false },
      fillOpacity: 0.88,
    },
  },
  series: [
    // Highcharts stacks the first series on top, so peak comes first
    { name: "Peak Load", data: peakData, color: RED, legendIndex: 2 },
    { name: "Intermediate Load", data: interData, color: OCHRE, legendIndex: 1 },
    { name: "Base Load", data: baseData, color: GREEN, legendIndex: 0 },
    {
      type: "line",
      name: "Load Duration Curve",
      data: rawLoads,
      color: t.ink,
      lineWidth: 1.5,
      marker: { enabled: false },
      showInLegend: false,
      enableMouseTracking: false,
      zIndex: 10,
    },
    {
      // Invisible anchors at region centres carry the direct region labels
      type: "scatter",
      name: "Region labels",
      showInLegend: false,
      enableMouseTracking: false,
      marker: { enabled: false },
      zIndex: 11,
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        allowOverlap: true,
        verticalAlign: "middle",
        y: 0,
        backgroundColor: t.pageBg,
        borderRadius: 4,
        padding: 5,
        style: { color: t.ink, fontSize: "15px", fontWeight: "700", textOutline: "none" },
      },
      data: [
        { name: "Peak Load", x: Math.round(interHour * 0.3), y: (INTER_CAP + rawLoads[Math.round(interHour * 0.3)]) / 2 },
        { name: "Intermediate Load", x: Math.round(interHour + 0.25 * (baseHour - interHour)), y: (BASE_CAP + rawLoads[Math.round(interHour + 0.25 * (baseHour - interHour))]) / 2 },
        { name: "Base Load", x: Math.round((baseHour + 8760) / 2), y: BASE_CAP / 2 },
      ],
    },
  ],
});
