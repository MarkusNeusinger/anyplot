// anyplot.ai
// pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const DARK_INK = "#1A1A17";
const LIGHT_INK = "#F0EFE8";
const MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F"; // Imprint muted anchor, for the connectors

// Constants
const N_BAR = 4; // how many of the smallest categories move into the bar
const MERGED_NAME = "Other";

// relative luminance and the theme ink that contrasts more with a fill
const luminance = (c) => {
  const lin = Highcharts.color(c).rgba.slice(0, 3).map((v) => (v / 255 <= 0.04045 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4));
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
};
const inkOn = (fill) => (luminance(fill) > 0.18 ? DARK_INK : LIGHT_INK);

// Columns: set these to your data's column names
const COST_ITEM = "Cost item"; // role: category
const COST = "Cost (thousand EUR)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [COST_ITEM]: "Shell construction", [COST]: 118 },
  { [COST_ITEM]: "Interior finishing", [COST]: 84 },
  { [COST_ITEM]: "Building services", [COST]: 61 },
  { [COST_ITEM]: "Roof & facade", [COST]: 39 },
  { [COST_ITEM]: "Site preparation", [COST]: 12.5 },
  { [COST_ITEM]: "Permits & fees", [COST]: 8.2 },
  { [COST_ITEM]: "Landscaping", [COST]: 6.4 },
  { [COST_ITEM]: "Surveying", [COST]: 3.1 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[COST] != null && d[COST] > 0).sort((a, b) => b[COST] - a[COST]);
const total = rows.reduce((s, d) => s + d[COST], 0);
let cut = Math.max(1, rows.length - N_BAR);
while (cut > 1 && rows[cut - 1][COST] === rows[cut][COST]) cut--; // a tie with the last moved category moves too
const pieRows = rows.slice(0, cut);
const barRows = rows.slice(cut);
const merged = barRows.reduce((s, d) => s + d[COST], 0);
const pct = (v) => `${((100 * v) / total).toFixed(1)}%`;

// Geometry in CSS px: the pie on the left, the bar to its right, centered on the pie's middle height
const margin = [96, 20, 20, 20];
const plotW = window.ANYPLOT_SIZE.width - margin[1] - margin[3];
const plotH = window.ANYPLOT_SIZE.height - margin[0] - margin[2];
const R = Math.min(plotH * 0.46, plotW * 0.22);
const cx = plotW * 0.34;
const cy = plotH / 2;
const explode = 18;
const half = (Math.PI * merged) / total; // half the merged slice's angle, in radians
const barH = Math.min(2 * R, Math.max(1.64 * R, 2.1 * R * Math.sin(half)));
const barW = plotW * 0.135;
const barX = cx + R + plotW * 0.15;
const barTop = cy - barH / 2;

// Merged slice first, pointing right (90°); the pie slices follow clockwise, largest first
const mergedColor = t.palette[pieRows.length];
const pieData = [
  { name: MERGED_NAME, y: merged, color: mergedColor, sliced: true },
  ...pieRows.map((d, i) => ({ name: d[COST_ITEM], y: d[COST], color: t.palette[i] })),
].map((p) => ({ ...p, share: pct(p.y), dataLabels: { style: { color: inkOn(p.color) } } }));

// Bar segments: shades of the merged color, darkest on top, lightest at the bottom
const shade = (f) => Highcharts.color(mergedColor).tweenTo(Highcharts.color(f < 0 ? DARK_INK : LIGHT_INK), Math.abs(f));
const barSeries = barRows.map((d, j) => {
  const color = shade(barRows.length > 1 ? -0.3 + (0.65 * j) / (barRows.length - 1) : 0);
  const segH = (barH * d[COST]) / merged;
  const fits = segH >= 46;
  return {
    type: "column",
    name: d[COST_ITEM],
    xAxis: 1,
    yAxis: 1,
    color,
    data: [{ y: d[COST], share: pct(d[COST]) }],
    dataLabels: {
      enabled: true,
      inside: true,
      crop: false,
      overflow: "allow",
      verticalAlign: "middle",
      align: fits ? "center" : "left",
      x: fits ? 0 : barW + 14,
      format: fits ? "{series.name}<br>{point.share}" : "{series.name} {point.share}",
      style: { color: fits ? inkOn(color) : t.ink, fontSize: "15px", fontWeight: "500", textOutline: "none" },
    },
  };
});

// Connector lines from the moved rim corners of the merged slice to the bar's near corners
const corner = (a) => [cx + explode + R * Math.cos(a), cy + R * Math.sin(a)];
const connector = (from, to) => ({
  type: "line",
  data: [from, to],
  color: MUTED,
  lineWidth: 1.5,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  zIndex: 5, // above the page-colored slice and segment borders, so the lines reach the corners
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    margin,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "pie-breakout-bar · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${COST}, total ${total.toFixed(1)} · the bar splits the ${MERGED_NAME} slice (${pct(merged)}) at a larger scale`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  legend: { enabled: false },
  tooltip: {
    headerFormat: '<span style="font-size: 13px">{series.name}</span><br/>',
    pointFormat: "<b>{point.y:.1f}</b> · {point.share} of the total",
  },
  xAxis: [
    { min: 0, max: plotW, visible: false },
    { left: margin[3] + barX, width: barW, visible: false },
  ],
  yAxis: [
    { min: 0, max: plotH, reversed: true, visible: false, startOnTick: false, endOnTick: false },
    {
      top: margin[0] + barTop,
      height: barH,
      min: 0,
      max: merged,
      visible: false,
      startOnTick: false,
      endOnTick: false,
      reversedStacks: true,
    },
  ],
  plotOptions: {
    series: { animation: false, states: { inactive: { opacity: 1 } } },
    column: { stacking: "normal", pointPadding: 0, groupPadding: 0, borderWidth: 1.5, borderColor: t.pageBg, borderRadius: 0 },
    pie: { borderWidth: 2, borderColor: t.pageBg },
  },
  series: [
    {
      type: "pie",
      name: COST,
      center: [cx - 2 * explode, cy - 2 * explode], // Highcharts adds twice slicedOffset to a pixel center
      size: 2 * R,
      slicedOffset: explode,
      startAngle: 90 - (half * 180) / Math.PI,
      data: pieData,
      dataLabels: {
        enabled: true,
        distance: -R * 0.36,
        format: "{point.name}<br>{point.share}",
        style: { fontSize: "16px", fontWeight: "500", textOutline: "none" },
      },
    },
    ...barSeries,
    connector(corner(-half), [barX, barTop]),
    connector(corner(half), [barX, barTop + barH]),
  ],
});
