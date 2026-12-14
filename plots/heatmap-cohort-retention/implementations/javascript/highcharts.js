// anyplot.ai
// heatmap-cohort-retention: Cohort Retention Heatmap
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COHORT = "Signup cohort";  // role: cohort
const PERIOD = "Weeks since signup";  // role: period
const RETENTION = "Retention (%)";  // role: retention_rate
const COHORT_SIZE = "Cohort size";  // role: cohort_size

// Data: replace this block with your own records, one object per row
const cohortNames = ["Jan 2024", "Feb 2024", "Mar 2024", "Apr 2024", "May 2024",
                     "Jun 2024", "Jul 2024", "Aug 2024", "Sep 2024", "Oct 2024"];
const cohortSizes = [1842, 1654, 2103, 1798, 2247, 1923, 1756, 2089, 1945, 2312];
// Week-1 retention per cohort, decaying as a power law; later cohorts have fewer weeks observed
const weekOneRetention = [0.72, 0.68, 0.75, 0.70, 0.78, 0.65, 0.71, 0.74, 0.69, 0.76];
const data = cohortNames.flatMap((name, c) =>
  Array.from({ length: cohortNames.length - c }, (_, p) => ({
    [COHORT]: name,
    [PERIOD]: p,
    [RETENTION]: Math.round(100 * Math.pow(weekOneRetention[c], p)),
    [COHORT_SIZE]: cohortSizes[c]
  }))
);

// Plot: reads only data and the constants above
const cohorts = [...new Set(data.map((d) => d[COHORT]))];
const periods = [...new Set(data.map((d) => d[PERIOD]))].sort((a, b) => a - b);
const sizeOf = (name) => data.find((d) => d[COHORT] === name)[COHORT_SIZE];
const valueMax = Math.max(...data.map((d) => d[RETENTION]));

// Retention subtitle derived from the first period after signup
const weekOne = data.filter((d) => d[PERIOD] === periods[1]);
const best = weekOne.reduce((a, b) => (b[RETENTION] > a[RETENTION] ? b : a));
const mean = Math.round(weekOne.reduce((s, d) => s + d[RETENTION], 0) / weekOne.length);

// Imprint sequential (fields) ramp: low retention light, high retention dark
function rampColor(value) {
  const f = value / valueMax;
  const stops = t.seqFields;
  let i = 1;
  while (i < stops.length - 1 && f > stops[i][0]) i++;
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  const k = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  return Highcharts.color(c0).tweenTo(Highcharts.color(c1), k);
}

// Relative luminance picks the label color for contrast
function textColorFor(rgb) {
  const [r, g, b] = rgb.match(/\d+(\.\d+)?/g).map(Number);
  const lin = (x) => (x / 255 <= 0.04045 ? x / 255 / 12.92 : Math.pow((x / 255 + 0.055) / 1.055, 2.4));
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b) < 0.22 ? "#FAF8F1" : "#1A1A17";
}

// Colour bar: 30 stacked squares to the right of the last column, high retention at the top
const BAR_STEPS = 30;
const barX = periods.length + 0.35;
const barStep = cohorts.length / BAR_STEPS;
const barData = Array.from({ length: BAR_STEPS }, (_, i) => {
  const value = (1 - i / (BAR_STEPS - 1)) * valueMax;
  const label = i === 0 ? `${valueMax}%` : i === (BAR_STEPS - 1) / 2 + 0.5 | 0 ? `${Math.round(valueMax / 2)}%` : i === BAR_STEPS - 1 ? "0%" : null;
  return { x: barX, y: -0.5 + (i + 0.5) * barStep, color: rampColor(value), label };
});

// Cell size in CSS px: the square marker's radius fills the smaller side of a cell
const MARGIN = [96, 40, 70, 235];
const { width, height } = window.ANYPLOT_SIZE;
const cell = Math.min((width - MARGIN[1] - MARGIN[3]) / (periods.length + 1.2), (height - MARGIN[0] - MARGIN[2]) / cohorts.length);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: MARGIN
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "heatmap-cohort-retention · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
  },
  subtitle: {
    text: `${best[COHORT]} leads all cohorts with ${best[RETENTION]}% week-${best[PERIOD]} retention — average across cohorts: ${mean}%`,
    style: { color: t.inkSoft, fontSize: "14px" }
  },
  xAxis: {
    categories: periods.map((p) => `Wk ${p}`),
    min: -0.5,
    max: periods.length + 0.7,
    tickPositions: periods.map((_, i) => i),
    startOnTick: false,
    endOnTick: false,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: PERIOD, margin: 12, style: { color: t.inkSoft, fontSize: "16px" } }
  },
  yAxis: {
    categories: cohorts.map((name) => `${name}  (n = ${sizeOf(name).toLocaleString("en-US")})`),
    reversed: true,
    min: -0.5,
    max: cohorts.length - 0.5,
    tickPositions: cohorts.map((_, i) => i),
    startOnTick: false,
    endOnTick: false,
    lineWidth: 0,
    gridLineWidth: 0,
    tickLength: 0,
    labels: { style: { color: t.inkSoft, fontSize: "13px" } },
    title: { text: COHORT, margin: 24, style: { color: t.inkSoft, fontSize: "16px" } }
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [{
    type: "scatter",
    name: RETENTION,
    marker: { symbol: "square", radius: cell / 2 - 6, lineWidth: 0, states: { hover: { enabled: false } } },
    dataLabels: {
      enabled: true,
      allowOverlap: true,
      crop: false,
      overflow: "allow",
      verticalAlign: "middle",
      y: 0,
      style: { fontSize: "14px", fontWeight: "700", textOutline: "none" },
      formatter() { return this.point.value + "%"; }
    },
    data: data.map((d) => {
      const color = rampColor(d[RETENTION]);
      return {
        x: periods.indexOf(d[PERIOD]),
        y: cohorts.indexOf(d[COHORT]),
        value: d[RETENTION],
        color,
        dataLabels: { style: { color: textColorFor(color), fontSize: "14px", fontWeight: "700", textOutline: "none" } }
      };
    })
  }, {
    type: "scatter",
    name: "Retention",
    enableMouseTracking: false,
    marker: { symbol: "square", radius: (barStep * cell) / 2 + 0.5, lineWidth: 0, states: { hover: { enabled: false } } },
    dataLabels: {
      enabled: true,
      align: "left",
      verticalAlign: "middle",
      y: 0,
      x: 20,
      allowOverlap: true,
      crop: false,
      overflow: "allow",
      style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" },
      formatter() { return this.point.label; }
    },
    data: barData
  }]
});
