// anyplot.ai
// parliament-basic: Parliament Seat Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PARTY = "Party"; // role: party
const SEATS = "Seats"; // role: seats

// Data: replace this block with your own records, one object per row
const data = [
  { [PARTY]: "Coastal Alliance", [SEATS]: 58 },
  { [PARTY]: "Meadow Union", [SEATS]: 46 },
  { [PARTY]: "Harbor Circle", [SEATS]: 38 },
  { [PARTY]: "Quarry Forum", [SEATS]: 30 },
  { [PARTY]: "Lantern Guild", [SEATS]: 18 },
  { [PARTY]: "Unity Bloc", [SEATS]: 10 },
];

// Plot: reads only data and the constants above
const totalSeats = data.reduce((sum, d) => sum + d[SEATS], 0);
const majoritySeats = Math.floor(totalSeats / 2) + 1;

// --- Hemicycle seat layout ---------------------------------------------------
// Concentric arcs (rows) grow outward from an inner radius; each row's seat
// capacity scales with its arc length. Capacities are rescaled (largest
// remainder method) to sum to exactly `totalSeats`, then every seat position
// is sorted by angle left-to-right so parties form the classic contiguous
// wedges of a parliament diagram.
const INNER_RADIUS = 140;
const ROW_GAP = 34;
const SEAT_SPACING = 34;

const rawCapacities = [];
let rowRadius = INNER_RADIUS;
while (rawCapacities.reduce((a, b) => a + b, 0) < totalSeats) {
  rawCapacities.push(Math.max(1, Math.floor((Math.PI * rowRadius) / SEAT_SPACING)));
  rowRadius += ROW_GAP;
}
const capacitySum = rawCapacities.reduce((a, b) => a + b, 0);
const scaledCapacities = rawCapacities.map((c) => (c / capacitySum) * totalSeats);
const rowSeatCounts = scaledCapacities.map(Math.floor);
const remainder = totalSeats - rowSeatCounts.reduce((a, b) => a + b, 0);
const byFraction = scaledCapacities
  .map((value, i) => ({ i, frac: value - Math.floor(value) }))
  .sort((a, b) => b.frac - a.frac);
for (let k = 0; k < remainder; k++) rowSeatCounts[byFraction[k].i] += 1;

const seatPoints = [];
let maxRadius = INNER_RADIUS;
rowSeatCounts.forEach((count, row) => {
  const radius = INNER_RADIUS + row * ROW_GAP;
  maxRadius = Math.max(maxRadius, radius);
  for (let j = 0; j < count; j++) {
    const angle = Math.PI - (Math.PI * (j + 0.5)) / count;
    seatPoints.push({ angle, x: radius * Math.cos(angle), y: radius * Math.sin(angle) });
  }
});
seatPoints.sort((a, b) => b.angle - a.angle); // left (180°) -> right (0°)

// Majority-threshold angle: the boundary between the last seat outside a
// majority coalition (built left-to-right) and the first seat that would
// tip it over 50%+1, used to draw a radial guide in the gaps around the seats.
const majorityAngle =
  (seatPoints[majoritySeats - 2].angle + seatPoints[majoritySeats - 1].angle) / 2;

let cursor = 0;
const series = data.map((d, i) => {
  const points = seatPoints.slice(cursor, cursor + d[SEATS]).map((p) => ({ x: p.x, y: p.y }));
  cursor += d[SEATS];
  return { name: `${d[PARTY]} (${d[SEATS]})`, color: t.palette[i], data: points };
});

// Majority guide: a dashed line in the hole inside the inner arc and another
// beyond the outer arc, so it never touches a seat; the label sits at its tip.
const ux = Math.cos(majorityAngle);
const uy = Math.sin(majorityAngle);
const at = (r) => ({ x: r * ux, y: r * uy });
const tip = { ...at(maxRadius + 2.2 * ROW_GAP), dataLabels: {
  enabled: true,
  format: `Majority (${majoritySeats})`,
  verticalAlign: "bottom",
  y: -4,
  allowOverlap: true,
  crop: false,
  overflow: "allow",
  style: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal", textOutline: "none" },
} };
series.push({
  type: "line",
  name: "Majority",
  color: t.inkSoft,
  dashStyle: "Dash",
  lineWidth: 1.5,
  marker: { enabled: false },
  showInLegend: false,
  enableMouseTracking: false,
  data: [at(INNER_RADIUS * 0.2), at(INNER_RADIUS - 1.5 * ROW_GAP), null, at(maxRadius + 1.0 * ROW_GAP), tip],
});

// --- Chart -------------------------------------------------------------------
// Fixed margins make the plot area's pixel size known, so both axes get the
// same units-per-pixel and the arcs stay true semicircles.
const { width: chartW, height: chartH } = window.ANYPLOT_SIZE;
const margin = { top: 70, right: 40, bottom: 90, left: 40 };
const plotW = chartW - margin.left - margin.right;
const plotH = chartH - margin.top - margin.bottom;
const labelRoom = 3.4 * ROW_GAP; // units above the outer arc for guide and label
const pxPerUnit = Math.min(plotW / (2 * (maxRadius + ROW_GAP)), plotH / (maxRadius + ROW_GAP + labelRoom));
const xHalf = plotW / (2 * pxPerUnit);
const yMin = -ROW_GAP / 2;
const seatRadiusPx = 0.4 * ROW_GAP * pxPerUnit;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: margin.top,
    marginRight: margin.right,
    marginBottom: margin.bottom,
    marginLeft: margin.left,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "parliament-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: { min: -xHalf, max: xHalf, startOnTick: false, endOnTick: false, visible: false },
  yAxis: {
    min: yMin,
    max: yMin + plotH / pxPerUnit,
    startOnTick: false,
    endOnTick: false,
    title: { text: null },
    visible: false,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolRadius: 6,
  },
  tooltip: {
    headerFormat: "",
    pointFormatter: function () {
      return `<span style="color:${this.series.color}">●</span> ${this.series.name}`;
    },
  },
  plotOptions: {
    series: {
      animation: false,
      marker: { symbol: "circle", radius: seatRadiusPx, lineWidth: 0 },
      states: { hover: { enabled: false } },
    },
  },
  series,
});
