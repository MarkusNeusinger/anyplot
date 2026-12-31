// anyplot.ai
// energy-level-atomic: Atomic Energy Level Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-31

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LEVEL = "Level";  // role: level
const ENERGY = "Energy (eV)";  // role: energy
const TRANSITION_TO = "Transition to";  // role: transition_to
const WAVELENGTH = "Wavelength (nm)";  // role: wavelength

// Data: hydrogen atom (Bohr model, E_n = -13.6/n^2 eV), one row per level and
// per transition that starts at it. Lyman series (to n=1, ultraviolet) and
// Balmer series (to n=2, visible), wavelengths from the hydrogen line tables.
const data = [
  { [LEVEL]: "n = 1", [ENERGY]: -13.6, [TRANSITION_TO]: null, [WAVELENGTH]: null },
  { [LEVEL]: "n = 2", [ENERGY]: -3.4, [TRANSITION_TO]: "n = 1", [WAVELENGTH]: 121.6 },
  { [LEVEL]: "n = 3", [ENERGY]: -1.51, [TRANSITION_TO]: "n = 1", [WAVELENGTH]: 102.6 },
  { [LEVEL]: "n = 4", [ENERGY]: -0.85, [TRANSITION_TO]: "n = 1", [WAVELENGTH]: 97.3 },
  { [LEVEL]: "n = 3", [ENERGY]: -1.51, [TRANSITION_TO]: "n = 2", [WAVELENGTH]: 656.3 },
  { [LEVEL]: "n = 4", [ENERGY]: -0.85, [TRANSITION_TO]: "n = 2", [WAVELENGTH]: 486.1 },
  { [LEVEL]: "n = 5", [ENERGY]: -0.54, [TRANSITION_TO]: "n = 2", [WAVELENGTH]: 434.0 },
  { [LEVEL]: "n = 6", [ENERGY]: -0.38, [TRANSITION_TO]: null, [WAVELENGTH]: null },
];

// Plot: energy axis on the square root of the binding energy, so the gaps shrink
// toward the ionization limit; a table with energies above 0 gets a linear axis.
const LEVELS = [...new Map(data.filter((d) => d[ENERGY] != null).map((d) => [d[LEVEL], d[ENERGY]]))]
  .map(([name, energy]) => ({ name, energy }))
  .sort((a, b) => a.energy - b.energy);
const SQRT_SCALE = LEVELS.every((l) => l.energy <= 0);
const pos = (e) => (SQRT_SCALE ? -Math.sqrt(-e) : e);
const POS_BY_LEVEL = Object.fromEntries(LEVELS.map((l) => [l.name, pos(l.energy)]));
const LEVEL_X0 = 1;
const LEVEL_X1 = 9;
const Y_LOW = pos(LEVELS[0].energy);
const Y_HIGH = SQRT_SCALE ? 0 : pos(LEVELS[LEVELS.length - 1].energy);
const Y_PAD = 0.12 * (Y_HIGH - Y_LOW);
const Y_MIN = Y_LOW - Y_PAD;
const Y_MAX = Y_HIGH + 2 * Y_PAD;
const LABEL_LIFT = 0.032 * (Y_MAX - Y_MIN); // wavelength label sits just above the lower level

// Arrows are spread out horizontally, grouped by the level they run to.
const arrowRows = data.filter((d) => d[TRANSITION_TO] != null && d[WAVELENGTH] != null && d[LEVEL] in POS_BY_LEVEL && d[TRANSITION_TO] in POS_BY_LEVEL);
const targets = [...new Set(arrowRows.map((d) => d[TRANSITION_TO]))];
const TRANSITIONS = arrowRows.map((d, k) => ({
  from: d[LEVEL],
  to: d[TRANSITION_TO],
  x: LEVEL_X0 + 1 + k + 0.5 * targets.indexOf(d[TRANSITION_TO]),
  wavelength: d[WAVELENGTH],
  name: `${d[LEVEL]} → ${d[TRANSITION_TO]}`,
}));
const WAVELENGTHS = data.filter((d) => d[WAVELENGTH] != null).map((d) => d[WAVELENGTH]);

// Ticks stand at the true energies of the levels (and 0 eV at the limit).
const TICKS = [...LEVELS.map((l) => [pos(l.energy), `${l.energy.toFixed(2)} eV`]), ...(SQRT_SCALE ? [[0, "0 eV"]] : [])];

// Imprint sequential ramp (marks stops), sampled at 256 even steps for visualMap.
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

