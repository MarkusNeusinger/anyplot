// anyplot.ai
// gauge-activity-rings: Activity Rings Progress Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const isDark = window.ANYPLOT_THEME === "dark";

// Columns: set these to your data's column names
const METRIC = "Metric"; // role: metric
const VALUE = "Value"; // role: value
const GOAL = "Goal"; // role: goal

// Data
// Daily fitness summary, outer ring first (Move), innermost last (Stand)
const data = [
  { [METRIC]: "Move", [VALUE]: 420, [GOAL]: 600 },
  { [METRIC]: "Exercise", [VALUE]: 25, [GOAL]: 30 },
  { [METRIC]: "Stand", [VALUE]: 9, [GOAL]: 12 },
];

// Plot
// Units shown in the legend, keyed by metric
const UNITS = { Move: "kcal", Exercise: "min", Stand: "hr" };

// Low-opacity hue vanishes on the near-black page at 18%; 25% keeps the track visible
const trackOpacity = isDark ? 0.25 : 0.18;

// Ring geometry as fractions of the outermost radius: equal stroke, gap = 25% of stroke
const n = data.length;
const stroke = 1 / (1.5 * n + 0.5);
const pitch = stroke * 1.25;
const pct = (d) => Math.round((d[VALUE] / d[GOAL]) * 100);

// Each ring is two concentric pies: a full-circle track and the progress arc
const ringSeries = (d, i) => {
  const outer = 1 - i * pitch;
  const geometry = {
    size: `${outer * 100}%`,
    innerSize: `${((outer - stroke) / outer) * 100}%`,
  };
  const frac = Math.min(d[VALUE] / d[GOAL], 1);
  return [
    {
      ...geometry,
      name: d[METRIC] + " track",
      showInLegend: false,
      enableMouseTracking: false,
      data: [{ name: d[METRIC], y: 1, color: Highcharts.color(t.palette[i]).setOpacity(trackOpacity).get() }],
    },
    {
      ...geometry,
      name: `<b>${d[METRIC]}</b>  ${d[VALUE]}/${d[GOAL]} ${UNITS[d[METRIC]] ?? ""} ·${pct(d)}%`,
      color: t.palette[i],
      legendSymbolColor: t.palette[i],
      showInLegend: true,
      legendType: "series",
      data: [
        {
          name: d[METRIC],
          y: frac,
          color: t.palette[i],
        },
        { name: "remaining", y: 1 - frac, color: "transparent", showInLegend: false },
      ],
    },
  ];
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [20, 20, 20, 20],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "gauge-activity-rings · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  // Center headline: the primary metric's completion, inside the innermost ring
  subtitle: {
    text: `<span style="font-size:46px;font-weight:700">${pct(data[0])}%</span><br>${data[0][METRIC]} goal`,
    useHTML: true,
    floating: true,
    align: "center",
    verticalAlign: "middle",
    y: 8,
    style: { color: t.inkSoft, fontSize: "14px", textAlign: "center" },
  },
  caption: {
    text: "Daily fitness goal completion",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  legend: {
    useHTML: true,
    symbolRadius: 7,
    symbolHeight: 14,
    symbolWidth: 14,
    itemDistance: 28,
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "400" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false },
    pie: {
      startAngle: 0,
      borderWidth: 0,
      borderRadius: "50%",
      center: ["50%", "50%"],
      dataLabels: { enabled: false },
      states: { hover: { enabled: false }, inactive: { enabled: false } },
    },
  },
  series: data.flatMap(ringSeries).map((s) => ({ type: "pie", ...s })),
});
