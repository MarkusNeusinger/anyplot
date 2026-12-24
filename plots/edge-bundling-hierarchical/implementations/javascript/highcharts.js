// anyplot.ai
// edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const BUNDLING = 0.85; // 0 draws straight lines, 1 follows the hierarchy exactly
const GROUP_RADIUS = 0.45; // where a group's control point sits between the center and its leaves
const GAP_SLOTS = 1.5; // empty leaf slots left before each group on the circle
const LABEL_CHAR_PX = 7.4; // average width of one character of a 14 px leaf name

// Columns: set these to your data's column names
const SOURCE = "Source module"; // role: source
const SOURCE_GROUP = "Source group"; // role: source_group
const TARGET = "Target module"; // role: target
const TARGET_GROUP = "Target group"; // role: target_group
const WEIGHT = "Data feeds"; // role: weight

// Data: replace this block with your own records, one object per row
// An invented regional power-system model: which modules feed data to which
const data = (() => {
  let seed = 7;
  const rand = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
  const modules = {
    Weather: ["irradiance", "wind_speed", "air_temp", "cloud_cover", "river_inflow", "snowmelt", "heat_wave_index"],
    Generation: ["solar_pv", "wind_onshore", "wind_offshore", "run_of_river", "reservoir_hydro", "gas_peaker", "biomass_chp", "geothermal"],
    Storage: ["li_ion_battery", "pumped_hydro", "green_hydrogen", "thermal_tank", "flywheel"],
    Grid: ["transmission", "distribution", "interconnector", "substation", "frequency_ctrl", "curtailment", "congestion"],
    Demand: ["households", "heat_pumps", "ev_charging", "industry", "data_centres", "cooling_load", "street_lights"],
    Markets: ["day_ahead", "intraday", "balancing", "capacity_auction", "carbon_price", "ppa_contracts"],
    Emissions: ["co2_intensity", "methane_leak", "avoided_co2", "offset_registry", "net_zero_tracker"],
  };
  // how often each source group feeds each target group (rows: source, columns: target, same order as modules)
  const affinity = {
    Weather: [1, 9, 2, 2, 5, 1, 0],
    Generation: [0, 2, 3, 8, 1, 5, 4],
    Storage: [0, 1, 2, 6, 1, 4, 0],
    Grid: [0, 2, 3, 3, 4, 4, 1],
    Demand: [0, 1, 2, 4, 1, 5, 2],
    Markets: [0, 3, 2, 1, 2, 2, 2],
    Emissions: [0, 1, 0, 0, 0, 3, 1],
  };
  const groups = Object.keys(modules);
  const pick = (weights) => {
    let r = rand() * weights.reduce((a, b) => a + b, 0);
    return weights.findIndex((w) => (r -= w) < 0);
  };
  const rows = [];
  const seen = new Set();
  const sourceShare = groups.map((g) => modules[g].length * 1.5 + affinity[g].reduce((a, b) => a + b, 0));
  while (rows.length < 210) {
    const sg = groups[pick(sourceShare)];
    const tg = groups[pick(affinity[sg])];
    const s = modules[sg][Math.floor(rand() * modules[sg].length)];
    const d = modules[tg][Math.floor(rand() * modules[tg].length)];
    if (s === d || seen.has(s + d)) continue;
    seen.add(s + d);
    const strength = affinity[sg][groups.indexOf(tg)];
    rows.push({ [SOURCE]: s, [SOURCE_GROUP]: sg, [TARGET]: d, [TARGET_GROUP]: tg, [WEIGHT]: 1 + Math.floor(rand() * (1 + strength / 2)) });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const links = data.filter((d) => d[SOURCE] != null && d[TARGET] != null);

// Leaves in order of appearance, each in the group it is first seen with
const leafGroup = new Map();
links.forEach((d) => {
  if (!leafGroup.has(d[SOURCE])) leafGroup.set(d[SOURCE], String(d[SOURCE_GROUP]));
  if (!leafGroup.has(d[TARGET])) leafGroup.set(d[TARGET], String(d[TARGET_GROUP]));
});
const groups = [...new Set(leafGroup.values())];
const leaves = groups.flatMap((g) => [...leafGroup.keys()].filter((leaf) => leafGroup.get(leaf) === g));
const groupColor = new Map(groups.map((g, i) => [g, t.palette[i]]));

// Angles: clockwise from the top, one slot per leaf plus a gap before each group
const slotCount = leaves.length + GAP_SLOTS * groups.length;
const leafAngle = new Map();
let slot = 0;
groups.forEach((g) => {
  slot += GAP_SLOTS / 2;
  leaves.filter((leaf) => leafGroup.get(leaf) === g).forEach((leaf) => leafAngle.set(leaf, Math.PI / 2 - (2 * Math.PI * (slot++ + 0.5)) / slotCount));
  slot += GAP_SLOTS / 2;
});
const groupAngle = new Map(
  groups.map((g) => {
    const angles = leaves.filter((leaf) => leafGroup.get(leaf) === g).map((leaf) => leafAngle.get(leaf));
    return [g, (angles[0] + angles[angles.length - 1]) / 2];
  }),
);
const polar = (r, a) => [r * Math.cos(a), r * Math.sin(a)];
const limit = 1.38; // the axes run from -limit to limit, leaving room for the leaf names
const pxPerUnit = (window.ANYPLOT_SIZE.width - 120) / (2 * limit); // 120 px of left and right margin

// Each link: control points leaf → group → center → group → leaf, straightened by BUNDLING,
// then sampled as a uniform cubic B-spline clamped to both leaves
const weights = links.map((d) => d[WEIGHT]).filter(Number.isFinite);
const [wMin, wMax] = [Math.min(...weights), Math.max(...weights)];
const widthOf = (w) => (Number.isFinite(w) ? 0.8 + (2.6 * (w - wMin)) / (wMax - wMin || 1) : 0.8);
const linkSeries = links.map((d) => {
  const [sg, tg] = [leafGroup.get(d[SOURCE]), leafGroup.get(d[TARGET])];
  const ends = [polar(1, leafAngle.get(d[SOURCE])), polar(1, leafAngle.get(d[TARGET]))];
  const path =
    sg === tg
      ? [ends[0], polar(GROUP_RADIUS * 1.6, groupAngle.get(sg)), ends[1]]
      : [ends[0], polar(GROUP_RADIUS, groupAngle.get(sg)), [0, 0], polar(GROUP_RADIUS, groupAngle.get(tg)), ends[1]];
  const n = path.length - 1;
  const ctrl = path.map(([x, y], i) => [
    BUNDLING * x + (1 - BUNDLING) * (ends[0][0] + (i / n) * (ends[1][0] - ends[0][0])),
    BUNDLING * y + (1 - BUNDLING) * (ends[0][1] + (i / n) * (ends[1][1] - ends[0][1])),
  ]);
  const p = [ctrl[0], ctrl[0], ...ctrl, ctrl[n], ctrl[n]];
  const points = [];
  for (let i = 0; i + 3 < p.length; i++) {
    for (let k = 0; k < 12; k++) {
      const u = k / 12;
      const b = [(1 - u) ** 3 / 6, (3 * u ** 3 - 6 * u ** 2 + 4) / 6, (-3 * u ** 3 + 3 * u ** 2 + 3 * u + 1) / 6, u ** 3 / 6];
      points.push([0, 1].map((c) => b.reduce((sum, bj, j) => sum + bj * p[i + j][c], 0)));
    }
  }
  points.push(ctrl[n]);
  return {
    type: "line",
    linkedTo: `group-${groups.indexOf(sg)}`,
    data: points,
    color: Highcharts.color(groupColor.get(sg)).setOpacity(0.38).get(),
    lineWidth: widthOf(d[WEIGHT]),
    name: `${d[SOURCE]} → ${d[TARGET]}`,
    custom: { weight: d[WEIGHT] },
    zIndex: 1,
  };
});

// Group arcs just outside the leaves; they carry the legend
const arcSeries = groups.map((g, i) => {
  const angles = leaves.filter((leaf) => leafGroup.get(leaf) === g).map((leaf) => leafAngle.get(leaf));
  const half = Math.PI / slotCount;
  const [a0, a1] = [angles[0] + half, angles[angles.length - 1] - half];
  return {
    type: "line",
    id: `group-${i}`,
    name: g,
    color: groupColor.get(g),
    lineWidth: 7,
    zIndex: 3,
    enableMouseTracking: false,
    data: Array.from({ length: 41 }, (_, k) => polar(1.045, a0 + ((a1 - a0) * k) / 40)),
  };
});

// Leaf dots at the link ends, and leaf names rotated along the radius
const leafSeries = {
  type: "scatter",
  name: "Modules",
  showInLegend: false,
  zIndex: 4,
  marker: { radius: 3.5, symbol: "circle", lineWidth: 1, lineColor: t.pageBg },
  tooltip: { pointFormat: "{point.name}" },
  data: leaves.map((leaf) => {
    const [x, y] = polar(1, leafAngle.get(leaf));
    return { x, y, name: leaf, color: groupColor.get(leafGroup.get(leaf)) };
  }),
};
const labelSeries = {
  type: "scatter",
  name: "Module names",
  showInLegend: false,
  enableMouseTracking: false,
  marker: { enabled: false },
  dataLabels: {
    enabled: true,
    allowOverlap: true,
    crop: false,
    overflow: "allow",
    align: "center",
    verticalAlign: "middle",
    x: 0,
    y: 0,
    style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" },
  },
  // Highcharts turns a label about its own center, so each center sits half a label width beyond the arc
  data: leaves.map((leaf) => {
    const a = leafAngle.get(leaf);
    const [x, y] = polar(1.075 + (String(leaf).length * LABEL_CHAR_PX) / 2 / pxPerUnit, a);
    const deg = (-a * 180) / Math.PI;
    return { x, y, dataLabels: { format: leaf, rotation: Math.cos(a) < -1e-9 ? deg + 180 : deg } };
  }),
};

const hiddenAxis = { min: -limit, max: limit, visible: false, startOnTick: false, endOnTick: false, gridLineWidth: 0 };
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 100,
    marginBottom: 20,
    marginLeft: 60,
    marginRight: 60,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "edge-bundling-hierarchical · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${links.length} data links between ${leaves.length} modules of a regional power-system model, bundled by module group`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: hiddenAxis,
  yAxis: { ...hiddenAxis, title: { text: null } },
  legend: {
    floating: true,
    layout: "vertical",
    align: "left",
    verticalAlign: "top",
    x: 10,
    y: 90,
    title: { text: `Module group · line width: ${WEIGHT.toLowerCase()}`, style: { color: t.ink, fontSize: "15px", fontWeight: "600" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "400" },
    itemHoverStyle: { color: t.ink },
    symbolWidth: 28,
    itemMarginBottom: 4,
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink },
    headerFormat: "",
    pointFormatter() {
      return this.series.type === "scatter" ? this.name : `${this.series.name}<br>${WEIGHT}: ${this.series.options.custom.weight}`;
    },
  },
  plotOptions: {
    series: { animation: false, cropThreshold: Infinity, turboThreshold: 0, states: { inactive: { opacity: 0.15 } } },
    line: { marker: { enabled: false }, states: { hover: { lineWidthPlus: 1.5 } } },
  },
  series: [...arcSeries, ...linkSeries, leafSeries, labelSeries],
});
