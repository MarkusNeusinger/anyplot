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
  { [PARTY]: "Harbor Union", [SEATS]: 38 },
  { [PARTY]: "Willow Assembly", [SEATS]: 52 },
  { [PARTY]: "Granite League", [SEATS]: 24 },
  { [PARTY]: "Meadow Front", [SEATS]: 18 },
  { [PARTY]: "Cedar Alliance", [SEATS]: 46 },
  { [PARTY]: "Quarry Circle", [SEATS]: 22 },
];

// Plot: reads only data and the constants above
const totalSeats = data.reduce((sum, d) => sum + d[SEATS], 0);

// Seats sit on concentric arcs; an arc's capacity scales with its radius so the
// spacing stays even. Seats are ordered by angle (left = pi, right = 0) so each
// party forms one contiguous block in data order.
const numRows = Math.max(3, Math.round(Math.sqrt(totalSeats) / 2.4));
const rMin = 0.38;
const rMax = 1.0;
const rowRadii = Array.from({ length: numRows }, (_, i) => rMin + (i * (rMax - rMin)) / (numRows - 1));
const capacitySum = rowRadii.reduce((sum, r) => sum + r, 0);

// Largest-remainder apportionment of the seats over the arcs.
const exactRowSeats = rowRadii.map((radius) => (totalSeats * radius) / capacitySum);
const seatsPerRow = exactRowSeats.map(Math.floor);
const remainder = totalSeats - seatsPerRow.reduce((sum, n) => sum + n, 0);
const byRemainder = exactRowSeats
  .map((exact, i) => ({ i, frac: exact - Math.floor(exact) }))
  .sort((a, b) => b.frac - a.frac);
for (let k = 0; k < remainder; k++) seatsPerRow[byRemainder[k].i] += 1;

const seatPositions = [];
rowRadii.forEach((radius, i) => {
  for (let j = 0; j < seatsPerRow[i]; j++) {
    const angle = Math.PI - ((j + 0.5) / seatsPerRow[i]) * Math.PI;
    seatPositions.push({ x: radius * Math.cos(angle), y: radius * Math.sin(angle), angle });
  }
});
seatPositions.sort((a, b) => b.angle - a.angle);

// The majority seat is the one at position floor(total / 2) + 1 in that order.
const majoritySeatCount = Math.floor(totalSeats / 2) + 1;
const majorityAngle = seatPositions[majoritySeatCount - 1].angle;

const seatRadius = Math.max(3, Math.round(9 * Math.sqrt(200 / totalSeats)));
let cursor = 0;
const datasets = data.map((d, i) => {
  const points = seatPositions.slice(cursor, cursor + d[SEATS]).map(({ x, y }) => ({ x, y }));
  cursor += d[SEATS];
  return {
    label: `${d[PARTY]} (${d[SEATS]})`,
    data: points,
    backgroundColor: t.palette[i % t.palette.length],
    pointBorderColor: t.pageBg,
    pointBorderWidth: 1.5,
    pointRadius: seatRadius,
    pointHoverRadius: seatRadius,
  };
});

// Chart.js has no reference line for scatter data, so a small plugin draws the
// dashed majority line outward from the chamber, with its label above the tip.
const majorityLinePlugin = {
  id: "majorityLine",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const rInner = rMin - 0.06;
    const rOuter = rMax + 0.08;
    const x1 = scales.x.getPixelForValue(rInner * Math.cos(majorityAngle));
    const y1 = scales.y.getPixelForValue(rInner * Math.sin(majorityAngle));
    const x2 = scales.x.getPixelForValue(rOuter * Math.cos(majorityAngle));
    const y2 = scales.y.getPixelForValue(rOuter * Math.sin(majorityAngle));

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
    ctx.font = "600 15px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    ctx.fillText(`Majority: ${majoritySeatCount} seats`, x2, y2 - 6);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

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
        padding: { bottom: 20 },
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
      x: { display: false, min: -1.12, max: 1.12 },
      y: { display: false, min: -0.02, max: 1.2 },
    },
  },
});
