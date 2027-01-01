// anyplot.ai
// heatmap-cohort-retention: Cohort Retention Heatmap
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COHORT = "Signup cohort";  // role: cohort
const PERIOD = "Months since signup";  // role: period
const RETENTION = "Retention (%)";  // role: retention_rate
const COHORT_SIZE = "Cohort size";  // role: cohort_size

// Period word: the step between the cohorts (monthly signups), used in tick labels and the subtitle
const PERIOD_WORD = "Month";

// Data: replace this block with your own records, one object per row
const cohortNames = ["Jan 2024", "Feb 2024", "Mar 2024", "Apr 2024", "May 2024",
                     "Jun 2024", "Jul 2024", "Aug 2024", "Sep 2024", "Oct 2024"];
const cohortSizes = [1842, 1654, 2103, 1798, 2247, 1923, 1756, 2089, 1945, 2312];
// Month-1 retention per cohort, decaying as a power law; later cohorts have fewer months observed
const monthOneRetention = [0.72, 0.68, 0.75, 0.70, 0.78, 0.65, 0.71, 0.74, 0.69, 0.76];
const data = cohortNames.flatMap((name, c) =>
  Array.from({ length: cohortNames.length - c }, (_, p) => ({
    [COHORT]: name,
    [PERIOD]: p,
    [RETENTION]: Math.round(100 * Math.pow(monthOneRetention[c], p)),
    [COHORT_SIZE]: cohortSizes[c]
  }))
);

// Plot: reads only data and the constants above
const cohorts = [...new Set(data.map((d) => d[COHORT]))];
const periods = [...new Set(data.map((d) => d[PERIOD]))].sort((a, b) => a - b);
const sizeOf = (name) => data.find((d) => d[COHORT] === name)[COHORT_SIZE];
const valueMax = Math.max(...data.map((d) => d[RETENTION]));
const fmt = (n) => n.toLocaleString("en-US");

// Subtitle derived from the first period after signup
const firstStep = data.filter((d) => d[PERIOD] === periods[1]);
const best = firstStep.reduce((a, b) => (b[RETENTION] > a[RETENTION] ? b : a));
const mean = Math.round(firstStep.reduce((s, d) => s + d[RETENTION], 0) / firstStep.length);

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

// Relative luminance picks the cell text color for contrast
function textColorFor(rgb) {
  const [r, g, b] = rgb.match(/\d+(\.\d+)?/g).map(Number);
  const lin = (x) => (x / 255 <= 0.04045 ? x / 255 / 12.92 : Math.pow((x / 255 + 0.055) / 1.055, 2.4));
  const L = 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
  return L < 0.22 ? "#FAF8F1" : "#1A1A17";
}

// One stacked column series per cohort: each cell is a unit-high column segment, missing months stay empty
const series = cohorts.map((name) => ({
  type: "column",
  name,
  data: periods.map((p) => {
    const d = data.find((r) => r[COHORT] === name && r[PERIOD] === p);
    if (!d) return null;
    const fill = rampColor(d[RETENTION]);
    return {
      y: 1,
      color: fill,
      custom: { retention: d[RETENTION], size: d[COHORT_SIZE] },
      dataLabels: { style: { color: textColorFor(fill) } }
    };
  })
}));

// Color bar: high retention at the top, drawn once the plot area is laid out
function drawColorBar() {
  const r = this.renderer;
  const x = this.plotLeft + this.plotWidth + 18;
  const w = 14;
  r.rect(x, this.plotTop, w, this.plotHeight)
    .attr({ fill: { linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 }, stops: t.seqFields }, zIndex: 3 })
    .add();
  [[`${valueMax}%`, this.plotTop + 10], [`${Math.round(valueMax / 2)}%`, this.plotTop + this.plotHeight / 2 + 4], ["0%", this.plotTop + this.plotHeight + 2]]
    .forEach(([txt, y]) => {
      r.text(txt, x + w + 4, y).css({ color: t.inkSoft, fontSize: "14px" }).add();
    });
  r.text("Retention", x + w / 2, this.plotTop - 8)
    .attr({ align: "center", zIndex: 3 })
    .css({ color: t.inkSoft, fontSize: "14px" })
    .add();
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [90, 96, 80, 200],
    events: { load: drawColorBar }
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "heatmap-cohort-retention · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
  },
  subtitle: {
    text: `${best[COHORT]} leads all cohorts with ${best[RETENTION]}% ${PERIOD_WORD.toLowerCase()}-${best[PERIOD]} retention — average across cohorts: ${mean}%`,
    style: { color: t.inkSoft, fontSize: "14px" }
  },
  xAxis: {
    categories: periods.map((p) => `${PERIOD_WORD} ${p}`),
    lineWidth: 0,
    tickLength: 0,
    title: { text: PERIOD, margin: 14, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: {
      y: 22,
      style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400" },
      formatter() {
        return this.pos === 0 ? `<b>${this.value}</b>` : this.value;
      }
    }
  },
  yAxis: {
    reversed: true,
    min: 0,
    max: cohorts.length,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    lineWidth: 0,
    tickLength: 0,
    tickPositions: cohorts.map((_, i) => i + 0.5),
    title: { text: COHORT, offset: 170, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: {
      x: -10,
      style: { color: t.inkSoft, fontSize: "13px" },
      formatter() {
        const name = cohorts[Math.floor(this.value)];
        return `${name}  (n = ${fmt(sizeOf(name))})`;
      }
    }
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    formatter() {
      return `${this.series.name}, ${PERIOD_WORD} ${this.point.x}: ${this.point.custom.retention}% of ${fmt(this.point.custom.size)} users`;
    }
  },
  plotOptions: {
    series: { animation: false },
    column: {
      stacking: "normal",
      pointPadding: 0,
      groupPadding: 0,
      borderWidth: 2,
      borderColor: t.pageBg,
      borderRadius: 3,
      states: { hover: { brightness: 0, borderColor: t.ink }, inactive: { opacity: 1 } },
      dataLabels: {
        enabled: true,
        inside: true,
        verticalAlign: "middle",
        formatter() {
          return `${this.point.custom.retention}%`;
        },
        style: { fontSize: "14px", fontWeight: "700", textOutline: "none" }
      }
    }
  },
  series
});
