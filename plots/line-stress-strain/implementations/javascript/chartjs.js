// anyplot.ai
// line-stress-strain: Engineering Stress-Strain Curve
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;
const theme = window.ANYPLOT_THEME;

// Columns: set these to your data's column names
const STRAIN = "Engineering Strain"; // role: strain
const STRESS = "Engineering Stress (MPa)"; // role: stress_mpa

// Constants
const OFFSET = 0.002; // the 0.2% offset of the yield construction

// Data: replace this block with your own records, one object per row
// (synthetic tensile test of mild steel: elastic rise, Lueders plateau,
// strain hardening to the UTS, necking to fracture)
const data = (() => {
  const E = 200000; // MPa, Young's modulus
  const proportionalStrain = 0.00125;
  const proportionalStress = E * proportionalStrain; // 250 MPa
  const plateauEndStrain = 0.02;
  const utsStrain = 0.22;
  const utsStress = 400;
  const fractureStrain = 0.3;
  const fractureStress = 320;
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const rows = [];
  const N = 300;
  for (let i = 0; i <= N; i++) {
    const strain = (fractureStrain * i) / N;
    let stress;
    if (strain <= proportionalStrain) {
      stress = E * strain;
    } else if (strain <= plateauEndStrain) {
      const frac =
        (strain - proportionalStrain) / (plateauEndStrain - proportionalStrain);
      stress = proportionalStress + 8 * frac + (rand() - 0.5) * 4;
    } else if (strain <= utsStrain) {
      const frac = (strain - plateauEndStrain) / (utsStrain - plateauEndStrain);
      stress =
        proportionalStress +
        8 +
        (utsStress - proportionalStress - 8) * Math.pow(frac, 0.45);
    } else {
      const frac = (strain - utsStrain) / (fractureStrain - utsStrain);
      stress = utsStress - (utsStress - fractureStress) * Math.pow(frac, 1.6);
    }
    rows.push({ [STRAIN]: strain, [STRESS]: Math.max(stress, 0) });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const curve = data
  .filter((d) => Number.isFinite(d[STRAIN]) && Number.isFinite(d[STRESS]))
  .map((d) => ({ x: d[STRAIN], y: d[STRESS] }));

// Elastic modulus: the steepest secant from the origin (the elastic slope)
const E = Math.max(...curve.filter((p) => p.x > 0).map((p) => p.y / p.x));

// Yield: first point where the offset line (slope E, shifted by OFFSET) meets the curve
let yieldPoint = curve[curve.length - 1];
for (const p of curve) {
  if (p.x <= OFFSET) continue;
  if (E * (p.x - OFFSET) >= p.y) {
    yieldPoint = p;
    break;
  }
}
const offsetLine = [
  { x: OFFSET, y: 0 },
  { x: yieldPoint.x, y: yieldPoint.y },
];
// UTS: highest stress; fracture: last point
const utsPoint = curve.reduce((a, p) => (p.y > a.y ? p : a), curve[0]);
const fracturePoint = curve[curve.length - 1];
const maxStrain = fracturePoint.x;
const maxStress = utsPoint.y;
// The plastic region starts after the yield plateau: where stress first leaves the plateau band
const plateauEndStrain = (curve.find((p) => p.x > yieldPoint.x && p.y > yieldPoint.y * 1.04) || utsPoint).x;
const inkMuted = theme === "light" ? "#6B6A63" : "#A8A79F";

// --- Layout: main curve (left) + zoomed elastic/yield detail (right) -------
const container = document.getElementById("container");
container.style.display = "flex";
container.style.flexDirection = "row";
container.style.background = t.pageBg;
container.style.boxSizing = "border-box";

function addPanel(flexGrow) {
  const wrap = document.createElement("div");
  wrap.style.cssText = `position:relative;flex:${flexGrow};width:100%;min-width:0;overflow:hidden`;
  container.appendChild(wrap);
  const canvas = document.createElement("canvas");
  wrap.appendChild(canvas);
  return canvas;
}

const mainCanvas = addPanel(7);
const zoomCanvas = addPanel(3);

// --- Text-callout plugin (core Chart.js plugin, no external deps) ----------
function calloutPlugin(callouts) {
  return {
    id: "callouts",
    afterDraw(chart) {
      const { ctx, scales } = chart;
      ctx.save();
      ctx.font = "13px sans-serif";
      ctx.textBaseline = "middle";
      for (const c of callouts) {
        const px = scales.x.getPixelForValue(c.x);
        const py = scales.y.getPixelForValue(c.y);
        ctx.fillStyle = c.color;
        ctx.textAlign = c.align || "left";
        ctx.fillText(c.text, px + (c.dx || 10), py + (c.dy || 0));
      }
      ctx.restore();
    },
  };
}

function regionLabelsPlugin() {
  return {
    id: "regionLabels",
    afterDraw(chart) {
      const { ctx, scales, chartArea } = chart;
      ctx.save();
      ctx.font = "600 15px sans-serif";
      ctx.fillStyle = t.inkSoft;
      ctx.textBaseline = "top";

      ctx.textAlign = "left";
      ctx.fillText(
        "Elastic",
        scales.x.getPixelForValue(yieldPoint.x * 2),
        chartArea.top + 8,
      );

      const plasticCenter = (plateauEndStrain + utsPoint.x) / 2;
      ctx.textAlign = "center";
      ctx.fillText(
        "Plastic (strain hardening)",
        scales.x.getPixelForValue(plasticCenter),
        chartArea.top + 8,
      );

      const neckingCenter = (utsPoint.x + maxStrain) / 2;
      ctx.fillText(
        "Necking",
        scales.x.getPixelForValue(neckingCenter),
        chartArea.top + 8,
      );
      ctx.restore();
    },
  };
}

// --- Main panel: full-range curve with UTS + fracture ----------------------
const mainCallouts = [
  {
    x: utsPoint.x,
    y: utsPoint.y,
    text: "UTS",
    color: t.ink,
    align: "center",
    dx: 0,
    dy: -20,
  },
  {
    x: fracturePoint.x,
    y: fracturePoint.y,
    text: "Fracture",
    color: t.palette[4],
    align: "center",
    dx: 0,
    dy: 28,
  },
];

new Chart(mainCanvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: "Mild Steel — Stress-Strain",
        data: curve,
        borderColor: t.palette[0],
        backgroundColor: "transparent",
        borderWidth: 3.5,
        pointRadius: 0,
        pointStyle: "line",
        tension: 0,
      },
      {
        label: "Ultimate Tensile Strength (UTS)",
        data: [utsPoint],
        showLine: false,
        pointStyle: "circle",
        pointRadius: 8,
        pointBackgroundColor: t.ink,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
      },
      {
        label: "Fracture Point",
        data: [fracturePoint],
        showLine: false,
        pointStyle: "crossRot",
        pointRadius: 10,
        pointBorderWidth: 3,
        pointBackgroundColor: t.palette[4],
        pointBorderColor: t.palette[4],
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 28, right: 12 } },
    plugins: {
      title: {
        display: true,
        text: "line-stress-strain · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 4, bottom: 16 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 13 },
          boxWidth: 24,
          padding: 16,
          usePointStyle: true,
        },
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: maxStrain * 1.03,
        border: { display: false },
        grid: { color: t.grid },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => Math.round(v * 100) + "%",
        },
        title: {
          display: true,
          text: STRAIN,
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        min: 0,
        max: Math.ceil((maxStress * 1.15) / 50) * 50,
        border: { display: false },
        grid: { color: t.grid },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => Math.round(v) },
        title: {
          display: true,
          text: STRESS,
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
  plugins: [regionLabelsPlugin(), calloutPlugin(mainCallouts)],
});

// --- Zoom panel: elastic region + 0.2% offset yield construction -----------
const ZOOM_X_MAX = yieldPoint.x * 9;
const ZOOM_Y_MAX = Math.ceil((yieldPoint.y * 1.28) / 10) * 10;
const zoomCallouts = [
  {
    x: yieldPoint.x * 0.2,
    y: E * yieldPoint.x * 0.2,
    text: `E ≈ ${Math.round(E / 1000)} GPa`,
    color: t.ink,
    dx: 60,
    dy: -6,
  },
  {
    x: OFFSET + (yieldPoint.x - OFFSET) / 2,
    y: yieldPoint.y / 2,
    text: `${OFFSET * 100}% offset`,
    color: inkMuted,
    dx: 10,
    dy: 0,
  },
  {
    x: yieldPoint.x,
    y: yieldPoint.y,
    text: `Yield (${OFFSET * 100}% offset)`,
    color: t.ink,
    dx: 10,
    dy: -20,
  },
];

new Chart(zoomCanvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: "Stress-Strain (detail)",
        data: curve.filter((p) => p.x <= ZOOM_X_MAX * 1.2),
        borderColor: t.palette[0],
        backgroundColor: "transparent",
        borderWidth: 3.5,
        pointRadius: 0,
        tension: 0,
      },
      {
        label: `${OFFSET * 100}% Offset Line`,
        data: offsetLine,
        borderColor: inkMuted,
        backgroundColor: "transparent",
        borderWidth: 2,
        borderDash: [8, 5],
        pointRadius: 0,
      },
      {
        label: `Yield Point (${OFFSET * 100}% Offset)`,
        data: [yieldPoint],
        showLine: false,
        pointStyle: "triangle",
        pointRadius: 9,
        pointBackgroundColor: t.amber,
        pointBorderColor: t.amber,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 28, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "Elastic Region & Yield Detail",
        color: t.inkSoft,
        font: { size: 16, weight: "500" },
        padding: { top: 4, bottom: 16 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: ZOOM_X_MAX,
        border: { display: false },
        grid: { color: t.grid },
        ticks: {
          color: t.inkSoft,
          font: { size: 13 },
          callback: (v) => (v * 100).toFixed(1) + "%",
        },
        title: {
          display: true,
          text: "Strain",
          color: t.ink,
          font: { size: 14 },
        },
      },
      y: {
        min: 0,
        max: ZOOM_Y_MAX,
        border: { display: false },
        grid: { color: t.grid },
        ticks: { color: t.inkSoft, font: { size: 13 } },
        title: {
          display: true,
          text: STRESS.replace("Engineering ", ""),
          color: t.ink,
          font: { size: 14 },
        },
      },
    },
  },
  plugins: [calloutPlugin(zoomCallouts)],
});
