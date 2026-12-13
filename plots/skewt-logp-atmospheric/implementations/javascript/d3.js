// anyplot.ai
// skewt-logp-atmospheric: Skew-T Log-P Atmospheric Diagram
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 120, bottom: 110, left: 150 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// --- Constants: physics of the Skew-T Log-P chart, true for any sounding -----
const P_BASE = 1000; // hPa, reference level of the adiabats and the skew
const P_TOP = 100; // hPa, top of the chart
const T_LEFT = -40; // °C, temperature at the left edge along the 1000 hPa line
const T_RIGHT = 45; // °C, temperature at the right edge along the 1000 hPa line
const SKEW = 1; // 1 px right-shift per 1 px of height climbed -> 45-degree isotherms
const ISOBARS = [1000, 850, 700, 500, 400, 300, 250, 200, 150, 100]; // hPa, labelled levels
const P_MIXING_TOP = 400; // hPa, mixing-ratio lines stop here and carry their labels
const RD = 287.05;
const CP = 1005.7;
const LV = 2.501e6;
const EPS = 0.622;

// Dry adiabat: constant potential temperature theta, T(p) = theta_K * (p/1000)^0.286
function dryAdiabatPoints(thetaC) {
  const thetaK = thetaC + 273.15;
  const pts = [];
  for (let p = P_BASE; p >= P_TOP; p -= 20) pts.push([p, thetaK * Math.pow(p / P_BASE, 0.286) - 273.15]);
  return pts;
}

// Moist (pseudo-)adiabat: integrate the saturated-adiabatic lapse rate upward
// from a surface temperature, conserving equivalent potential temperature.
function saturationVaporPressure(tempC) {
  return 6.112 * Math.exp((17.67 * tempC) / (tempC + 243.5)); // Bolton (1980), hPa
}
function moistAdiabatPoints(startTempC) {
  const pts = [[P_BASE, startTempC]];
  let tempK = startTempC + 273.15;
  let p = P_BASE;
  const dp = -4;
  while (p > P_TOP) {
    const es = saturationVaporPressure(tempK - 273.15);
    const ws = (EPS * es) / (p - es);
    const numerator = RD * tempK + LV * ws;
    const denominator = CP + (LV * LV * ws * EPS) / (RD * tempK * tempK);
    tempK += (numerator / (denominator * p)) * dp;
    p += dp;
    pts.push([p, tempK - 273.15]);
  }
  return pts;
}

// Mixing ratio line: constant saturation mixing ratio w (g/kg) -> invert Bolton
function mixingRatioT(w, p) {
  const es = (w * p) / (622 + w);
  const logRatio = Math.log(es / 6.112);
  return (243.5 * logRatio) / (17.67 - logRatio);
}
function mixingRatioPoints(w) {
  const pts = [];
  for (let p = P_BASE; p >= P_MIXING_TOP; p -= 20) pts.push([p, mixingRatioT(w, p)]);
  return pts;
}

// Columns: set these to your sounding's column names
const PRESSURE = "Pressure (hPa)"; // role: pressure
const TEMPERATURE = "Temperature (°C)"; // role: temperature
const DEWPOINT = "Dewpoint (°C)"; // role: dewpoint

// Data: replace this block with your own sounding, one object per pressure level.
// Classic "dry mid-level" convective sounding shape: dewpoint tracks the
// temperature closely near the surface, then diverges sharply around 700 hPa
// (a dry layer), and both cool through the troposphere toward the tropopause.
const data = [
  [1000, 24.0, 19.0],
  [975, 22.2, 17.0],
  [950, 20.5, 15.0],
  [900, 17.0, 10.0],
  [850, 13.0, 4.0],
  [800, 9.0, -2.0],
  [750, 5.0, -8.0],
  [700, 2.0, -15.0],
  [650, -2.5, -20.0],
  [600, -7.0, -22.0],
  [550, -12.5, -25.0],
  [500, -18.0, -30.0],
  [450, -24.5, -37.0],
  [400, -31.5, -45.0],
  [350, -39.5, -52.0],
  [300, -48.0, -60.0],
  [250, -56.5, -68.0],
  [200, -56.0, -70.0],
  [150, -54.0, -72.0],
  [100, -56.0, -75.0],
].map(([p, temp, dew]) => ({ [PRESSURE]: p, [TEMPERATURE]: temp, [DEWPOINT]: dew }));

