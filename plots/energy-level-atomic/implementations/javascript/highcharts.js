// anyplot.ai
// energy-level-atomic: Atomic Energy Level Diagram
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-25
const t = window.ANYPLOT_TOKENS;

// Constants
const IONIZATION_EV = 0; // the ionization limit sits at zero binding energy
const SERIES_NAMES = { "n = 1": "Lyman", "n = 2": "Balmer", "n = 3": "Paschen" }; // spectral series named by their lower level
const ABSORPTION = "Absorption"; // series key and legend name of upward transitions
const SERIES_SHORT = { Lyman: "Ly", Balmer: "Hα", Paschen: "Pa" };
// Schematic layout (horizontal position is layout, not data)
const LEVEL_X0 = 0.6;
const LEVEL_X1 = 5.6;
const ARROW_X0 = 7.0;
const ARROW_STEP = 1.0;
const FAMILY_GAP = 0.2;
// Schematic energy axis: logarithmic compression that keeps the converging
// upper levels apart; the lowest level lands Y_SPAN below the ionization limit.
const Y_SPAN = 10.6;
const COMPRESS_E0 = 0.05;

// Columns: set these to your data's column names
const LEVEL = "Level"; // role: level
const ENERGY = "Energy (eV)"; // role: energy
const TRANSITION_TO = "Transition to"; // role: transition_to
const WAVELENGTH = "Wavelength (nm)"; // role: wavelength

// Data: hydrogen atom, E_n = -13.6 / n^2 eV; one row per level and transition
const data = [
  { [LEVEL]: "n = 1", [ENERGY]: -13.6, [TRANSITION_TO]: "n = 3", [WAVELENGTH]: 102.6 },
  { [LEVEL]: "n = 2", [ENERGY]: -3.4, [TRANSITION_TO]: "n = 1", [WAVELENGTH]: 121.6 },
  { [LEVEL]: "n = 3", [ENERGY]: -1.51, [TRANSITION_TO]: "n = 1", [WAVELENGTH]: 102.6 },
  { [LEVEL]: "n = 3", [ENERGY]: -1.51, [TRANSITION_TO]: "n = 2", [WAVELENGTH]: 656.3 },
  { [LEVEL]: "n = 4", [ENERGY]: -0.85, [TRANSITION_TO]: "n = 2", [WAVELENGTH]: 486.1 },
  { [LEVEL]: "n = 4", [ENERGY]: -0.85, [TRANSITION_TO]: "n = 3", [WAVELENGTH]: 1875 },
  { [LEVEL]: "n = 5", [ENERGY]: -0.54, [TRANSITION_TO]: null, [WAVELENGTH]: null },
  { [LEVEL]: "n = 6", [ENERGY]: -0.38, [TRANSITION_TO]: null, [WAVELENGTH]: null },
];

// Plot: reads only data and the constants above
const levels = [];
data.forEach((d) => {
  if (d[ENERGY] != null && !levels.some((l) => l.name === d[LEVEL])) {
    levels.push({ name: d[LEVEL], energy: d[ENERGY] });
  }
});
const lowest = Math.min(...levels.map((l) => l.energy));
const compress = (e) =>
  -Y_SPAN *
  (Math.log(1 + Math.abs(e - IONIZATION_EV) / COMPRESS_E0) /
    Math.log(1 + Math.abs(lowest - IONIZATION_EV) / COMPRESS_E0));
levels.forEach((l) => {
  l.y = compress(l.energy);
});
const levelOf = (name) => levels.find((l) => l.name === name);

// Transitions between known levels, grouped into families
const transitions = data
  .filter((d) => d[TRANSITION_TO] != null && levelOf(d[LEVEL]) && levelOf(d[TRANSITION_TO]))
  .map((d) => {
    const from = levelOf(d[LEVEL]);
    const to = levelOf(d[TRANSITION_TO]);
    const emission = to.energy < from.energy;
    return { from, to, emission, wavelength: d[WAVELENGTH], key: emission ? to.name : ABSORPTION };
  });
