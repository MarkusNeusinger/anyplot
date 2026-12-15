// anyplot.ai
// skewt-logp-atmospheric: Skew-T Log-P Atmospheric Diagram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

const withAlpha = (hex, alpha) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

// Columns: set these to your data's column names
const PRESSURE = "Pressure (hPa)"; // role: pressure
const TEMPERATURE = "Temperature (°C)"; // role: temperature
const DEWPOINT = "Dewpoint (°C)"; // role: dewpoint

// Data: synthetic mid-latitude summer afternoon sounding, one object per level
const data = [
  { [PRESSURE]: 1000, [TEMPERATURE]: 28, [DEWPOINT]: 21 },
  { [PRESSURE]: 950, [TEMPERATURE]: 25.2, [DEWPOINT]: 19 },
  { [PRESSURE]: 900, [TEMPERATURE]: 22.3, [DEWPOINT]: 16 },
  { [PRESSURE]: 850, [TEMPERATURE]: 19.2, [DEWPOINT]: 12 },
  { [PRESSURE]: 800, [TEMPERATURE]: 16, [DEWPOINT]: 8 },
  { [PRESSURE]: 750, [TEMPERATURE]: 12.7, [DEWPOINT]: 2 },
  { [PRESSURE]: 700, [TEMPERATURE]: 9.2, [DEWPOINT]: -4 },
  { [PRESSURE]: 650, [TEMPERATURE]: 5.3, [DEWPOINT]: -10 },
  { [PRESSURE]: 600, [TEMPERATURE]: 1.4, [DEWPOINT]: -16 },
  { [PRESSURE]: 550, [TEMPERATURE]: -2.8, [DEWPOINT]: -22 },
  { [PRESSURE]: 500, [TEMPERATURE]: -7.5, [DEWPOINT]: -28 },
  { [PRESSURE]: 450, [TEMPERATURE]: -12.4, [DEWPOINT]: -35 },
  { [PRESSURE]: 400, [TEMPERATURE]: -17.8, [DEWPOINT]: -42 },
  { [PRESSURE]: 350, [TEMPERATURE]: -24, [DEWPOINT]: -50 },
  { [PRESSURE]: 300, [TEMPERATURE]: -30.8, [DEWPOINT]: -58 },
  { [PRESSURE]: 250, [TEMPERATURE]: -38.6, [DEWPOINT]: -64 },
  { [PRESSURE]: 200, [TEMPERATURE]: -56, [DEWPOINT]: -70 },
  { [PRESSURE]: 150, [TEMPERATURE]: -55, [DEWPOINT]: -75 },
  { [PRESSURE]: 100, [TEMPERATURE]: -52, [DEWPOINT]: -80 },
];

// Plot: reads only data and the constants above
// --- Skew-T log-P transform --------------------------------------------------
// y is log-pressure (inverted so the surface sits at the bottom); x is
// temperature skewed to the right by an amount proportional to ln(P0/P), so
// isotherms render as 45 deg diagonals instead of verticals while the x-axis
// ticks still read as plain surface-level degrees Celsius.
const pressureValues = data.map((d) => d[PRESSURE]);
const P_BOTTOM = Math.max(...pressureValues);
const P_TOP = Math.min(...pressureValues);
const P0 = P_BOTTOM;
const SKEW = 105;
const yOf = (pressureHpa) => -Math.log(pressureHpa);
const skewedX = (tempC, pressureHpa) => tempC + SKEW * Math.log(P0 / pressureHpa);
const Y_BOTTOM = yOf(P_BOTTOM);
const Y_TOP = yOf(P_TOP);
const X_MIN = -50;
const X_MAX = X_MIN + 248;

// --- Reference lines ---------------------------------------------------------
// Isotherms: straight diagonals at constant temperature.
const isothermValues = [];
for (let temp = -90; temp <= 120; temp += 10) isothermValues.push(temp);
const isothermDatasets = isothermValues.map((temp, i) => ({
  label: i === 0 ? "Isotherm" : "",
  data: [
    { x: skewedX(temp, P_BOTTOM), y: Y_BOTTOM },
    { x: skewedX(temp, P_TOP), y: Y_TOP },
  ],
  showLine: true,
  borderColor: t.grid,
  borderWidth: 1,
  pointRadius: 0,
  pointStyle: "line",
  tension: 0,
}));

