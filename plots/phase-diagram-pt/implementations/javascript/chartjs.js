// anyplot.ai
// phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

// Columns: set these to your data's column names
const TEMPERATURE = "Temperature (K)";  // role: temperature
const PRESSURE = "Pressure (atm)";  // role: pressure
const BOUNDARY = "Phase boundary";  // role: phase_boundary

// Data: CO2 boundary curves, one record per point (pressures in atm, temperatures in K)
const R = 8.314;
const T_tp = 216.55, P_tp = 5.11;   // triple point (5.18 bar = 5.11 atm)
const T_cp = 304.13, P_cp = 72.8;   // critical point
const H_sub = 25200;                 // J/mol, sublimation enthalpy
const H_vap = 16500;                 // J/mol, effective vaporization enthalpy
const dPdT = 108;                    // atm/K, CO2 fusion curve slope (positive)
const SUB = "Solid–Gas (Sublimation)", VAP = "Liquid–Gas (Vaporization)", FUS = "Solid–Liquid (Fusion)";  // names used only inside this block

const row = (T, P, name) => ({ [TEMPERATURE]: T, [PRESSURE]: P, [BOUNDARY]: name });
const sublimation = Array.from({ length: Math.ceil((T_tp - 150) / 1.5) }, (_, i) => {
  const T = 150 + i * 1.5;
  return row(T, P_tp * Math.exp((H_sub / R) * (1 / T_tp - 1 / T)), SUB);
});
const vaporization = Array.from({ length: Math.ceil((T_cp - T_tp - 2) / 2) }, (_, i) => {
  const T = T_tp + 2 + i * 2;
  return row(T, P_tp * Math.exp((H_vap / R) * (1 / T_tp - 1 / T)), VAP);
});
const fusion = Array.from({ length: 25 }, (_, i) => {
  const P = P_tp + i * 21;
  return row(T_tp + (P - P_tp) / dPdT, P, FUS);
});
const data = [
  ...sublimation, row(T_tp, P_tp, SUB),
  row(T_tp, P_tp, VAP), ...vaporization, row(T_cp, P_cp, VAP),
  ...fusion,
];

// Plot: reads only data and the constants above
const curve = (name) => data.filter((d) => d[BOUNDARY] === name).map((d) => ({ x: d[TEMPERATURE], y: d[PRESSURE] }));
const boundaries = [...new Set(data.map((d) => d[BOUNDARY]))];
// The critical point ends the hottest curve; the triple point is that curve's lowest-pressure end
const critRow = data.reduce((a, b) => (b[TEMPERATURE] > a[TEMPERATURE] ? b : a));
const liquidGas = curve(critRow[BOUNDARY]);
const critical = { x: critRow[TEMPERATURE], y: critRow[PRESSURE] };
const triple = liquidGas.reduce((a, b) => (b.y < a.y ? b : a));
const temps = data.map((d) => d[TEMPERATURE]);
const pressures = data.map((d) => d[PRESSURE]);
const xMin = Math.floor(Math.min(...temps) / 20) * 20;
const xMax = Math.ceil(Math.max(...temps) / 20) * 20 + 20;
const yMin = Math.pow(10, Math.floor(Math.log10(Math.min(...pressures)))) / 2;
const yMax = Math.max(...pressures) * 1.4;

const t = window.ANYPLOT_TOKENS;
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Plugin: draw phase-region labels directly on the canvas
const regionPlugin = {
  id: "phaseRegions",
  afterDraw({ ctx, scales: { x, y } }) {
    const regions = [
      { lines: ["SOLID"],             T: triple.x - 40,    P: yMax / 7 },
      { lines: ["LIQUID"],            T: triple.x + 31,    P: critical.y * 0.45 },
      { lines: ["GAS"],               T: critical.x - 26,  P: triple.y / 100 },
      { lines: ["SUPER", "CRITICAL"], T: critical.x + 18,  P: critical.y * 3.6 },
    ];
    ctx.save();
    ctx.font = "bold 20px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.globalAlpha = 0.7;
    ctx.fillStyle = t.inkSoft;
    const lineH = 26;
    for (const { lines, T, P } of regions) {
      const px = x.getPixelForValue(T);
      const py = y.getPixelForValue(P);
      const offset = (lines.length - 1) * lineH / 2;
      lines.forEach((line, i) => ctx.fillText(line, px, py - offset + i * lineH));
    }
    ctx.restore();
  },
};

// Plugin: draw only bottom + left border lines (L-shape)
const lFramePlugin = {
  id: "lFrame",
  afterDraw({ ctx, chartArea: { top, right, bottom, left } }) {
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(left, top);
    ctx.lineTo(left, bottom);
    ctx.lineTo(right, bottom);
    ctx.stroke();
    ctx.restore();
  },
};

const title = "CO₂ Phase Diagram · phase-diagram-pt · javascript · chartjs · anyplot.ai";
const titleSize = Math.max(16, Math.round(22 * 67 / title.length));

new Chart(canvas, {
  type: "scatter",
  plugins: [regionPlugin, lFramePlugin],
  data: {
    datasets: [
      ...boundaries.map((name, i) => ({
        label: name,
        data: curve(name),
        borderColor: t.palette[i],
        backgroundColor: "transparent",
        showLine: true,
        borderWidth: 3.5,
        pointRadius: 0,
      })),
      {
        label: `Triple Point  ${triple.x} K, ${triple.y} atm`,
        data: [triple],
        backgroundColor: t.palette[3],
        borderColor: t.ink,
        borderWidth: 1,
        pointRadius: 13,
        pointHoverRadius: 15,
        pointStyle: "star",
        showLine: false,
      },
      {
        label: `Critical Point  ${critical.x} K, ${critical.y} atm`,
        data: [critical],
        backgroundColor: t.palette[4],
        borderColor: t.ink,
        borderWidth: 1,
        pointRadius: 13,
        pointHoverRadius: 15,
        pointStyle: "rectRot",
        showLine: false,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 40, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: titleSize, weight: "500" },
        padding: { top: 10, bottom: 22 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          usePointStyle: true,
          padding: 24,
          boxWidth: 20,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        title: {
          display: true,
          text: TEMPERATURE,
          color: t.ink,
          font: { size: 18 },
          padding: { top: 10 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 20,
        },
        grid: { color: t.grid },
        border: { display: false },
      },
      y: {
        type: "logarithmic",
        min: yMin,
        max: yMax,
        title: {
          display: true,
          text: PRESSURE,
          color: t.ink,
          font: { size: 18 },
          padding: { bottom: 10 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback(value) {
            const pow = Math.round(Math.log10(value));
            const expected = Math.pow(10, pow);
            if (Math.abs(value - expected) / expected < 0.002) {
              return expected < 1 ? expected.toFixed(-pow) : String(Math.round(expected));
            }
            return "";
          },
        },
        grid: { color: t.grid },
        border: { display: false },
      },
    },
  },
});