// Plot: reads only data and the constants above
// Scales & skew transform: pressure is logarithmic and inverted (surface at the bottom)
const [pMax, pMin] = [d3.max(data, (d) => d[PRESSURE]), d3.min(data, (d) => d[PRESSURE])];
const yScale = d3.scaleLog().domain([pMax, pMin]).range([ih, 0]);
// Temperature: linear reference axis, evaluated at the surface (p = 1000 hPa)
const xScale = d3.scaleLinear().domain([T_LEFT, T_RIGHT]).range([0, iw]);
function toX(tempC, p) {
  return xScale(tempC) + (ih - yScale(p)) * SKEW;
}
function toY(p) {
  return yScale(p);
}
const skewLine = d3.line().defined((d) => d[0] != null && d[1] != null).x((d) => toX(d[1], d[0])).y((d) => toY(d[0]));

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

svg
  .append("clipPath")
  .attr("id", "plot-clip")
  .append("rect")
  .attr("x", 0)
  .attr("y", 0)
  .attr("width", iw)
  .attr("height", ih);
const clipped = g.append("g").attr("clip-path", "url(#plot-clip)");

// --- Isobars (horizontal pressure gridlines) ---------------------------------
const isobarLevels = ISOBARS;
g.append("g")
  .selectAll("line")
  .data(isobarLevels)
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (p) => toY(p))
  .attr("y2", (p) => toY(p))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);
g.append("g")
  .selectAll("text")
  .data(isobarLevels)
  .join("text")
  .attr("x", -12)
  .attr("y", (p) => toY(p))
  .attr("text-anchor", "end")
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((p) => `${p}`);

// --- Isotherms (straight, skewed 45 degrees) ---------------------------------
const isotherms = d3.range(-110, 51, 10);
clipped
  .selectAll("path.isotherm")
  .data(isotherms)
  .join("path")
  .attr("class", "isotherm")
  .attr("d", (tempC) => skewLine([[pMax, tempC], [pMin, tempC]]))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);
clipped
  .selectAll("text.isotherm-label")
  .data(d3.range(T_LEFT, 41, 10))
  .join("text")
  .attr("class", "isotherm-label")
  .attr("x", (tempC) => toX(tempC, pMax) + 6)
  .attr("y", ih - 8)
  .attr("fill", t.inkSoft)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 5)
  .attr("stroke-linejoin", "round")
  .style("paint-order", "stroke")
  .style("font-size", "13px")
  .text((tempC) => `${tempC}`);

// --- Dry adiabats --------------------------------------------------------------
const dryAdiabatThetas = d3.range(-20, 101, 10);
clipped
  .selectAll("path.dry-adiabat")
  .data(dryAdiabatThetas)
  .join("path")
  .attr("class", "dry-adiabat")
  .attr("d", (theta) => skewLine(dryAdiabatPoints(theta)))
  .attr("fill", "none")
  .attr("stroke", t.palette[3]) // ochre — dry, earth-toned reference lines
  .attr("stroke-width", 1)
  .attr("opacity", 0.55);

// --- Moist adiabats --------------------------------------------------------------
const moistAdiabatStarts = d3.range(-20, 31, 10);
clipped
  .selectAll("path.moist-adiabat")
  .data(moistAdiabatStarts)
  .join("path")
  .attr("class", "moist-adiabat")
  .attr("d", (startTempC) => skewLine(moistAdiabatPoints(startTempC)))
  .attr("fill", "none")
  .attr("stroke", t.palette[1]) // lavender — canonical next slot for abstract reference lines
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "2,4")
  .attr("opacity", 0.7);

