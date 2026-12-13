// anyplot.ai
// parliament-basic: Parliament Seat Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const PARTY = "Division";  // role: party
const SEATS = "Seats";  // role: seats

// Data: Faculty Senate composition by academic division. A semicircular seat
// chart reads the same for a legislature or a university senate; this uses
// the non-political application from the spec.
const data = [
  { [PARTY]: "Sciences", [SEATS]: 34 },
  { [PARTY]: "Engineering", [SEATS]: 26 },
  { [PARTY]: "Business", [SEATS]: 24 },
  { [PARTY]: "Social Sciences", [SEATS]: 30 },
  { [PARTY]: "Humanities", [SEATS]: 22 },
  { [PARTY]: "Health Sciences", [SEATS]: 44 },
];

// Plot: reads only data and the constants above
const totalSeats = data.reduce((sum, d) => sum + d[SEATS], 0);

// --- Seat layout: concentric arcs, equal-density row algorithm --------------
const outerRadius = 100;
const innerRadius = 40;
const numRows = Math.min(12, Math.max(4, Math.round(Math.sqrt(totalSeats) / 2)));
const rowSpacing = (outerRadius - innerRadius) / (numRows - 1);

// Row weight is proportional to arc length (∝ radius) at fixed 180° span, so
// seats-per-row scales with radius and dot spacing stays roughly constant.
const rowRadii = Array.from({ length: numRows }, (_, i) => innerRadius + i * rowSpacing);
const weightSum = rowRadii.reduce((sum, r) => sum + r, 0);
const seatsPerRow = rowRadii.map((r) => Math.round((totalSeats * r) / weightSum));
seatsPerRow[seatsPerRow.length - 1] += totalSeats - seatsPerRow.reduce((sum, n) => sum + n, 0);

const seatPositions = [];
rowRadii.forEach((radius, rowIndex) => {
  const count = seatsPerRow[rowIndex];
  for (let j = 0; j < count; j += 1) {
    const angleDeg = count === 1 ? 90 : 180 - (j * 180) / (count - 1);
    const angleRad = (angleDeg * Math.PI) / 180;
    seatPositions.push({
      x: radius * Math.cos(angleRad),
      y: radius * Math.sin(angleRad),
      angle: angleDeg,
    });
  }
});
// Left-to-right fill: sort by angle (180°=left … 0°=right), then hand out
// contiguous blocks to each division in list order.
seatPositions.sort((a, b) => b.angle - a.angle);

let cursor = 0;
const seriesData = data.map((division, i) => {
  const block = seatPositions.slice(cursor, cursor + division[SEATS]);
  cursor += division[SEATS];
  return {
    name: division[PARTY],
    type: "scatter",
    data: block.map((p) => [p.x, p.y]),
    itemStyle: { color: t.palette[i], opacity: 1, borderColor: t.pageBg, borderWidth: 1 },
  };
});

// --- Coordinate system: preserve 1:1 aspect so seats stay circular ----------
const dotDiameter = rowSpacing * 0.8;
const pad = dotDiameter / 2;
const tickLength = rowSpacing * 1.6;
const labelRoom = rowSpacing * 1.4;
const xRange = 2 * (outerRadius + pad);
const yRange = outerRadius + 2 * pad + tickLength + labelRoom;

// --- Majority threshold marker (spec's optional 50%+1 highlight) -----------
// A short dashed radial tick just outside the outer arc, at the seat that tips the chamber into a
// majority, using ECharts' coord-pair markLine (not a plain scatter point).
const majoritySeats = Math.floor(totalSeats / 2) + 1;
const thresholdSeat = seatPositions[majoritySeats - 1];
const thresholdAngleRad = (thresholdSeat.angle * Math.PI) / 180;
const thresholdStartRadius = outerRadius + 1.5 * pad;
const thresholdEndRadius = thresholdStartRadius + tickLength;
const thresholdStart = {
  x: thresholdStartRadius * Math.cos(thresholdAngleRad),
  y: thresholdStartRadius * Math.sin(thresholdAngleRad),
};
const thresholdEnd = {
  x: thresholdEndRadius * Math.cos(thresholdAngleRad),
  y: thresholdEndRadius * Math.sin(thresholdAngleRad),
};
const majorityMarkerSeries = {
  type: "scatter",
  data: [],
  silent: true,
  tooltip: { show: false },
  markLine: {
    silent: true,
    symbol: "none",
    lineStyle: { color: t.inkSoft, type: "dashed", width: 2 },
    label: {
      show: true,
      formatter: () => `Majority · ${majoritySeats}`,
      color: t.inkSoft,
      fontSize: 14,
      position: "end",
    },
    data: [[{ coord: [thresholdStart.x, thresholdStart.y] }, { coord: [thresholdEnd.x, thresholdEnd.y] }]],
  },
};

const topReserved = 70;
const bottomReserved = 110;
const sideReserved = 80;
const availableW = size.width - 2 * sideReserved;
const availableH = size.height - topReserved - bottomReserved;
const scale = Math.min(availableW / xRange, availableH / yRange);
const gridWidth = scale * xRange;
const gridHeight = scale * yRange;
const gridLeft = sideReserved + (availableW - gridWidth) / 2;
const gridTop = topReserved + (availableH - gridHeight) / 2;

// --- Title (length-scaled per anyplot title-fontsize rule) ------------------
const titleText = "Faculty Senate Composition · parliament-basic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / titleText.length));

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: titleText,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  legend: {
    bottom: 24,
    left: "center",
    itemWidth: 16,
    itemHeight: 16,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    itemGap: 20,
    formatter: (name) => {
      const division = data.find((d) => d[PARTY] === name);
      return division ? `${name} (${division[SEATS]})` : name;
    },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (params) => {
      const division = data.find((d) => d[PARTY] === params.seriesName);
      if (!division) return "";
      const pct = ((division[SEATS] / totalSeats) * 100).toFixed(1);
      return `<strong>${division[PARTY]}</strong><br/>${division[SEATS]} seats (${pct}%)`;
    },
  },
  grid: { left: gridLeft, top: gridTop, width: gridWidth, height: gridHeight },
  xAxis: {
    type: "value",
    min: -(outerRadius + pad),
    max: outerRadius + pad,
    show: false,
  },
  yAxis: {
    type: "value",
    min: -pad,
    max: outerRadius + 2 * pad + tickLength + labelRoom,
    show: false,
  },
  series: [
    ...seriesData.map((s) => ({
      ...s,
      symbolSize: dotDiameter * scale,
    })),
    majorityMarkerSeries,
  ],
});
