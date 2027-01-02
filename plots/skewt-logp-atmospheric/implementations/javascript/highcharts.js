// anyplot.ai
// skewt-logp-atmospheric: Skew-T Log-P Atmospheric Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// --- Thermodynamic helpers ---------------------------------------------------
const GAS_CONSTANT_DRY = 287.05; // J / (kg K)
const SPECIFIC_HEAT_DRY = 1005.7; // J / (kg K)
const LATENT_HEAT_VAPORIZATION = 2501000; // J / kg
const MIXING_RATIO_EPSILON = 0.622;
const SKEW = 74; // deg C shift per log10 decade of pressure — gives 45° on screen for the -40..40 axis on the square plot

function skewX(tempC, pressureHpa) {
  return tempC + SKEW * Math.log10(1000 / pressureHpa);
}

function saturationVaporPressure(tempC) {
  return 6.112 * Math.exp((17.67 * tempC) / (tempC + 243.5));
}

function saturationMixingRatio(tempC, pressureHpa) {
  const vaporPressure = saturationVaporPressure(tempC);
  return (MIXING_RATIO_EPSILON * vaporPressure) / (pressureHpa - vaporPressure);
}

function mixingRatioToTemp(mixingRatio, pressureHpa) {
  const vaporPressure = (mixingRatio * pressureHpa) / (MIXING_RATIO_EPSILON + mixingRatio);
  const logTerm = Math.log(vaporPressure / 6.112);
  return (243.5 * logTerm) / (17.67 - logTerm);
}

function dryAdiabatTemp(potentialTempC, pressureHpa) {
  const potentialTempK = potentialTempC + 273.15;
  return potentialTempK * Math.pow(pressureHpa / 1000, GAS_CONSTANT_DRY / SPECIFIC_HEAT_DRY) - 273.15;
}

function moistLapseRate(tempK, pressureHpa) {
  const rs = saturationMixingRatio(tempK - 273.15, pressureHpa);
  const numerator = GAS_CONSTANT_DRY * tempK + LATENT_HEAT_VAPORIZATION * rs;
  const denominator = SPECIFIC_HEAT_DRY
    + (LATENT_HEAT_VAPORIZATION * LATENT_HEAT_VAPORIZATION * rs * MIXING_RATIO_EPSILON) / (GAS_CONSTANT_DRY * tempK * tempK);
  return numerator / (pressureHpa * denominator);
}

// Numerically integrates the saturated-adiabatic lapse rate from 1000 hPa
// through each sample pressure — moist adiabats have no closed-form solution.
function moistAdiabatCurve(startTempC, pressures) {
  let tempK = startTempC + 273.15;
  let pressure = 1000;
  return pressures.map((targetPressure) => {
    const steps = Math.max(1, Math.round(Math.abs(pressure - targetPressure) / 5));
    const step = (targetPressure - pressure) / steps;
    for (let i = 0; i < steps; i += 1) {
      tempK += moistLapseRate(tempK, pressure) * step;
      pressure += step;
    }
    return [skewX(tempK - 273.15, targetPressure), targetPressure];
  });
}

// Columns: set these to your data's column names
const PRESSURE = "pressure";  // role: pressure
const TEMPERATURE = "temperature";  // role: temperature
const DEWPOINT = "dewpoint";  // role: dewpoint

// Data: synthetic radiosonde profile, one object per pressure level. Includes
// a shallow surface-based inversion (1000-950 hPa warms before cooling
// resumes) and a near-saturated layer around 700 hPa (dewpoint depression
// narrows to 0.5 degC).
const data = [
  [1000, 16, 13], [975, 17.5, 13.5], [950, 18.5, 13], [925, 17, 12],
  [900, 14.5, 9], [850, 10, 5], [800, 6, 1], [750, 2, 0], [700, -2.5, -3],
  [650, -7.5, -9], [600, -13, -16], [550, -18.5, -23], [500, -24.5, -30],
  [450, -30.5, -37], [400, -37, -44], [350, -44, -51], [300, -50, -58],
  [250, -55, -64], [200, -58.5, -68], [150, -59.5, -70], [100, -61, -72],
].map(([p, temp, dew]) => ({ [PRESSURE]: p, [TEMPERATURE]: temp, [DEWPOINT]: dew }));

// Plot: reads only data and the constants above
const temperaturePoints = data.map((d) => [skewX(d[TEMPERATURE], d[PRESSURE]), d[PRESSURE]]);
const dewpointPoints = data.map((d) => [skewX(d[DEWPOINT], d[PRESSURE]), d[PRESSURE]]);

