// anyplot.ai
// energy-level-atomic: Atomic Energy Level Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Constants: layout choices, not data
const LEVEL_X0 = 0.2; // left end of every level line (schematic x)
const FIRST_ARROW_X = 1.2; // x of the first transition arrow
const ARROW_GAP = 1; // horizontal spacing between arrows
const LINE_OVERHANG = 0.9; // level lines run this far past the last arrow
const LINE_END_SHARE = 0.85; // level lines end at this share of the plot width
const COMPRESSION = 0.45; // exponent of the schematic energy scale
const FOCAL_WAVELENGTH = 121.6; // Lyman-alpha, drawn bolder than the rest
// Imprint palette position and spectral region by wavelength band (nm)
const REGIONS = [
  { upTo: 200, name: "Lyman series, UV", color: t.palette[0] },
  { upTo: 1000, name: "Balmer series, visible", color: t.palette[1] },
  { upTo: Infinity, name: "Paschen series, infrared", color: t.palette[2] },
];

// Columns: set these to your data's column names
const LEVEL = "level"; // role: level
const ENERGY = "energy"; // role: energy
const TRANSITION_TO = "transition_to"; // role: transition_to
const WAVELENGTH = "wavelength"; // role: wavelength

// Data: hydrogen atom energy levels (E_n = -13.6 / n^2 eV), one row per level
// and transition.
const data = [
  { [LEVEL]: "n=1", [ENERGY]: -13.6, [TRANSITION_TO]: "n=3", [WAVELENGTH]: 102.6 },
  { [LEVEL]: "n=2", [ENERGY]: -3.4, [TRANSITION_TO]: "n=1", [WAVELENGTH]: 121.6 },
  { [LEVEL]: "n=3", [ENERGY]: -1.51, [TRANSITION_TO]: "n=1", [WAVELENGTH]: 102.6 },
  { [LEVEL]: "n=3", [ENERGY]: -1.51, [TRANSITION_TO]: "n=2", [WAVELENGTH]: 656.3 },
  { [LEVEL]: "n=4", [ENERGY]: -0.85, [TRANSITION_TO]: "n=2", [WAVELENGTH]: 486.1 },
  { [LEVEL]: "n=4", [ENERGY]: -0.85, [TRANSITION_TO]: "n=3", [WAVELENGTH]: 1875 },
  { [LEVEL]: "n=5", [ENERGY]: -0.54, [TRANSITION_TO]: null, [WAVELENGTH]: null },
  { [LEVEL]: "n=6", [ENERGY]: -0.38, [TRANSITION_TO]: null, [WAVELENGTH]: null },
];

// Plot: reads only data and the constants above
// Schematic height: the upper levels sit within ~1 eV of each other, so a
// power law compresses the scale while keeping the order and the convergence
// toward the ionization limit (0 eV).
const PLOT_POS = "pos";
const levels = [...new Map(data.map((d) => [d[LEVEL], d])).values()].map((d) => ({
  ...d,
  [PLOT_POS]: -Math.pow(Math.abs(d[ENERGY]), COMPRESSION),
}));
const posOf = (level) => levels.find((l) => l[LEVEL] === level)?.[PLOT_POS];
const energyOf = (level) => levels.find((l) => l[LEVEL] === level)[ENERGY];
const regionOf = (nm) => REGIONS.find((r) => nm < r.upTo);

// Transitions: emission (arrow down) first, absorption (arrow up) last, each
// group ordered by spectral region, so the arrows of one series sit together.
const transitions = data
  .filter((d) => d[TRANSITION_TO] != null && posOf(d[TRANSITION_TO]) != null)
  .map((d) => ({
    from: posOf(d[LEVEL]),
    to: posOf(d[TRANSITION_TO]),
    nm: d[WAVELENGTH],
    region: regionOf(d[WAVELENGTH]),
  }))
  .map((tr) => ({ ...tr, emission: tr.to < tr.from }))
  .sort((a, b) =>
    a.emission !== b.emission
      ? b.emission - a.emission
      : REGIONS.indexOf(a.region) - REGIONS.indexOf(b.region)
  );
transitions.forEach((tr, i) => {
  tr.x = FIRST_ARROW_X + i * ARROW_GAP;
});

// Level lines run under every arrow and end just right of the last one; the
// level names sit right of the line ends, in the remaining share of the width.
const LEVEL_X1 = FIRST_ARROW_X + Math.max(transitions.length - 1, 0) * ARROW_GAP + LINE_OVERHANG;

// Arrowhead symbols whose tip sits exactly on the point (the built-in triangles
// are centered on it), so each arrow ends on the level it points to.
Highcharts.SVGRenderer.prototype.symbols.tipDown = (x, y, w, h) => [
  ["M", x, y - h / 2],
  ["L", x + w, y - h / 2],
  ["L", x + w / 2, y + h / 2],
  ["Z"],
];
Highcharts.SVGRenderer.prototype.symbols.tipUp = (x, y, w, h) => [
  ["M", x, y + (3 * h) / 2],
  ["L", x + w, y + (3 * h) / 2],
  ["L", x + w / 2, y + h / 2],
  ["Z"],
];

