// anyplot.ai
// parliament-basic: Parliament Seat Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PARTY = "Party";  // role: party
const SEATS = "Seats";  // role: seats

// Data: replace this block with your own records, one object per row
const data = [
  { [PARTY]: "Harbor Guild", [SEATS]: 38 },
  { [PARTY]: "Cedar Union", [SEATS]: 52 },
  { [PARTY]: "Willow Forum", [SEATS]: 24 },
  { [PARTY]: "Quarry League", [SEATS]: 18 },
  { [PARTY]: "Lantern Circle", [SEATS]: 46 },
  { [PARTY]: "Anvil Council", [SEATS]: 22 },
];

// Plot
const parties = data.filter((d) => d[SEATS] != null && d[SEATS] > 0);
const totalSeats = parties.reduce((sum, d) => sum + d[SEATS], 0);

// --- Semicircular seat layout ------------------------------------------------
// Seats sit on concentric arcs; each arc's seat capacity scales with its
// radius (longer arc = more room), so dot spacing stays roughly even across
// rows. Seats are then globally ordered by angle (left = pi, right = 0) so
// each party forms a contiguous wedge from the outer edge to the center.
const numRows = 6;
const rMin = 0.38;
const rMax = 1.0;
const rowRadii = Array.from({ length: numRows }, (_, i) => rMin + (i * (rMax - rMin)) / (numRows - 1));
const capacitySum = rowRadii.reduce((sum, r) => sum + r, 0);

// Largest-remainder apportionment: floor each row's exact share, then hand the
// leftover seats to the rows with the biggest fractional remainder. This keeps
// per-seat arc spacing far more even across rows than dumping all rounding
// slack into the last row (which visibly starved the innermost arc).
const exactRowSeats = rowRadii.map((radius) => (totalSeats * radius) / capacitySum);
const seatsPerRow = exactRowSeats.map(Math.floor);
let remainder = totalSeats - seatsPerRow.reduce((sum, n) => sum + n, 0);
const byRemainder = exactRowSeats
  .map((exact, i) => ({ i, frac: exact - Math.floor(exact) }))
  .sort((a, b) => b.frac - a.frac);
for (let k = 0; k < remainder; k++) seatsPerRow[byRemainder[k].i] += 1;

const seatPositions = [];
rowRadii.forEach((radius, i) => {
  const rowSeats = seatsPerRow[i];
  for (let j = 0; j < rowSeats; j++) {
    const angle = Math.PI - ((j + 0.5) / rowSeats) * Math.PI;
    seatPositions.push({ x: radius * Math.cos(angle), y: radius * Math.sin(angle), angle });
  }
});
seatPositions.sort((a, b) => b.angle - a.angle);

// --- Majority threshold --------------------------------------------------------
// The majority is more than half of all seats. Seats are ordered left to right,
// so the threshold sits between the last seat of the majority and the next one.
const majoritySeatCount = Math.floor(totalSeats / 2) + 1;
const majorityAngle =
  (seatPositions[majoritySeatCount - 1].angle + seatPositions[Math.min(majoritySeatCount, totalSeats - 1)].angle) / 2;

let cursor = 0;
const datasets = parties.map((party, i) => {
  const points = seatPositions.slice(cursor, cursor + party[SEATS]).map(({ x, y }) => ({ x, y }));
  cursor += party[SEATS];
  return {
    label: `${party[PARTY]} (${party[SEATS]})`,
    data: points,
    backgroundColor: t.palette[i % t.palette.length],
    pointBorderColor: t.pageBg,
    pointBorderWidth: 1.5,
    pointRadius: 9,
    pointHoverRadius: 9,
  };
});

// Chart.js has no reference line for scatter data, so a small plugin draws a
// short dashed tick outside the outer arc at the threshold, with its label.
const majorityLinePlugin = {
  id: "majorityLine",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const rFrom = rMax + 0.03;
    const rTo = rMax + 0.055;
    const px = (r) => [scales.x.getPixelForValue(r * Math.cos(majorityAngle)), scales.y.getPixelForValue(r * Math.sin(majorityAngle))];
    const [x1, y1] = px(rFrom);
    const [x2, y2] = px(rTo);

    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 2;
    ctx.setLineDash([6, 5]);
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();

    ctx.setLineDash([]);
    ctx.fillStyle = t.ink;
    ctx.font = "600 14px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    ctx.fillText(`Majority: ${majoritySeatCount} seats`, x2, y2 - 4);
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [majorityLinePlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, bottom: 10, left: 20, right: 20 } },
    plugins: {
      title: {
        display: true,
        text: "parliament-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 52 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          usePointStyle: true,
          pointStyle: "circle",
          padding: 16,
        },
      },
      tooltip: {
        callbacks: {
          title: () => "",
          label: (ctx) => ctx.dataset.label,
        },
      },
    },
    scales: {
      x: { display: false, min: -1.08, max: 1.08 },
      y: { display: false, min: -0.02, max: 1.02 },
    },
  },
});
