// anyplot.ai
// heatmap-missingness: Missing Data Matrix (Nullity Matrix)
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-23
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const PRESENT_COLOR = t.palette[0]; // Imprint brand green: a value exists
const MISSING_COLOR = t.amber; // amber warning anchor: the cell is empty

// Columns: set these to your data's column names
const RECORD = "Shipment record"; // role: record
const VARIABLES = [
  "Origin depot",
  "Destination",
  "Weight (kg)",
  "Pallets",
  "Distance (km)",
  "Pickup scan",
  "Delivery scan",
  "Fuel used (L)",
  "Reefer temp (°C)",
  "Avg speed (km/h)",
  "Driver rating",
]; // role: variable_

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20261223;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const depots = ["Rotterdam Hub", "Duisburg Cross-dock", "Lyon Rail Yard", "Milan Depot"];
  const cities = ["Antwerp", "Hamburg", "Basel", "Munich", "Turin", "Ghent", "Leipzig", "Graz"];
  const telematicsOutage = [121, 144]; // a tracker firmware fault: no fuel, temperature or speed feed
  const rows = [];
  for (let r = 1; r <= 200; r++) {
    const pickup = Date.UTC(2026, 10, 2, 6) + r * 3 * 3600 * 1000 + Math.floor(rand() * 90) * 60000;
    const distance = Math.round(120 + rand() * 780);
    const outage = r >= telematicsOutage[0] && r <= telematicsOutage[1];
    const gap = (p) => rand() < p;
    rows.push({
      [RECORD]: r,
      [VARIABLES[0]]: depots[Math.floor(rand() * depots.length)],
      [VARIABLES[1]]: gap(0.02) ? null : cities[Math.floor(rand() * cities.length)],
      [VARIABLES[2]]: gap(0.04) ? null : Math.round(800 + rand() * 17000),
      [VARIABLES[3]]: gap(0.03) ? null : Math.floor(rand() * 26),
      [VARIABLES[4]]: gap(0.015) ? null : distance,
      [VARIABLES[5]]: gap(0.025) ? null : new Date(pickup).toISOString(),
      [VARIABLES[6]]: gap(0.08) ? null : new Date(pickup + (distance / 62) * 3600 * 1000).toISOString(),
      [VARIABLES[7]]: outage || gap(0.03) ? null : Math.round(distance * (0.28 + rand() * 0.08)),
      [VARIABLES[8]]: outage || gap(0.05) ? null : Math.round((2 + rand() * 4) * 10) / 10,
      [VARIABLES[9]]: outage || gap(0.02) ? null : Math.round(58 + rand() * 22),
      [VARIABLES[10]]: gap(0.22) ? null : 1 + Math.floor(rand() * 5),
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const isPresent = (v) => v != null && v !== "";
const nRows = data.length;
const presentRuns = [];
const missingRuns = [];
const shares = VARIABLES.map((variable) => {
  let start = 0;
  for (let i = 1; i <= nRows; i++) {
    const state = isPresent(data[start][variable]);
    if (i === nRows || isPresent(data[i][variable]) !== state) {
      const run = { x: variable, y: [start + 0.5, i + 0.5], first: start, last: i - 1 };
      (state ? presentRuns : missingRuns).push(run);
      start = i;
    }
  }
  return data.filter((d) => isPresent(d[variable])).length / nRows;
});
const shareLabels = shares.map((s) => `${(s * 100).toFixed(1)} %`);
const recordAt = (pos) => data[Math.round(pos) - 1]?.[RECORD];
const tickStep = Math.max(1, Math.ceil(nRows / 10 / 10) * 10);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const runDataset = (label, runs, color) => ({
  label,
  data: runs,
  backgroundColor: color,
  borderWidth: 0,
  borderSkipped: false,
  grouped: false,
  categoryPercentage: 0.86,
  barPercentage: 1,
});

new Chart(canvas, {
  type: "bar",
  data: {
    labels: VARIABLES,
    datasets: [runDataset("Present", presentRuns, PRESENT_COLOR), runDataset("Missing", missingRuns, MISSING_COLOR)],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 16, right: 24, top: 8, bottom: 8 } },
    plugins: {
      title: {
        display: true,
        text: "Shipment Log · heatmap-missingness · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 21, weight: "600" },
        padding: { top: 6, bottom: 10 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 22, boxHeight: 16, padding: 18 },
      },
      tooltip: {
        callbacks: {
          title: (items) => items[0].raw.x,
          label: (item) => {
            const run = item.raw;
            const span = run.last - run.first + 1;
            return `${item.dataset.label}: ${RECORD.toLowerCase()} ${data[run.first][RECORD]}–${data[run.last][RECORD]} (${span})`;
          },
        },
      },
    },
    scales: {
      x: {
        type: "category",
        position: "bottom",
        grid: { display: false },
        border: { display: false },
        ticks: { color: t.ink, font: { size: 14 }, maxRotation: 35, minRotation: 35, autoSkip: false },
        title: { display: true, text: "Variable", color: t.ink, font: { size: 16 } },
      },
      share: {
        type: "category",
        position: "top",
        labels: shareLabels,
        grid: { display: false },
        border: { display: false },
        ticks: { color: t.inkSoft, font: { size: 14, weight: "600" }, autoSkip: false },
        title: { display: true, text: "Present values per variable", color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        reverse: true,
        min: 0.5,
        max: nRows + 0.5,
        grid: { display: false },
        border: { display: false },
        afterBuildTicks: (axis) => {
          axis.ticks = [{ value: 1 }];
          for (let v = tickStep; v <= nRows; v += tickStep) axis.ticks.push({ value: v });
        },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => recordAt(v) },
        title: { display: true, text: `${RECORD} (table order)`, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
