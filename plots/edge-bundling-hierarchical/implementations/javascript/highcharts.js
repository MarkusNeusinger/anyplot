// anyplot.ai
// edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
// Library: highcharts 13.1.1 | JavaScript 22.24.0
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
// An invented regional power-system model: each link runs from a module to one that needs its output
const data = (() => {
  const modules = {
    Weather: ["irradiance", "wind_speed", "air_temp", "cloud_cover", "river_inflow", "snowmelt", "heat_wave_index"],
    Generation: ["solar_pv", "wind_onshore", "wind_offshore", "run_of_river", "reservoir_hydro", "gas_peaker", "biomass_chp", "geothermal"],
    Storage: ["li_ion_battery", "pumped_hydro", "green_hydrogen", "thermal_tank", "flywheel"],
    Grid: ["transmission", "distribution", "interconnector", "substation", "frequency_ctrl", "curtailment", "congestion"],
    Demand: ["households", "heat_pumps", "ev_charging", "industry", "data_centres", "cooling_load", "street_lights"],
    Markets: ["day_ahead", "intraday", "balancing", "capacity_auction", "carbon_price", "ppa_contracts"],
    Emissions: ["co2_intensity", "methane_leak", "avoided_co2", "offset_registry", "net_zero_tracker"],
  };
  // what each module needs from others: the module that needs the output, and how strongly (1 weak to 5 vital)
  const feeds = {
    irradiance: { solar_pv: 5, thermal_tank: 2, cooling_load: 2, curtailment: 2, households: 1, day_ahead: 1 },
    wind_speed: { wind_onshore: 5, wind_offshore: 5, curtailment: 2, congestion: 2, transmission: 1, day_ahead: 1 },
    air_temp: { heat_pumps: 4, cooling_load: 4, households: 3, thermal_tank: 2, data_centres: 2, gas_peaker: 1, distribution: 1, day_ahead: 1 },
    cloud_cover: { solar_pv: 4, intraday: 2, curtailment: 1, frequency_ctrl: 1 },
    river_inflow: { run_of_river: 5, reservoir_hydro: 4, pumped_hydro: 2 },
    snowmelt: { reservoir_hydro: 4, run_of_river: 3, pumped_hydro: 1 },
    heat_wave_index: { cooling_load: 4, data_centres: 2, households: 2, transmission: 1, interconnector: 1, day_ahead: 1 },
    solar_pv: { distribution: 4, li_ion_battery: 3, intraday: 3, avoided_co2: 3, curtailment: 3, substation: 2 },
    wind_onshore: { transmission: 4, day_ahead: 3, avoided_co2: 3, green_hydrogen: 2, substation: 2, li_ion_battery: 1 },
    wind_offshore: { transmission: 5, interconnector: 3, day_ahead: 3, avoided_co2: 3, green_hydrogen: 3, ppa_contracts: 3, congestion: 2 },
    run_of_river: { transmission: 2, balancing: 2, avoided_co2: 2, frequency_ctrl: 2 },
    reservoir_hydro: { transmission: 3, frequency_ctrl: 3, balancing: 3, pumped_hydro: 2, capacity_auction: 2, avoided_co2: 2 },
    gas_peaker: { co2_intensity: 5, methane_leak: 3, balancing: 3, capacity_auction: 3, carbon_price: 3, frequency_ctrl: 2, substation: 1 },
    biomass_chp: { co2_intensity: 3, thermal_tank: 3, distribution: 2, offset_registry: 2, day_ahead: 1 },
    geothermal: { transmission: 2, thermal_tank: 2, avoided_co2: 2, ppa_contracts: 2, capacity_auction: 1 },
    li_ion_battery: { frequency_ctrl: 4, balancing: 4, intraday: 3, distribution: 2, curtailment: 2, substation: 1 },
    pumped_hydro: { frequency_ctrl: 3, balancing: 3, day_ahead: 2, transmission: 2, capacity_auction: 2 },
    green_hydrogen: { industry: 4, gas_peaker: 3, avoided_co2: 2, balancing: 1, carbon_price: 1 },
    thermal_tank: { heat_pumps: 3, households: 3, industry: 2, distribution: 1 },
    flywheel: { frequency_ctrl: 4, substation: 2, industry: 1 },
    transmission: { day_ahead: 3, congestion: 3, interconnector: 3, substation: 3, industry: 2, data_centres: 2 },
    distribution: { households: 5, ev_charging: 4, heat_pumps: 3, street_lights: 3, cooling_load: 2, substation: 2, industry: 2 },
    interconnector: { day_ahead: 4, intraday: 3, balancing: 2, capacity_auction: 1, carbon_price: 1 },
    substation: { distribution: 4, data_centres: 3, industry: 3, households: 2, street_lights: 2, ev_charging: 2 },
    frequency_ctrl: { balancing: 4, li_ion_battery: 3, flywheel: 3, pumped_hydro: 2, gas_peaker: 2 },
    curtailment: { ppa_contracts: 3, day_ahead: 2, green_hydrogen: 2, li_ion_battery: 2, co2_intensity: 1 },
    congestion: { curtailment: 4, intraday: 3, balancing: 3, day_ahead: 2, capacity_auction: 1 },
    households: { day_ahead: 3, distribution: 3, co2_intensity: 2, transmission: 1 },
    heat_pumps: { distribution: 3, day_ahead: 2, substation: 2, co2_intensity: 1 },
    ev_charging: { distribution: 3, intraday: 3, li_ion_battery: 2, substation: 2, balancing: 1, co2_intensity: 1 },
    industry: { day_ahead: 3, ppa_contracts: 3, co2_intensity: 3, transmission: 2, carbon_price: 2, gas_peaker: 1 },
    data_centres: { ppa_contracts: 4, substation: 3, co2_intensity: 2, offset_registry: 2, day_ahead: 1 },
    cooling_load: { distribution: 3, day_ahead: 2, balancing: 1, substation: 1 },
    street_lights: { distribution: 1, co2_intensity: 1 },
    day_ahead: { gas_peaker: 4, solar_pv: 3, reservoir_hydro: 3, pumped_hydro: 3, wind_onshore: 2, wind_offshore: 2, li_ion_battery: 2, transmission: 2, interconnector: 2, green_hydrogen: 1 },
    intraday: { li_ion_battery: 3, balancing: 3, solar_pv: 2, gas_peaker: 2, congestion: 2, ev_charging: 1, flywheel: 1 },
    balancing: { gas_peaker: 3, li_ion_battery: 3, frequency_ctrl: 3, reservoir_hydro: 2, pumped_hydro: 2 },
    capacity_auction: { gas_peaker: 4, reservoir_hydro: 2, pumped_hydro: 2, li_ion_battery: 2, biomass_chp: 2, geothermal: 1 },
    carbon_price: { co2_intensity: 4, offset_registry: 3, gas_peaker: 3, biomass_chp: 2, industry: 2, green_hydrogen: 2, day_ahead: 2 },
    ppa_contracts: { wind_offshore: 3, solar_pv: 3, wind_onshore: 2, geothermal: 2, avoided_co2: 2, data_centres: 1 },
    co2_intensity: { carbon_price: 4, net_zero_tracker: 4, offset_registry: 2, day_ahead: 1, gas_peaker: 1 },
    methane_leak: { co2_intensity: 4, net_zero_tracker: 2, carbon_price: 1, offset_registry: 1 },
    avoided_co2: { net_zero_tracker: 4, offset_registry: 3, carbon_price: 2, co2_intensity: 1 },
    offset_registry: { net_zero_tracker: 3, carbon_price: 2, co2_intensity: 1 },
    net_zero_tracker: { carbon_price: 2, ppa_contracts: 1, capacity_auction: 1 },
  };
  const groupOf = Object.fromEntries(Object.entries(modules).flatMap(([g, names]) => names.map((m) => [m, g])));
  return Object.entries(feeds).flatMap(([source, needs]) =>
    Object.entries(needs).map(([target, weight]) => ({
      [SOURCE]: source,
      [SOURCE_GROUP]: groupOf[source],
      [TARGET]: target,
      [TARGET_GROUP]: groupOf[target],
      [WEIGHT]: weight,
    })),
  );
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
    title: { text: "Module group · link color = source group<br/>Wider link = more data feeds", style: { color: t.ink, fontSize: "15px", fontWeight: "600" } },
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