// One line series per spectral region and direction; a null point between two
// transitions keeps their segments apart. The marker on the target point is
// the arrowhead. Color follows the wavelength's region, the dash the direction.
const families = [];
transitions.forEach((tr) => {
  const name = `${tr.region.name} (${tr.emission ? "emission" : "absorption"})`;
  let family = families.find((f) => f.name === name);
  if (!family) {
    family = { name, region: tr.region, emission: tr.emission, items: [] };
    families.push(family);
  }
  family.items.push(tr);
});

const transitionSeries = families.map((family) => {
  const points = [];
  family.items.forEach((tr, i) => {
    const focal = tr.nm === FOCAL_WAVELENGTH;
    const label = focal ? `<b>${tr.nm} nm (Ly-α)</b>` : `${tr.nm} nm`;
    const low = Math.min(tr.from, tr.to);
    const radius = focal ? 12 : 9;
    // Label stands horizontally right of the arrow, just above its lower level.
    const labelOptions = (enabled) => ({ enabled, x: radius + 4, custom: { label } });
    points.push(
      {
        x: tr.x,
        y: tr.from,
        nm: tr.nm,
        marker: { enabled: false },
        dataLabels: labelOptions(tr.from === low),
      },
      {
        x: tr.x,
        y: tr.to,
        nm: tr.nm,
        marker: {
          enabled: true,
          symbol: tr.emission ? "tipDown" : "tipUp",
          radius,
          fillColor: family.region.color,
          lineWidth: 0,
        },
        dataLabels: labelOptions(tr.to === low),
      }
    );
    if (i < family.items.length - 1) points.push({ x: tr.x, y: null });
  });
  return {
    type: "line",
    name: family.name,
    color: family.region.color,
    dashStyle: family.emission ? "Solid" : "ShortDash",
    lineWidth: 3,
    marker: { enabled: false },
    dataLabels: {
      formatter: function () {
        const custom = this.point.options.dataLabels?.custom;
        return custom ? custom.label : "";
      },
      align: "left",
      verticalAlign: "bottom",
      y: -5,
      allowOverlap: true,
      crop: false,
      overflow: "allow",
      style: { color: t.inkSoft, fontSize: "13px", textOutline: "none" },
    },
    data: points,
  };
});

// Level lines: structural reference elements drawn in the ink tone.
const levelSeries = levels.map((lvl) => ({
  type: "line",
  name: lvl[LEVEL],
  color: t.ink,
  lineWidth: 3,
  showInLegend: false,
  enableMouseTracking: false,
  marker: { enabled: false },
  data: [
    { x: LEVEL_X0, y: lvl[PLOT_POS] },
    {
      x: LEVEL_X1,
      y: lvl[PLOT_POS],
      dataLabels: {
        enabled: true,
        format: `${String(lvl[LEVEL]).replace("=", " = ")}  (${Number(lvl[ENERGY]).toFixed(2)} eV)`,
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
        format: "Ionization limit (0 eV)",
        align: "left",
        x: 10,
        style: { color: t.inkSoft, fontSize: "14px", textOutline: "none" },
      },
    },
  ],
};

// Axis ticks sit at the level positions and read their true energy in eV.
const levelPositions = levels.map((l) => l[PLOT_POS]);
const yMin = Math.min(...levelPositions) * 1.05;
const yMax = -yMin * 0.08;
const xMax = LEVEL_X1 / LINE_END_SHARE;
const tickEnergy = (pos) => {
  if (pos === 0) return "0 (ionization)";
  const lvl = levels.find((l) => l[PLOT_POS] === pos);
  return lvl ? energyOf(lvl[LEVEL]).toFixed(2) : "";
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
    text: "Hydrogen atom: quantized energy levels (axis compressed schematically near the ionization limit — read the eV ticks) and spectral transitions",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: 0,
    max: xMax,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  yAxis: {
    min: yMin,
    max: yMax,
    startOnTick: false,
    endOnTick: false,
    tickPositions: [...levelPositions, 0],
    lineWidth: 1,
    lineColor: t.inkSoft,
    tickWidth: 1,
    tickLength: 6,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    title: {
      text: "Energy (eV, increasing ↑, non-linear scale)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return tickEnergy(this.value);
      },
    },
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    followPointer: true,
    formatter: function () {
      return `<b>${this.series.name}</b><br/>Wavelength: ${this.point.options.nm} nm`;
    },
  },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false } } },
  },
  series: [...levelSeries, ionizationSeries, ...transitionSeries],
});
