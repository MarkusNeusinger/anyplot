// anyplot.ai
// pie-basic: Basic Pie Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-20
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VENDOR = "Vendor"; // role: category
const SHARE = "Market share (%)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [VENDOR]: "Nimbus Cloud", [SHARE]: 31.4 },
  { [VENDOR]: "Vertex Systems", [SHARE]: 22.8 },
  { [VENDOR]: "Halcyon Labs", [SHARE]: 18.5 },
  { [VENDOR]: "Ferro Dynamics", [SHARE]: 12.9 },
  { [VENDOR]: "Quinta Networks", [SHARE]: 8.7 },
  { [VENDOR]: "Others", [SHARE]: 5.7 },
];

// Plot: reads only data and the constants above
const maxShare = Math.max(...data.map((d) => d[SHARE]).filter((v) => v != null));
const leaderIndex = data.findIndex((d) => d[SHARE] === maxShare);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "pie",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "pie-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Cloud infrastructure market share by vendor",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  tooltip: {
    pointFormat: `${SHARE}: <b>{point.percentage:.1f}%</b>`,
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    pie: {
      allowPointSelect: false,
      showInLegend: true,
      borderWidth: 2,
      borderColor: t.pageBg,
      slicedOffset: 24,
      dataLabels: {
        enabled: true,
        distance: 20,
        // Leader lines with a bend keep the labels of narrow slices clear of the ring.
        connectorShape: "crookedLine",
        crookDistance: "70%",
        style: {
          color: t.ink,
          fontSize: "15px",
          fontWeight: "600",
          textOutline: "none",
        },
        format: "{point.percentage:.1f}%",
      },
    },
  },
  series: [
    {
      name: SHARE,
      colorByPoint: true,
      data: data.map((d, i) => ({
        name: d[VENDOR],
        y: d[SHARE],
        // Pull the largest slice out slightly for emphasis
        sliced: i === leaderIndex,
        selected: i === leaderIndex,
      })),
    },
  ],
});