// Dry adiabats: constant potential temperature, T(P) = theta*(P/P0)^(Rd/Cpd) - 273.15.
const RD_OVER_CPD = 0.2854;
const dryAdiabatThetas = [253, 273, 293, 313, 333, 353, 373, 393]; // Kelvin
const dryAdiabatDatasets = dryAdiabatThetas.map((theta, i) => {
  const points = [];
  for (let p = P_BOTTOM; p >= P_TOP; p -= 50) {
    const temp = theta * Math.pow(p / P0, RD_OVER_CPD) - 273.15;
    points.push({ x: skewedX(temp, p), y: yOf(p) });
  }
  return {
    label: i === 0 ? "Dry adiabat" : "",
    data: points,
    showLine: true,
    borderColor: withAlpha(t.palette[3], 0.6),
    borderDash: [6, 3],
    borderWidth: 1.25,
    pointRadius: 0,
    pointStyle: "line",
    tension: 0,
  };
});

// Moist (pseudo-) adiabats: integrate the saturated adiabatic lapse rate
// upward from a surface starting temperature, using Bolton's saturation
// vapor pressure approximation for the mixing ratio term.
const saturationVaporPressure = (tempC) => 6.112 * Math.exp((17.67 * tempC) / (tempC + 243.5));
const saturationMixingRatio = (tempC, pressureHpa) => {
  const es = saturationVaporPressure(tempC);
  return (0.622 * es) / (pressureHpa - es);
};
const moistLapseRate = (tempC, pressureHpa) => {
  const tempK = tempC + 273.15;
  const ws = saturationMixingRatio(tempC, pressureHpa);
  const Lv = 2501000;
  const Rd = 287;
  const Cpd = 1004;
  const epsilon = 0.622;
  const numerator = Rd * tempK + Lv * ws;
  const denominator = Cpd + (Lv * Lv * ws * epsilon) / (Rd * tempK * tempK);
  return numerator / (denominator * pressureHpa); // dT/dP, K per hPa
};
const moistAdiabatStarts = [-20, -10, 0, 10, 20, 30]; // deg C at 1000 hPa
const moistAdiabatDatasets = moistAdiabatStarts.map((startTemp, i) => {
  const points = [{ x: skewedX(startTemp, P_BOTTOM), y: Y_BOTTOM }];
  let temp = startTemp;
  let p = P_BOTTOM;
  const dp = -5;
  while (p > P_TOP) {
    temp += moistLapseRate(temp, p) * dp;
    p += dp;
    points.push({ x: skewedX(temp, p), y: yOf(p) });
  }
  return {
    label: i === 0 ? "Moist adiabat" : "",
    data: points,
    showLine: true,
    borderColor: withAlpha(t.palette[5], 0.6),
    borderDash: [8, 3, 2, 3],
    borderWidth: 1.25,
    pointRadius: 0,
    pointStyle: "line",
    tension: 0,
  };
});

// Mixing ratio lines: constant saturation mixing ratio, inverting Bolton's
// formula to get the dewpoint that saturates at each pressure level.
const dewpointFromMixingRatio = (mixingRatioGkg, pressureHpa) => {
  const vaporPressure = (mixingRatioGkg * pressureHpa) / (622 + mixingRatioGkg);
  const lnRatio = Math.log(vaporPressure / 6.112);
  return (243.5 * lnRatio) / (17.67 - lnRatio);
};
const mixingRatioValues = [1, 2, 4, 7, 10, 16, 24, 32]; // g/kg
const mixingRatioDatasets = mixingRatioValues.map((ratio, i) => {
  const points = [];
  for (let p = P_BOTTOM; p >= P_BOTTOM * 0.4; p -= 50) {
    const temp = dewpointFromMixingRatio(ratio, p);
    points.push({ x: skewedX(temp, p), y: yOf(p) });
  }
  return {
    label: i === 0 ? "Mixing ratio" : "",
    data: points,
    showLine: true,
    borderColor: withAlpha(t.palette[1], 0.6),
    borderDash: [2, 3],
    borderWidth: 1.25,
    pointRadius: 0,
    pointStyle: "line",
    tension: 0,
  };
});

