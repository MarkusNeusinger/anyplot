// anyplot.ai
// heatmap-missingness: Missing Data Matrix (Nullity Matrix)
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-23
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const light = t.theme === "light";
const PRESENT_COLOR = t.palette[0]; // Imprint position 1
const MISSING_COLOR = light ? "rgba(26,26,23,0.09)" : "rgba(240,239,232,0.10)";

// Columns: set these to your data's column names
const RECORD = "Record"; // role: record
const VARIABLES = [
  "Age",
  "Year of study",
  "Prior GPA",
  "Attendance (%)",
  "Math score",
  "Reading score",
  "Wellbeing survey",
  "Study hours / week",
  "Parental education",
  "Follow-up score",
]; // role: variable_

// Data: replace this block with your own records, one object per row (absent values as null)
let seed = 7;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const LEVELS = ["Secondary", "Vocational", "Bachelor", "Master", "Doctorate"];
const data = Array.from({ length: 200 }, (_, i) => {
  const lostSession = i >= 118 && i < 140; // one test session whose sheets were lost
  const keep = (share) => rand() >= share;
  const gpa = 2 + rand() * 2;
  return {
    [RECORD]: i + 1,
    [VARIABLES[0]]: 18 + Math.floor(rand() * 9),
    [VARIABLES[1]]: keep(0.03) ? 1 + Math.floor(rand() * 4) : null,
    [VARIABLES[2]]: keep(0.08) ? Math.round(gpa * 100) / 100 : null,
    [VARIABLES[3]]: keep(0.05) ? Math.round(70 + rand() * 30) : null,
    [VARIABLES[4]]: !lostSession && keep(0.04) ? Math.round(40 + gpa * 12 + rand() * 10) : null,
    [VARIABLES[5]]: !lostSession && keep(0.04) ? Math.round(45 + gpa * 10 + rand() * 12) : null,
    [VARIABLES[6]]: !lostSession && keep(0.1) ? 1 + Math.floor(rand() * 5) : null,
    [VARIABLES[7]]: keep(0.12) ? Math.floor(rand() * 25) : null, // 0 hours is a value, not a gap
    [VARIABLES[8]]: keep(0.22) ? LEVELS[Math.floor(rand() * LEVELS.length)] : null,
    [VARIABLES[9]]: keep(0.06 + (0.2 * i) / 200) ? Math.round(50 + rand() * 45) : null,
  };
});

// Plot: reads only data and the constants above
const isPresent = (v) => v != null && v !== "" && !(typeof v === "number" && Number.isNaN(v));
const n = VARIABLES.length;
const GAP = 0.14; // empty share of each column, so neighboring variables stay apart
const shares = VARIABLES.map((v) => data.filter((d) => isPresent(d[v])).length / data.length);
const counts = data.map((d) => VARIABLES.filter((v) => isPresent(d[v])).length);
const SPARK_LO = n + 0.3;
const SPARK_W = 1.4;
const fmtShare = (s) => (s === 1 ? "100%" : `${(Math.floor(s * 1000) / 10).toFixed(1)}%`);
const columnCenters = [...VARIABLES.map((_, j) => j + 0.5), SPARK_LO + SPARK_W / 2];
const recordStep = Math.max(1, Math.ceil(data.length / 10 / 5) * 5);

const axisLabel = { style: { color: t.inkSoft, fontSize: "14px" } };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    inverted: true,
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [24, 70, 20, 20],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "heatmap-missingness · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Invented student cohort survey: ${data.length} records × ${n} variables, in table order`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: {
    min: -0.5,
    max: data.length - 0.5,
    reversed: true,
    startOnTick: false,
    endOnTick: false,
    tickPositions: data.map((_, i) => i).filter((i) => i % recordStep === 0 || i === data.length - 1),
    lineWidth: 0,
    tickColor: t.inkSoft,
    tickLength: 6,
    gridLineWidth: 0,
    labels: { ...axisLabel, formatter() { return data[this.value]?.[RECORD] ?? ""; } },
    title: { text: `${RECORD} (table order)`, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: [
    {
      min: 0,
      max: SPARK_LO + SPARK_W,
      startOnTick: false,
      endOnTick: false,
      opposite: true,
      gridLineWidth: 0,
      tickPositions: columnCenters,
      tickLength: 0,
      title: { text: null },
      labels: {
        rotation: -30,
        style: { color: t.ink, fontSize: "15px", fontWeight: "500" },
        formatter() {
          const j = Math.floor(this.value);
          return j < n ? VARIABLES[j] : "Per record";
        },
      },
    },
    {
      linkedTo: 0,
      opposite: false,
      tickPositions: columnCenters,
      gridLineWidth: 0,
      tickLength: 0,
      title: {
        text: "Share of present values per variable",
        style: { color: t.inkSoft, fontSize: "16px" },
      },
      labels: {
        style: { color: t.ink, fontSize: "15px", fontWeight: "600" },
        formatter() {
          const j = Math.floor(this.value);
          return j < n ? fmtShare(shares[j]) : `${Math.min(...counts)}–${Math.max(...counts)} of ${n}`;
        },
      },
    },
  ],
  legend: {
    align: "right",
    verticalAlign: "top",
    layout: "horizontal",
    y: 40,
    itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "500" },
    itemHoverStyle: { color: t.ink },
    symbolRadius: 0,
    symbolHeight: 16,
    symbolWidth: 22,
  },
  tooltip: {
    formatter() {
      if (this.series.options.custom?.spark) return `${RECORD} ${data[this.x][RECORD]}: ${counts[this.x]} of ${n} present`;
      return `${RECORD} ${data[this.x][RECORD]} · <b>${this.series.options.custom.variable}</b>: ${this.series.name.toLowerCase()}`;
    },
  },
  plotOptions: {
    series: { animation: false, states: { inactive: { opacity: 1 } } },
    column: {
      grouping: false,
      pointPadding: 0,
      groupPadding: 0,
      pointRange: 1,
      borderWidth: 0,
      crisp: false,
    },
  },
  series: [
    // one floating column series per variable and state; linkedTo folds each state into one legend entry
    ...VARIABLES.map((v, j) => ({
      type: "column",
      id: j === 0 ? "missing" : undefined,
      linkedTo: j === 0 ? undefined : "missing",
      name: "Missing",
      legendIndex: 1,
      color: MISSING_COLOR,
      threshold: j + GAP / 2,
      custom: { variable: v },
      data: data.map((d, i) => ({ x: i, y: isPresent(d[v]) ? null : j + 1 - GAP / 2 })),
    })),
    ...VARIABLES.map((v, j) => ({
      type: "column",
      id: j === 0 ? "present" : undefined,
      linkedTo: j === 0 ? undefined : "present",
      name: "Present",
      legendIndex: 0,
      color: PRESENT_COLOR,
      // an outline in the cell's own opaque color closes the anti-aliasing seams between records
      borderWidth: 0.6,
      borderColor: PRESENT_COLOR,
      threshold: j + GAP / 2,
      custom: { variable: v },
      data: data.map((d, i) => ({ x: i, y: isPresent(d[v]) ? j + 1 - GAP / 2 : null })),
    })),
    {
      type: "area",
      name: "Variables present per record",
      showInLegend: false,
      custom: { spark: true },
      threshold: SPARK_LO,
      color: t.inkSoft,
      fillColor: Highcharts.color(PRESENT_COLOR).setOpacity(0.3).get(),
      lineWidth: 1.2,
      marker: { enabled: false },
      data: counts.map((c, i) => [i, SPARK_LO + (SPARK_W * c) / n]),
    },
  ],
});