// --- Reference-line families (isotherms, adiabats, mixing ratios) -----------
const referencePressures = [];
for (let p = 1000; p >= 100; p -= 50) referencePressures.push(p);
const mixingRatioPressures = referencePressures.filter((p) => p >= 400);

const isothermSeries = [];
for (let tempC = -80; tempC <= 40; tempC += 10) {
  isothermSeries.push({
    name: "Isotherms",
    type: "line",
    data: [[skewX(tempC, 1000), 1000], [skewX(tempC, 100), 100]],
    color: t.inkSoft,
    opacity: 0.3,
    lineWidth: 1,
    ...(tempC === -80 ? {} : { linkedTo: ":previous" }),
    marker: { enabled: false },
    enableMouseTracking: false,
  });
}

const dryAdiabatSeries = [];
for (let potentialTempC = -20; potentialTempC <= 100; potentialTempC += 20) {
  dryAdiabatSeries.push({
    name: "Dry adiabats",
    type: "line",
    data: referencePressures.map((p) => [skewX(dryAdiabatTemp(potentialTempC, p), p), p]),
    color: t.palette[3],
    dashStyle: "ShortDash",
    lineWidth: 1.25,
    opacity: 0.6,
    ...(potentialTempC === -20 ? {} : { linkedTo: ":previous" }),
    marker: { enabled: false },
    enableMouseTracking: false,
  });
}

const moistAdiabatSeries = [];
for (let startTempC = -8; startTempC <= 32; startTempC += 8) {
  moistAdiabatSeries.push({
    name: "Moist adiabats",
    type: "line",
    data: moistAdiabatCurve(startTempC, referencePressures),
    color: t.palette[2],
    dashStyle: "ShortDot",
    lineWidth: 1.25,
    opacity: 0.6,
    ...(startTempC === -8 ? {} : { linkedTo: ":previous" }),
    marker: { enabled: false },
    enableMouseTracking: false,
  });
}

const mixingRatioSeries = [];
for (const mixingRatioGkg of [1, 2, 4, 7, 10, 16]) {
  mixingRatioSeries.push({
    name: "Mixing ratio",
    type: "line",
    data: mixingRatioPressures.map((p) => [skewX(mixingRatioToTemp(mixingRatioGkg / 1000, p), p), p]),
    color: t.inkSoft,
    dashStyle: "Dot",
    lineWidth: 1,
    opacity: 0.55,
    ...(mixingRatioGkg === 1 ? {} : { linkedTo: ":previous" }),
    marker: { enabled: false },
    enableMouseTracking: false,
  });
}

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "line", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "skewt-logp-atmospheric · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: "Synthetic radiosonde sounding — isotherms skewed 45° against log-pressure",
              style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: {
    min: -40,
    max: 40,
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    title: { text: "Temperature (°C)",
             style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    type: "logarithmic",
    reversed: true,
    min: 100,
    max: 1000,
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    title: { text: "Pressure (hPa)", style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { formatter() { return this.value; }, style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    formatter() {
      // The profiles are plotted on the skewed axis; undo the skew to read the real temperature.
      const tempC = this.x - SKEW * Math.log10(1000 / this.y);
      return `${this.series.name}<br>Temperature: ${tempC.toFixed(1)} °C<br>Pressure: ${this.y} hPa`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [
    ...isothermSeries,
    ...dryAdiabatSeries,
    ...moistAdiabatSeries,
    ...mixingRatioSeries,
    {
      // Legend key for the amber dewpoint zone below (an empty series only carries the key)
      name: "Near-saturated layer (650–750 hPa)",
      type: "line",
      data: [],
      color: t.amber,
      dashStyle: "Dash",
      lineWidth: 5,
      enableMouseTracking: false,
    },
    {
      name: "Dewpoint",
      type: "line",
      data: dewpointPoints,
      color: t.palette[1],
      dashStyle: "Dash",
      lineWidth: 3,
      findNearestPointBy: "xy",
      // Zones color-segment the 650-750 hPa band amber: dewpoint depression
      // narrows to ~0.5 degC there, i.e. a near-saturated (likely cloudy) layer.
      zoneAxis: "y",
      zones: [
        { value: 650, color: t.palette[1], dashStyle: "Dash" },
        { value: 750, color: t.amber, dashStyle: "Dash", lineWidth: 5 },
      ],
      marker: { enabled: true, symbol: "circle", radius: 4, fillColor: t.palette[1] },
    },
    {
      name: "Temperature",
      type: "line",
      data: temperaturePoints,
      color: t.palette[0],
      lineWidth: 3,
      findNearestPointBy: "xy",
      marker: { enabled: true, symbol: "circle", radius: 4, fillColor: t.palette[0] },
    },
  ],
});
