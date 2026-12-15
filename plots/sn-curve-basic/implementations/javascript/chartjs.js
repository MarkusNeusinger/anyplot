// anyplot.ai
// sn-curve-basic: S-N Curve (Wöhler Curve)
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants: material properties of the steel alloy (MPa) and where the endurance limit starts
const ULTIMATE_STRENGTH = 780;
const YIELD_STRENGTH = 620;
const ENDURANCE_LIMIT = 200;
const ENDURANCE_START = 1e6; // cycles beyond which the endurance limit applies

// Columns: set these to your data's column names
const CYCLES = "Cycles to Failure (N)"; // role: cycles
const STRESS = "Stress Amplitude (MPa)"; // role: stress

// Data: fatigue tests of a steel alloy, four coupon specimens per stress level,
// generated from Basquin's equation sigma_a = A * N^b plus scatter in log10(N)
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const basquinA = 950; // MPa, fatigue strength coefficient
  const basquinB = -0.11; // fatigue strength exponent
  const rows = [];
  [520, 480, 440, 400, 360, 320, 290, 260, 240, 220].forEach((stress) => {
    const meanLogN = Math.log10(stress / basquinA) / basquinB;
    for (let i = 0; i < 4; i++) {
      rows.push({ [CYCLES]: Math.pow(10, meanLogN + (rand() - 0.5) * 0.42), [STRESS]: stress });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const testPoints = data.map((d) => ({ x: d[CYCLES], y: d[STRESS] }));

// Power-law fit stress = A * N^b: least squares in log-log space
const logN = data.map((d) => Math.log10(d[CYCLES]));
const logS = data.map((d) => Math.log10(d[STRESS]));
const meanLogN = logN.reduce((a, b) => a + b, 0) / logN.length;
const meanLogS = logS.reduce((a, b) => a + b, 0) / logS.length;
const fitB =
  logN.reduce((sum, v, i) => sum + (v - meanLogN) * (logS[i] - meanLogS), 0) /
  logN.reduce((sum, v) => sum + (v - meanLogN) ** 2, 0);
const fitA = Math.pow(10, meanLogS - fitB * meanLogN);

// Axis limits: whole decades around the cycles, stress padded around the data and reference lines
const xMin = Math.pow(10, Math.floor(Math.min(...logN)));
const xMax = Math.pow(10, Math.ceil(Math.max(...logN)) + 1);
const yMin = Math.min(...data.map((d) => d[STRESS])) * 0.68;
const yMax = Math.max(ULTIMATE_STRENGTH, ...data.map((d) => d[STRESS])) * 1.09;

// The fit spans the tested cycle range, so it stays above the endurance limit
const fitLine = [Math.min(...data.map((d) => d[CYCLES])), Math.max(...data.map((d) => d[CYCLES]))].map((n) => ({ x: n, y: fitA * Math.pow(n, fitB) }));
const hLine = (y, x0 = xMin) => [
  { x: x0, y },
  { x: xMax, y },
];
const superscript = (n) =>
  String(n)
    .split("")
    .map((c) => "⁰¹²³⁴⁵⁶⁷⁸⁹"[c] ?? c)
    .join("");

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Test specimens",
        data: testPoints,
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 1,
        pointRadius: 6,
        pointHoverRadius: 6,
        showLine: false,
        order: 1,
      },
      {
        label: "Basquin fit",
        data: fitLine,
        type: "line",
        pointStyle: "line",
        borderColor: t.palette[1],
        backgroundColor: t.palette[1],
        borderWidth: 3,
        pointRadius: 0,
        tension: 0,
        order: 2,
      },
      {
        label: `Ultimate strength (${ULTIMATE_STRENGTH} MPa)`,
        data: hLine(ULTIMATE_STRENGTH),
        type: "line",
        pointStyle: "line",
        borderColor: t.palette[2],
        backgroundColor: t.palette[2],
        borderWidth: 2,
        borderDash: [12, 4, 2, 4],
        pointRadius: 0,
        tension: 0,
        order: 3,
      },
      {
        label: `Yield strength (${YIELD_STRENGTH} MPa)`,
        data: hLine(YIELD_STRENGTH),
        type: "line",
        pointStyle: "line",
        borderColor: t.palette[3],
        backgroundColor: t.palette[3],
        borderWidth: 2,
        borderDash: [10, 6],
        pointRadius: 0,
        tension: 0,
        order: 4,
      },
      {
        label: `Endurance limit (${ENDURANCE_LIMIT} MPa)`,
        data: hLine(ENDURANCE_LIMIT, ENDURANCE_START),
        type: "line",
        pointStyle: "line",
        borderColor: t.palette[5],
        backgroundColor: t.palette[5],
        borderWidth: 2,
        borderDash: [3, 5],
        pointRadius: 0,
        tension: 0,
        order: 5,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "sn-curve-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: { color: t.inkSoft, font: { size: 14 }, boxWidth: 24, usePointStyle: true },
      },
    },
    scales: {
      x: {
        type: "logarithmic",
        min: xMin,
        max: xMax,
        title: { display: true, text: CYCLES, color: t.ink, font: { size: 16 } },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => {
            const log10 = Math.log10(value);
            return Number.isInteger(log10) ? `10${superscript(log10)}` : null;
          },
        },
        grid: { color: t.grid },
      },
      y: {
        type: "logarithmic",
        min: yMin,
        max: yMax,
        title: { display: true, text: STRESS, color: t.ink, font: { size: 16 } },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => {
            const lead = value / Math.pow(10, Math.floor(Math.log10(value)));
            return Math.abs(lead - Math.round(lead)) < 1e-9 && lead < 9 ? value : null;
          },
        },
        grid: { color: t.grid },
      },
    },
  },
});