// --- Mixing ratio lines --------------------------------------------------------------
const mixingRatios = [1, 2, 4, 7, 10, 16, 24, 32];
clipped
  .selectAll("path.mixing-ratio")
  .data(mixingRatios)
  .join("path")
  .attr("class", "mixing-ratio")
  .attr("d", (w) => skewLine(mixingRatioPoints(w)))
  .attr("fill", "none")
  .attr("stroke", t.palette[5]) // cyan — canonical next slot for abstract reference lines
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,4")
  .attr("opacity", 0.7);
clipped
  .selectAll("text.mixing-ratio-label")
  .data(mixingRatios)
  .join("text")
  .attr("class", "mixing-ratio-label")
  .attr("x", (w) => toX(mixingRatioT(w, P_MIXING_TOP), P_MIXING_TOP))
  .attr("y", toY(P_MIXING_TOP) - 6)
  .attr("text-anchor", "middle")
  .attr("fill", t.palette[5])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 5)
  .attr("stroke-linejoin", "round")
  .style("paint-order", "stroke")
  .style("font-size", "13px")
  .text((w) => `${w}`);

// --- Temperature & dewpoint profiles --------------------------------------------
clipped
  .append("path")
  .attr("d", skewLine(data.map((d) => [d[PRESSURE], d[TEMPERATURE]])))
  .attr("fill", "none")
  .attr("stroke", t.palette[0]) // brand green — ALWAYS the first series
  .attr("stroke-width", 4)
  .attr("stroke-linejoin", "round");

clipped
  .append("path")
  .attr("d", skewLine(data.map((d) => [d[PRESSURE], d[DEWPOINT]])))
  .attr("fill", "none")
  .attr("stroke", t.palette[2]) // blue — dewpoint tracks atmospheric moisture
  .attr("stroke-width", 4)
  .attr("stroke-dasharray", "10,6")
  .attr("stroke-linejoin", "round");

// --- Plot frame ---------------------------------------------------------------
g.append("rect")
  .attr("x", 0)
  .attr("y", 0)
  .attr("width", iw)
  .attr("height", ih)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);

// --- Axis titles ---------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(TEMPERATURE);

g.append("text")
  .attr("transform", `translate(${-104},${ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(PRESSURE);

// --- Legend ---------------------------------------------------------------
const legendItems = [
  { label: "Temperature", color: t.palette[0], dash: null },
  { label: "Dewpoint", color: t.palette[2], dash: "10,6" },
  { label: "Dry adiabat", color: t.palette[3], dash: null },
  { label: "Moist adiabat", color: t.palette[1], dash: "2,4" },
  { label: "Mixing ratio (g/kg)", color: t.palette[5], dash: "6,4" },
];
const legend = g.append("g").attr("transform", `translate(18,18)`);
legend
  .append("rect")
  .attr("width", 240)
  .attr("height", legendItems.length * 30 + 16)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("rx", 6);
const legendRow = legend
  .selectAll("g.legend-row")
  .data(legendItems)
  .join("g")
  .attr("class", "legend-row")
  .attr("transform", (_, i) => `translate(16,${16 + i * 30})`);
legendRow
  .append("line")
  .attr("x1", 0)
  .attr("x2", 28)
  .attr("y1", 0)
  .attr("y2", 0)
  .attr("stroke", (d) => d.color)
  .attr("stroke-width", 3)
  .attr("stroke-dasharray", (d) => d.dash);
legendRow
  .append("text")
  .attr("x", 38)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text((d) => d.label);

// --- Title ---------------------------------------------------------------
// Title fontsize scales linearly off the 67-char baseline (22px default)
// because the descriptive prefix pushes this title past the mandated length.
const titleText = "Radiosonde Sounding · skewt-logp-atmospheric · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * (67 / titleText.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(titleText);