// --- Observed profile (drawn last so it sits above the reference lines) ----
const temperatureDataset = {
  label: TEMPERATURE.split(" (")[0],
  data: data.map((d) => ({ x: skewedX(d[TEMPERATURE], d[PRESSURE]), y: yOf(d[PRESSURE]) })),
  showLine: true,
  borderColor: t.palette[0],
  backgroundColor: t.palette[0],
  borderWidth: 3.5,
  pointRadius: 4,
  pointBackgroundColor: t.palette[0],
  pointBorderColor: t.pageBg,
  pointBorderWidth: 1,
  tension: 0,
};
const dewpointDataset = {
  label: DEWPOINT.split(" (")[0],
  data: data.map((d) => ({ x: skewedX(d[DEWPOINT], d[PRESSURE]), y: yOf(d[PRESSURE]) })),
  showLine: true,
  borderColor: t.palette[2],
  backgroundColor: t.palette[2],
  borderDash: [8, 4],
  borderWidth: 3,
  pointRadius: 4,
  pointBackgroundColor: t.palette[2],
  pointBorderColor: t.pageBg,
  pointBorderWidth: 1,
  tension: 0,
};

const datasets = [
  ...isothermDatasets,
  ...dryAdiabatDatasets,
  ...moistAdiabatDatasets,
  ...mixingRatioDatasets,
  temperatureDataset,
  dewpointDataset,
];

// --- Tooltip: recover real temperature/pressure from the skewed coordinates -
const realTempAt = (skewedXValue, pressureHpa) => skewedXValue - SKEW * Math.log(P0 / pressureHpa);

// --- Axis ticks: pressure labels + surface-referenced temperature labels ---
const pressureTickValues = [1000, 850, 700, 500, 400, 300, 250, 200, 150, 100].filter((p) => p <= P_BOTTOM && p >= P_TOP);
const temperatureTickValues = [];
for (let temp = -50; temp <= 50; temp += 10) temperatureTickValues.push(temp);

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Frame: chart.js only borders the axis edges, so draw the remaining two
// sides of the enclosing rectangle that a Skew-T diagram conventionally has.
const framePlugin = {
  id: "skewtFrame",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(chartArea.left, chartArea.top, chartArea.right - chartArea.left, chartArea.bottom - chartArea.top);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [framePlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 16, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "skewt-logp-atmospheric · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 16 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          filter: (legendItem) => Boolean(legendItem.text),
        },
      },
      tooltip: {
        callbacks: {
          title: () => "",
          label: (ctx) => {
            const pressureHpa = Math.exp(-ctx.parsed.y);
            const tempC = realTempAt(ctx.parsed.x, pressureHpa);
            const name = ctx.dataset.label || "Reference line";
            return `${name}: ${tempC.toFixed(1)}°C @ ${pressureHpa.toFixed(0)} hPa`;
          },
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: X_MIN,
        max: X_MAX,
        title: { display: true, text: TEMPERATURE, color: t.ink, font: { size: 16 } },
        grid: { display: false },
        border: { display: true, color: t.inkSoft },
        afterBuildTicks: (axis) => {
          axis.ticks = temperatureTickValues.map((value) => ({ value }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `${value}°`,
        },
      },
      y: {
        type: "linear",
        min: Y_BOTTOM,
        max: Y_TOP,
        title: { display: true, text: PRESSURE, color: t.ink, font: { size: 16 } },
        grid: { display: false },
        border: { display: true, color: t.inkSoft },
        afterBuildTicks: (axis) => {
          axis.ticks = pressureTickValues.map((value) => ({ value: yOf(value) }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `${Math.round(Math.exp(-value))} hPa`,
        },
      },
    },
  },
});
