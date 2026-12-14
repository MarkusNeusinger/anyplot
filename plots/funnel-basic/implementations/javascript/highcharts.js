// anyplot.ai
// funnel-basic: Basic Funnel Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: square

// Only the core Highcharts bundle is loaded (no `funnel` module), so the
// funnel is built from core bar series: an invisible spacer series pushes each
// bar to the centre, and the visible series is stacked on top of it, so every
// bar's width is its value and all bars share one vertical axis.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STAGE = "Stage"; // role: stage
const VISITORS = "Unique sessions"; // role: value

// Data: replace this block with your own records, one object per row (largest stage first)
const data = [
  { [STAGE]: "Site Visitors", [VISITORS]: 48000 },
  { [STAGE]: "Product Views", [VISITORS]: 26400 },
  { [STAGE]: "Added to Cart", [VISITORS]: 11200 },
  { [STAGE]: "Started Checkout", [VISITORS]: 6100 },
  { [STAGE]: "Completed Purchase", [VISITORS]: 3850 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[VISITORS] != null);
const first = rows[0][VISITORS];
const last = rows[rows.length - 1][VISITORS];
const pct = (v) => `${((v / first) * 100).toFixed(1)}%`;
const fmt = (v) => v.toLocaleString("en-US");

// Imprint palette in order, skipping position 5 (matte red, the bad/error
// anchor): the narrowest stage is a successful purchase, so palette order
// never implies the funnel's happy ending is "bad". See default-style-guide.md
// "Semantic exception".
const colors = t.palette.filter((_, k) => k !== 4);

function labelColorFor(bgHex) {
  const c = parseInt(bgHex.slice(1), 16);
  const luma = (0.299 * ((c >> 16) & 255) + 0.587 * ((c >> 8) & 255) + 0.114 * (c & 255)) / 255;
  return luma > 0.55 ? "#1A1A17" : "#FFFDF6";
}

// Title (fontsize scaled off the 67-char baseline)
const TITLE_TEXT = "Checkout Conversion · funnel-basic · javascript · highcharts · anyplot.ai";
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 110,
    marginBottom: 50,
    marginLeft: 210,
    marginRight: 40,
  },
  credits: { enabled: false },
  title: {
    text: TITLE_TEXT,
    style: { color: t.ink, fontSize: TITLE_FS + "px", fontWeight: "600" },
  },
  subtitle: {
    text: `Simulated site sessions, ${fmt(first)} visitors → ${fmt(last)} purchases (${pct(last)} overall)`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: rows.map((d) => d[STAGE]),
    lineWidth: 0,
    tickLength: 0,
    labels: {
      useHTML: false,
      style: { color: t.ink, fontSize: "16px", fontWeight: "600" },
      formatter() {
        return `${this.value}<br/>${pct(rows[this.pos][VISITORS])} of visitors`;
      },
    },
  },
  yAxis: { visible: false, reversedStacks: false, min: 0, max: first, title: { text: null }, gridLineWidth: 0 },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink },
    formatter() {
      return `<b>${this.key}</b><br/>${fmt(this.y)} (${pct(this.y)} of visitors)`;
    },
  },
  plotOptions: {
    series: { animation: false, stacking: "normal", states: { inactive: { opacity: 1 } } },
    bar: { pointPadding: 0, groupPadding: 0.05, borderWidth: 3, borderColor: t.pageBg, borderRadius: 0 },
  },
  series: [
    {
      name: "Spacer",
      data: rows.map((d) => (first - d[VISITORS]) / 2),
      color: "transparent",
      borderWidth: 0,
      enableMouseTracking: false,
      showInLegend: false,
      dataLabels: { enabled: false },
    },
    {
      name: VISITORS,
      data: rows.map((d, i) => ({
        y: d[VISITORS],
        color: colors[i % colors.length],
        dataLabels: { style: { color: labelColorFor(colors[i % colors.length]) } },
      })),
      dataLabels: {
        enabled: true,
        inside: true,
        align: "center",
        verticalAlign: "middle",
        crop: false,
        overflow: "allow",
        style: { fontSize: "16px", fontWeight: "600", textOutline: "none" },
        formatter() {
          return fmt(this.y);
        },
      },
    },
  ],
});
