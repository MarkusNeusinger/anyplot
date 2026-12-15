// anyplot.ai
// sn-curve-basic: S-N Curve (Wöhler Curve)
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Constants: material properties of the steel alloy, in MPa
const ULTIMATE_STRENGTH = 620;
const YIELD_STRENGTH = 415;
const ENDURANCE_LIMIT = 180; // asymptote for infinite life
const RUNOUT_CYCLES = 2e7; // test termination: specimens that reach it did not fail

// Columns: set these to your data's column names
const CYCLES = "Cycles to Failure (N)"; // role: cycles
const STRESS = "Stress Amplitude (MPa)"; // role: stress

// Data: replace this block with your own records, one object per row
// Fixed-seed LCG, because the browser has no seeded RNG.
function lcg(seed) {
  let state = seed;
  return function () {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);
// Basquin's law: stress = Sf' * (2N)^b
const SF = 1250; // Sf', MPa
const B = -0.095;
// Eleven stress levels, five specimens each. The top two (480, 450 MPa) sit
// above the yield strength: the low-cycle, plastic region.
const data = [480, 450, 380, 340, 305, 275, 250, 225, 205, 190, 180].flatMap((stress) => {
  const meanCycles = 0.5 * Math.pow(stress / SF, 1 / B);
  return Array.from({ length: 5 }, () => {
    const scatter = 0.6 + rand() * 0.8; // specimen-to-specimen scatter
    return { [CYCLES]: Math.min(Math.round(meanCycles * scatter), RUNOUT_CYCLES), [STRESS]: stress };
  });
});

// Plot: reads only data and the constants above
// Basquin fit: least squares on log(stress) against log(2N), over the failed
// specimens above the endurance limit, floored at the endurance limit.
// A log axis cannot place a missing value, so rows without both values are skipped.
const rows = data.filter((d) => d[CYCLES] != null && d[STRESS] != null);
const failed = rows.filter((d) => d[STRESS] > ENDURANCE_LIMIT && d[CYCLES] < RUNOUT_CYCLES);
const lx = failed.map((d) => Math.log10(2 * d[CYCLES]));
const ly = failed.map((d) => Math.log10(d[STRESS]));
const mean = (v) => v.reduce((a, b) => a + b, 0) / v.length;
const slope =
  lx.reduce((s, x, i) => s + (x - mean(lx)) * (ly[i] - mean(ly)), 0) / lx.reduce((s, x) => s + (x - mean(lx)) ** 2, 0);
const intercept = mean(ly) - slope * mean(lx);

const cyclesMin = Math.min(...rows.map((d) => d[CYCLES]));
const cyclesMax = Math.max(...rows.map((d) => d[CYCLES]));
const xMin = Math.pow(10, Math.floor(Math.log10(cyclesMin)));
const fitCurve = Array.from({ length: 61 }, (_, i) => {
  const cycles = Math.pow(10, Math.log10(xMin) + (i / 60) * (Math.log10(cyclesMax) - Math.log10(xMin)));
  return [cycles, Math.max(Math.pow(10, intercept + slope * Math.log10(2 * cycles)), ENDURANCE_LIMIT)];
});

function formatCycles(value) {
  if (value >= 1e6) return `${value / 1e6}M`;
  if (value >= 1e3) return `${value / 1e3}k`;
  return `${value}`;
}

const referenceLine = (name, value, dashStyle) => ({
  value,
  color: t.ink,
  dashStyle,
  width: 1.5,
  zIndex: 5,
  label: {
    text: `${name} (${value} MPa)`,
    align: "right",
    x: -10,
    y: -6,
    style: { color: t.inkSoft, fontSize: "13px" },
  },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "sn-curve-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "logarithmic",
    title: { text: CYCLES, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return formatCycles(this.value);
      },
    },
    min: xMin,
    max: cyclesMax,
    startOnTick: false,
    endOnTick: false,
  },
  yAxis: {
    type: "logarithmic",
    title: { text: STRESS, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: Math.min(ENDURANCE_LIMIT, ...rows.map((d) => d[STRESS])) * 0.83,
    max: Math.max(ULTIMATE_STRENGTH, ...rows.map((d) => d[STRESS])) * 1.13,
    startOnTick: false,
    endOnTick: false,
    plotLines: [
      referenceLine("Ultimate Strength", ULTIMATE_STRENGTH, "Solid"),
      referenceLine("Yield Strength", YIELD_STRENGTH, "Dash"),
      referenceLine("Endurance Limit", ENDURANCE_LIMIT, "ShortDot"),
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: {
        radius: 4.5,
        fillColor: Highcharts.color(t.palette[0]).setOpacity(0.85).get(),
        lineColor: t.pageBg,
        lineWidth: 1.5,
      },
    },
    line: { marker: { enabled: false }, lineWidth: 2.5 },
  },
  series: [
    {
      name: "Fatigue Test Data",
      type: "scatter",
      data: rows.map((d) => [d[CYCLES], d[STRESS]]),
      color: t.palette[0],
    },
    {
      name: "Basquin Fit (S = Sf'·(2N)^b)",
      type: "line",
      data: fitCurve,
      color: t.palette[1],
    },
  ],
});
