// anyplot.ai
// mosaic-categorical: Mosaic Plot for Categorical Association Analysis
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: category_1
const RATING = "Performance rating"; // role: category_2
const COUNT = "Employees"; // role: frequency

// Data: performance rating counts by department (contingency table, one row per cell)
const data = [
  { [DEPARTMENT]: "Engineering", [RATING]: "Exceeds", [COUNT]: 42 },
  { [DEPARTMENT]: "Engineering", [RATING]: "Meets", [COUNT]: 58 },
  { [DEPARTMENT]: "Engineering", [RATING]: "Below", [COUNT]: 10 },
  { [DEPARTMENT]: "Sales", [RATING]: "Exceeds", [COUNT]: 35 },
  { [DEPARTMENT]: "Sales", [RATING]: "Meets", [COUNT]: 70 },
  { [DEPARTMENT]: "Sales", [RATING]: "Below", [COUNT]: 25 },
  { [DEPARTMENT]: "Marketing", [RATING]: "Exceeds", [COUNT]: 20 },
  { [DEPARTMENT]: "Marketing", [RATING]: "Meets", [COUNT]: 45 },
  { [DEPARTMENT]: "Marketing", [RATING]: "Below", [COUNT]: 15 },
  { [DEPARTMENT]: "Support", [RATING]: "Exceeds", [COUNT]: 15 },
  { [DEPARTMENT]: "Support", [RATING]: "Meets", [COUNT]: 38 },
  { [DEPARTMENT]: "Support", [RATING]: "Below", [COUNT]: 12 },
];

// Plot: each cell is a stacked area segment over its column's x-extent, so the
// column widths (headcount, in axis units) and the stacked heights (share) are
// carried by real Highcharts series.
const departments = [...new Set(data.map((d) => d[DEPARTMENT]))];
const ratings = [...new Set(data.map((d) => d[RATING]))];
const cell = (dept, rating) => data.find((d) => d[DEPARTMENT] === dept && d[RATING] === rating)?.[COUNT] ?? 0;
const colTotals = departments.map((dept) => ratings.reduce((sum, r) => sum + cell(dept, r), 0));
const grandTotal = colTotals.reduce((a, b) => a + b, 0);

// Column extents in headcount units, with a fixed gap between neighbouring columns.
const colGap = grandTotal * 0.012;
const colStart = [];
let cursor = 0;
colTotals.forEach((ct) => {
  colStart.push(cursor);
  cursor += ct + colGap;
});
const colEnd = colStart.map((s, i) => s + colTotals[i]);
const colCenters = colStart.map((s, i) => (s + colEnd[i]) / 2);
const axisMax = colEnd[colEnd.length - 1];

// Percent share of a cell, and its bottom edge (stacks grow from the last series up).
const share = (i, j) => (cell(departments[i], ratings[j]) / colTotals[i]) * 100;
const cellBottom = (i, j) => ratings.reduce((sum, _, k) => (k > j ? sum + share(i, k) : sum), 0);

// Standout cell: department with the highest share of the last rating level.
const belowIdx = ratings.length - 1;
const standoutIdx = departments.reduce((best, _, i) => (share(i, belowIdx) > share(best, belowIdx) ? i : best), 0);

const textOn = (hex) => {
  const [r, g, b] = [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
  return (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.6 ? "#1A1A17" : "#FFFFFF";
};

// Area series: one per rating, two points per column edge, a null point opens each gap.
const areaSeries = ratings.map((rating, j) => ({
  type: "area",
  name: rating,
  color: t.palette[j],
  fillOpacity: 1,
  lineWidth: 3,
  lineColor: t.pageBg,
  marker: { enabled: false },
  data: departments.flatMap((dept, i) => {
    const v = cell(dept, rating);
    const pts = [
      [colStart[i], v],
      [colEnd[i], v],
    ];
    return i < departments.length - 1 ? [...pts, [colEnd[i] + colGap * 0.01, null], [colStart[i + 1] - colGap * 0.01, null]] : pts;
  }),
}));

// Count labels at the cell centres, hidden for cells too small to hold one.
const labelSeries = {
  type: "scatter",
  name: "Counts",
  showInLegend: false,
  enableMouseTracking: false,
  marker: { enabled: false },
  dataLabels: { enabled: true, allowOverlap: true, style: { fontSize: "14px", fontWeight: "600", textOutline: "none" } },
  data: departments.flatMap((dept, i) =>
    ratings.flatMap((rating, j) =>
      share(i, j) >= 8 && colTotals[i] / grandTotal >= 0.1
        ? [
            {
              x: colCenters[i],
              y: cellBottom(i, j) + share(i, j) / 2,
              name: String(cell(dept, rating)),
              dataLabels: { format: String(cell(dept, rating)), style: { color: textOn(t.palette[j]) } },
            },
          ]
        : [],
    ),
  ),
};

// Amber outline around the standout cell.
const x0 = colStart[standoutIdx];
const x1 = colEnd[standoutIdx];
const y0 = cellBottom(standoutIdx, belowIdx);
const y1 = y0 + share(standoutIdx, belowIdx);
const outlineSeries = {
  type: "line",
  name: "Highest share",
  showInLegend: false,
  enableMouseTracking: false,
  color: t.amber,
  lineWidth: 4,
  zIndex: 5,
  marker: { enabled: false },
  stacking: undefined,
  data: [
    [x0, y0],
    [x1, y0],
    [x1, y1],
    [x0, y1],
    [x0, y0],
  ],
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "mosaic-categorical · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${departments[standoutIdx]} has the highest '${ratings[belowIdx]}' share, at ${Math.round(share(standoutIdx, belowIdx))}%`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "linear",
    min: 0,
    max: axisMax,
    tickPositions: colCenters,
    startOnTick: false,
    endOnTick: false,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: {
      formatter() {
        return departments[colCenters.indexOf(this.value)] ?? "";
      },
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    title: {
      text: `${DEPARTMENT}  ·  column width ∝ headcount`,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
  },
  yAxis: {
    type: "linear",
    min: 0,
    max: 100,
    tickPositions: [0, 25, 50, 75, 100],
    startOnTick: false,
    endOnTick: false,
    lineWidth: 0,
    gridLineColor: t.grid,
    labels: {
      formatter() {
        return `${this.value}%`;
      },
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    title: { text: `${RATING} share within ${DEPARTMENT.toLowerCase()}`, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  legend: {
    enabled: true,
    align: "right",
    verticalAlign: "middle",
    layout: "vertical",
    title: { text: RATING, style: { color: t.inkSoft, fontSize: "14px", fontWeight: "600" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolRadius: 2,
  },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false, enableMouseTracking: false }, area: { stacking: "percent" } },
  series: [...areaSeries, labelSeries, outlineSeries],
});