// --- Init --------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option --------------------------------------------------------------
const title = "Hydrogen Atom Energy Levels · energy-level-atomic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  tooltip: { trigger: "item", confine: true },
  grid: { left: 140, right: 230, top: 120, bottom: 60 },
  xAxis: { type: "value", min: 0, max: 11, show: false },
  yAxis: {
    type: "value",
    min: Y_MIN,
    max: Y_MAX,
    name: SQRT_SCALE ? `${ENERGY}, square-root scale` : ENERGY,
    nameLocation: "middle",
    nameGap: 90,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, customValues: TICKS.map((k) => k[0]), formatter: (value) => (TICKS.find((k) => Math.abs(k[0] - value) < 1e-9) || [0, ""])[1] },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    axisTick: { show: true, customValues: TICKS.map((k) => k[0]), lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  visualMap: {
    show: true,
    min: Math.min(...WAVELENGTHS),
    max: Math.max(...WAVELENGTHS),
    seriesIndex: 3,
    orient: "vertical",
    right: 70,
    top: 360,
    itemWidth: 16,
    itemHeight: 220,
    text: [`${Math.max(...WAVELENGTHS).toFixed(0)} nm (visible)`, `${Math.min(...WAVELENGTHS).toFixed(0)} nm (UV)`],
    textGap: 14,
    textStyle: { color: t.inkSoft, fontSize: 13 },
    inRange: { color: ramp },
    calculable: false,
    hoverLink: false,
  },
  graphic: [
    {
      type: "text",
      right: 82,
      top: 336,
      style: { text: "Wavelength", fill: t.inkSoft, fontSize: 14, fontWeight: "bold" },
    },
  ],
  series: [
    {
      // Energy level lines — structural reference elements, theme ink.
      name: "Energy levels",
      type: "lines",
      coordinateSystem: "cartesian2d",
      silent: true,
      z: 2,
      lineStyle: { color: t.ink, width: 3, opacity: 1 },
      label: {
        show: true,
        position: "end",
        align: "left",
        distance: 8,
        color: t.ink,
        fontSize: 16,
        formatter: (params) => params.data.name,
      },
      data: LEVELS.map((l) => ({
        coords: [
          [LEVEL_X0, pos(l.energy)],
          [LEVEL_X1, pos(l.energy)],
        ],
        name: l.name,
      })),
    },
    {
      // Convergence marker — many closely-spaced levels omitted for clarity.
      name: "Convergence",
      type: "scatter",
      coordinateSystem: "cartesian2d",
      silent: true,
      symbolSize: 0,
      label: {
        show: true,
        position: "right",
        color: t.inkSoft,
        fontSize: 15,
        formatter: "⋮  levels converge as n → ∞",
      },
      data: [{ value: [LEVEL_X0, (Y_HIGH + pos(LEVELS[LEVELS.length - 1].energy)) / 2] }],
    },
    {
      // Ionization limit — dashed reference line at E = 0 (square-root scale only).
      name: "Ionization limit",
      type: "lines",
      coordinateSystem: "cartesian2d",
      silent: true,
      z: 2,
      lineStyle: { color: t.inkSoft, width: 2, type: "dashed", opacity: 1 },
      label: {
        show: true,
        position: "end",
        align: "left",
        distance: 8,
        color: t.inkSoft,
        fontSize: 15,
        formatter: "Ionization limit (0 eV)",
      },
      data: [
        {
          coords: [
            [LEVEL_X0, 0],
            [LEVEL_X1, 0],
          ],
        },
      ].slice(0, SQRT_SCALE ? 1 : 0),
    },
    {
      // Transitions — downward arrows, colored by wavelength (imprint_seq).
      name: "Transitions",
      type: "lines",
      coordinateSystem: "cartesian2d",
      z: 3,
      symbol: ["none", "arrow"],
      symbolSize: [0, 16],
      lineStyle: { width: 3, opacity: 0.9 },
      tooltip: {
        formatter: (params) => `${params.data.name} (${params.value.toFixed(1)} nm)`,
      },
      data: TRANSITIONS.map((tr) => ({
        coords: [
          [tr.x, POS_BY_LEVEL[tr.from]],
          [tr.x, POS_BY_LEVEL[tr.to]],
        ],
        value: tr.wavelength,
        name: tr.name,
        from: tr.from,
        to: tr.to,
      })),
    },
    {
      // Wavelength labels — offset beside each arrow (not rotated onto it).
      name: "Transition labels",
      type: "scatter",
      coordinateSystem: "cartesian2d",
      silent: true,
      symbolSize: 0,
      label: {
        show: true,
        position: "right",
        color: t.inkSoft,
        fontSize: 13,
        formatter: (params) => `${params.data.wavelength.toFixed(0)} nm`,
      },
      data: TRANSITIONS.map((tr) => ({
        value: [tr.x, POS_BY_LEVEL[tr.to] + LABEL_LIFT],
        wavelength: tr.wavelength,
      })),
    },
  ],
});