const keys = [...new Set(transitions.map((tr) => tr.key))].sort((a, b) => {
  const rank = (k) => (k === ABSORPTION ? Infinity : levelOf(k).energy);
  return rank(a) - rank(b);
});
// Emission into the lowest level with the longest wavelength is the series' first (alpha) line
const alphaTr = transitions
  .filter((tr) => tr.emission && tr.to.energy === lowest && tr.wavelength != null)
  .sort((a, b) => b.wavelength - a.wavelength)[0];

let slot = 0;
const transitionSeries = keys.map((key, fi) => {
  const members = transitions.filter((tr) => tr.key === key);
  const seriesName = SERIES_NAMES[key] ?? key;
  const points = [];
  members.forEach((tr, i) => {
    const x = ARROW_X0 + slot * ARROW_STEP + fi * FAMILY_GAP;
    slot += 1;
    const isAlpha = tr === alphaTr;
    const wl = tr.wavelength != null ? `${tr.wavelength} nm` : "";
    const label = isAlpha ? `<b>${wl} (${SERIES_SHORT[seriesName] ?? seriesName}-α)</b>` : wl;
    const topIsFrom = tr.from.y > tr.to.y;
    points.push(
      {
        x,
        y: tr.from.y,
        marker: { enabled: false },
        dataLabels: { enabled: topIsFrom, custom: { label } },
      },
      {
        x,
        y: tr.to.y,
        marker: {
          enabled: true,
          symbol: tr.emission ? "triangle-down" : "triangle",
          radius: isAlpha ? 12 : 9,
          fillColor: t.palette[fi],
          lineWidth: 0,
        },
        dataLabels: { enabled: !topIsFrom, custom: { label } },
      },
    );
    if (i < members.length - 1) points.push({ x, y: null });
  });
  return {
    type: "line",
    name: key === ABSORPTION ? ABSORPTION : `${seriesName} series (→ ${key}, emission)`,
    color: t.palette[fi],
    dashStyle: key === ABSORPTION ? "ShortDash" : "Solid",
    lineWidth: 3,
    marker: { enabled: false },
    dataLabels: {
      formatter: function () {
        return this.point.options.dataLabels?.custom?.label ?? "";
      },
      rotation: -90,
      align: "left",
      x: 10,
      y: 0,
      style: { color: t.inkSoft, fontSize: "14px", textOutline: "none" },
    },
    data: points,
  };
});
const lastX = ARROW_X0 + Math.max(slot - 1, 0) * ARROW_STEP + Math.max(keys.length - 1, 0) * FAMILY_GAP;

// Level lines: structural reference elements drawn in the ink tone
const levelSeries = levels.map((lvl) => ({
  type: "line",
  name: lvl.name,
  color: t.ink,
  lineWidth: 3,
  showInLegend: false,
  enableMouseTracking: false,
  marker: { enabled: false },
  data: [
    { x: LEVEL_X0, y: lvl.y },
    {
      x: LEVEL_X1,
      y: lvl.y,
      dataLabels: {
        enabled: true,
        format: `${lvl.name}  (${lvl.energy.toFixed(2)} eV)`,
        align: "left",
        x: 10,
        style: { color: t.ink, fontSize: "14px", textOutline: "none" },
      },
    },
  ],
}));

const ionizationSeries = {
  type: "line",
  name: "Ionization limit",
  color: t.ink,
  dashStyle: "Dash",
  lineWidth: 2,
  showInLegend: false,
  enableMouseTracking: false,
  marker: { enabled: false },
  data: [
    { x: LEVEL_X0, y: 0 },
    {
      x: LEVEL_X1,
      y: 0,
      dataLabels: {
        enabled: true,
        format: `Ionization limit (${IONIZATION_EV} eV)`,
        align: "left",
        x: 10,
        style: { color: t.inkSoft, fontSize: "14px", textOutline: "none" },
      },
    },
  ],
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [20, 60, 20, 20],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "energy-level-atomic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Hydrogen atom: quantized energy levels (axis compressed schematically near the ionization limit — see eV labels) and spectral transitions",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: 0,
    max: lastX + 1.8,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  yAxis: {
    min: Math.min(...levels.map((l) => l.y)) - 1,
    max: Y_SPAN * 0.12,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    title: {
      text: `${ENERGY.replace(")", ", increasing ↑, non-linear scale)")}`,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    labels: { enabled: false },
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false } } },
  },
  series: [...levelSeries, ionizationSeries, ...transitionSeries],
});
