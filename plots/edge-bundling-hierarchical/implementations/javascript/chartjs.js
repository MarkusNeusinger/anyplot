// anyplot.ai
// edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
// link opacity as a hex alpha suffix; the dark page needs a little more to keep the blue and red bundles visible
const LINK_ALPHA = window.ANYPLOT_THEME === "dark" ? "8C" : "66";

// Constants
const BUNDLING = 0.85; // 0 draws straight lines, 1 follows the hierarchy fully
const GROUP_RADIUS = 0.55; // where a group's control point sits between the circle and the center
const GAP_SLOTS = 1.5; // empty leaf slots between two neighbouring groups

// Columns: set these to your data's column names
const SOURCE = "Source field"; // role: source
const SOURCE_GROUP = "Source component"; // role: source_group
const TARGET = "Target field"; // role: target
const TARGET_GROUP = "Target component"; // role: target_group
const WEIGHT = "Exchanges per model hour"; // role: weight

// Data: replace this block with your own records, one object per row
// An invented coupled ocean-atmosphere model: which field acts on which, and how tightly
const data = (() => {
  const components = {
    Atmosphere: ["air_temp", "humidity", "precip", "wind_u", "wind_v", "sw_radiation", "lw_radiation", "sea_level_press", "cloud_cover"],
    Biogeochemistry: ["phytoplankton", "nitrate", "dissolved_co2", "oxygen", "chlorophyll", "detritus", "alkalinity"],
    Ocean: ["sst", "salinity", "mixed_layer", "surface_current", "heat_flux", "freshwater_flux", "sea_surface_height", "upwelling"],
    "Land surface": ["soil_moisture", "runoff", "snow_cover", "albedo", "evapotranspiration", "dust_flux", "river_discharge"],
    "Ocean waves": ["wave_height", "wave_period", "stokes_drift", "whitecap_frac", "wave_stress", "wave_direction"],
    "Sea ice": ["ice_conc", "ice_thickness", "ice_drift", "brine_flux", "melt_ponds", "snow_on_ice"],
  };
  // each field with the fields it physically acts on and the closeness of that coupling (1 loose, 6 tight)
  const acts = {
    air_temp: [["humidity", 4], ["sea_level_press", 2], ["heat_flux", 5], ["snow_cover", 4], ["evapotranspiration", 3], ["ice_thickness", 4], ["melt_ponds", 4], ["snow_on_ice", 2], ["dissolved_co2", 2]],
    humidity: [["cloud_cover", 5], ["precip", 3], ["heat_flux", 3], ["evapotranspiration", 2]],
    precip: [["freshwater_flux", 6], ["soil_moisture", 5], ["runoff", 4], ["snow_cover", 3], ["snow_on_ice", 3]],
    wind_u: [["surface_current", 5], ["mixed_layer", 4], ["upwelling", 3], ["heat_flux", 3], ["sea_surface_height", 2], ["dust_flux", 3], ["dissolved_co2", 3], ["wave_height", 6], ["wave_stress", 5], ["whitecap_frac", 4], ["wave_period", 3], ["ice_drift", 4]],
    wind_v: [["surface_current", 5], ["mixed_layer", 4], ["upwelling", 3], ["dust_flux", 2], ["oxygen", 2], ["wave_height", 5], ["wave_direction", 4], ["whitecap_frac", 3], ["ice_drift", 4]],
    sw_radiation: [["air_temp", 3], ["sst", 6], ["evapotranspiration", 4], ["phytoplankton", 5], ["melt_ponds", 4]],
    lw_radiation: [["air_temp", 3], ["sst", 3], ["ice_conc", 2]],
    sea_level_press: [["wind_u", 5], ["wind_v", 5], ["sea_surface_height", 2]],
    cloud_cover: [["sw_radiation", 6], ["lw_radiation", 4], ["precip", 5]],
    phytoplankton: [["chlorophyll", 6], ["detritus", 5], ["oxygen", 5], ["dissolved_co2", 5], ["alkalinity", 2], ["cloud_cover", 1]],
    nitrate: [["phytoplankton", 6]],
    dissolved_co2: [["alkalinity", 3], ["phytoplankton", 2], ["lw_radiation", 3], ["air_temp", 2]],
    oxygen: [["detritus", 2]],
    chlorophyll: [["sst", 3], ["mixed_layer", 2]],
    detritus: [["nitrate", 4], ["oxygen", 3], ["dissolved_co2", 3]],
    alkalinity: [["dissolved_co2", 3]],
    sst: [["air_temp", 5], ["humidity", 4], ["cloud_cover", 3], ["precip", 3], ["sea_level_press", 2], ["mixed_layer", 4], ["phytoplankton", 3], ["oxygen", 3], ["dissolved_co2", 4], ["ice_conc", 5], ["ice_thickness", 4]],
    salinity: [["mixed_layer", 4], ["surface_current", 3], ["sea_surface_height", 3], ["upwelling", 2], ["alkalinity", 3], ["dissolved_co2", 2]],
    mixed_layer: [["sst", 4], ["salinity", 2], ["nitrate", 4], ["phytoplankton", 4], ["oxygen", 3], ["ice_thickness", 2]],
    surface_current: [["sst", 3], ["sea_surface_height", 3], ["upwelling", 3], ["phytoplankton", 2], ["wave_direction", 2], ["wave_period", 2], ["wave_height", 2], ["ice_drift", 5], ["ice_conc", 2]],
    heat_flux: [["sst", 6], ["air_temp", 4], ["humidity", 3], ["ice_thickness", 4]],
    freshwater_flux: [["salinity", 6]],
    sea_surface_height: [["surface_current", 4], ["wave_height", 1], ["river_discharge", 1]],
    upwelling: [["sst", 4], ["nitrate", 5], ["ice_conc", 2]],
    soil_moisture: [["evapotranspiration", 5], ["runoff", 4], ["dust_flux", 3], ["air_temp", 2]],
    runoff: [["river_discharge", 6], ["freshwater_flux", 3]],
    snow_cover: [["albedo", 6], ["runoff", 4], ["soil_moisture", 3], ["air_temp", 3]],
    albedo: [["air_temp", 4], ["sw_radiation", 2]],
    evapotranspiration: [["humidity", 5], ["soil_moisture", 3], ["cloud_cover", 2]],
    dust_flux: [["sw_radiation", 3], ["cloud_cover", 2], ["phytoplankton", 3]],
    river_discharge: [["freshwater_flux", 5], ["salinity", 4], ["nitrate", 3], ["surface_current", 1], ["sst", 1]],
    wave_height: [["stokes_drift", 5], ["whitecap_frac", 5], ["mixed_layer", 5], ["ice_conc", 3], ["ice_drift", 2]],
    wave_period: [["stokes_drift", 5]],
    stokes_drift: [["surface_current", 4]],
    whitecap_frac: [["wave_stress", 2], ["mixed_layer", 3], ["dissolved_co2", 4], ["oxygen", 3], ["heat_flux", 2], ["humidity", 2]],
    wave_stress: [["wave_height", 3], ["surface_current", 4], ["mixed_layer", 3], ["wind_u", 3], ["wind_v", 2], ["ice_drift", 2]],
    wave_direction: [["stokes_drift", 3]],
    ice_conc: [["ice_thickness", 3], ["melt_ponds", 2], ["heat_flux", 5], ["freshwater_flux", 4], ["sst", 3], ["air_temp", 4], ["humidity", 2], ["sea_level_press", 1], ["phytoplankton", 2]],
    ice_thickness: [["brine_flux", 4], ["heat_flux", 3]],
    ice_drift: [["ice_conc", 4], ["ice_thickness", 4], ["freshwater_flux", 3]],
    brine_flux: [["salinity", 6], ["mixed_layer", 5]],
    melt_ponds: [["ice_thickness", 3], ["freshwater_flux", 2], ["phytoplankton", 2]],
    snow_on_ice: [["ice_thickness", 3], ["melt_ponds", 3]],
  };
  const names = Object.keys(components);
  const groupOf = new Map(names.flatMap((g) => components[g].map((leaf) => [leaf, g])));
  const leaves = names.flatMap((g) => components[g]);
  return leaves.flatMap((s) =>
    acts[s].map(([d, w]) => ({
      [SOURCE]: s,
      [SOURCE_GROUP]: groupOf.get(s),
      [TARGET]: d,
      [TARGET_GROUP]: groupOf.get(d),
      [WEIGHT]: w,
    })),
  );
})();

// Plot: reads only data and the constants above
const links = data.filter((d) => [SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP].every((k) => d[k] != null));
const groups = [...new Set([...links.map((d) => d[SOURCE_GROUP]), ...links.map((d) => d[TARGET_GROUP])])];
const leafGroup = new Map();
links.forEach((d) => {
  if (!leafGroup.has(d[SOURCE])) leafGroup.set(d[SOURCE], d[SOURCE_GROUP]);
  if (!leafGroup.has(d[TARGET])) leafGroup.set(d[TARGET], d[TARGET_GROUP]);
});
const groupLeaves = groups.map((g) => [...leafGroup].filter(([, lg]) => lg === g).map(([leaf]) => leaf));
const groupColor = new Map(groups.map((g, i) => [g, t.palette[i]]));

// Angles: leaves of one group side by side, a gap before the next group, starting at the top
const slots = leafGroup.size + GAP_SLOTS * groups.length;
const step = (2 * Math.PI) / slots;
const leafAngle = new Map();
const groupSpan = new Map();
let slot = GAP_SLOTS / 2;
groupLeaves.forEach((members, gi) => {
  const first = slot;
  members.forEach((leaf) => leafAngle.set(leaf, Math.PI / 2 - (slot++ + 0.5) * step));
  groupSpan.set(groups[gi], [Math.PI / 2 - first * step, Math.PI / 2 - slot * step]);
  slot += GAP_SLOTS;
});
const polar = (r, a) => ({ x: r * Math.cos(a), y: r * Math.sin(a) });
const groupPoint = (g) => {
  const [a0, a1] = groupSpan.get(g);
  return polar(GROUP_RADIUS, (a0 + a1) / 2);
};

// Each link: control points leaf, group, (center, group,) leaf, straightened by the bundling
// strength, then traced as a clamped uniform cubic B-spline
const bSpline = (pts) => {
  const p = [pts[0], pts[0], ...pts, pts.at(-1), pts.at(-1)];
  const out = [];
  for (let i = 0; i + 3 < p.length; i++) {
    for (let k = 0; k <= 12; k++) {
      const u = k / 12;
      const b = [(1 - u) ** 3, 3 * u ** 3 - 6 * u ** 2 + 4, -3 * u ** 3 + 3 * u ** 2 + 3 * u + 1, u ** 3].map((v) => v / 6);
      out.push({
        x: b[0] * p[i].x + b[1] * p[i + 1].x + b[2] * p[i + 2].x + b[3] * p[i + 3].x,
        y: b[0] * p[i].y + b[1] * p[i + 1].y + b[2] * p[i + 2].y + b[3] * p[i + 3].y,
      });
    }
  }
  return out;
};

const weights = links.map((d) => d[WEIGHT]).filter(Number.isFinite);
const [wLo, wHi] = [Math.min(...weights), Math.max(...weights)];
const lineWidth = (w) => (Number.isFinite(w) ? 0.8 + (2.6 * (w - wLo)) / (wHi - wLo || 1) : 0.8);

const linkDatasets = links.map((d) => {
  const start = polar(1, leafAngle.get(d[SOURCE]));
  const end = polar(1, leafAngle.get(d[TARGET]));
  const sg = leafGroup.get(d[SOURCE]);
  const tg = leafGroup.get(d[TARGET]);
  const path = sg === tg ? [start, groupPoint(sg), end] : [start, groupPoint(sg), { x: 0, y: 0 }, groupPoint(tg), end];
  const n = path.length - 1;
  const control = path.map((q, i) => ({
    x: BUNDLING * q.x + (1 - BUNDLING) * (start.x + (i / n) * (end.x - start.x)),
    y: BUNDLING * q.y + (1 - BUNDLING) * (start.y + (i / n) * (end.y - start.y)),
  }));
  return {
    label: `${d[SOURCE]} → ${d[TARGET]}`,
    data: bSpline(control),
    showLine: true,
    pointRadius: 0,
    pointHitRadius: 0,
    borderColor: groupColor.get(d[SOURCE_GROUP]) + LINK_ALPHA,
    borderWidth: lineWidth(d[WEIGHT]),
    borderCapStyle: "round",
    // a tiny tension keeps Chart.js off its fast path, which merges points that share a pixel column and steps steep curves sideways
    tension: 1e-6,
    group: sg,
    order: 3,
  };
});

const arcDatasets = groups.map((g) => {
  const [a0, a1] = groupSpan.get(g);
  return {
    label: `${g} arc`,
    data: Array.from({ length: 41 }, (_, k) => polar(1, a0 + ((a1 - a0) * k) / 40)),
    showLine: true,
    pointRadius: 0,
    pointHitRadius: 0,
    borderColor: groupColor.get(g),
    borderWidth: 7,
    borderCapStyle: "round",
    tension: 1e-6,
    group: g,
    order: 2,
  };
});

const leafDatasets = groups.map((g, gi) => ({
  label: g,
  data: groupLeaves[gi].map((leaf) => ({ ...polar(1, leafAngle.get(leaf)), leaf })),
  pointRadius: 4.5,
  pointHoverRadius: 7,
  pointBackgroundColor: groupColor.get(g),
  pointBorderColor: t.pageBg,
  pointBorderWidth: 1.5,
  group: g,
  backgroundColor: groupColor.get(g),
  borderColor: t.pageBg,
  order: 1,
}));

// Leaf names outside the circle, rotated to follow the radius
const leafLabels = {
  id: "leafLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const cx = scales.x.getPixelForValue(0);
    const cy = scales.y.getPixelForValue(0);
    const r = scales.x.getPixelForValue(1) - cx + 9;
    ctx.save();
    ctx.font = "13px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "middle";
    leafAngle.forEach((a, leaf) => {
      const left = Math.cos(a) < 0;
      ctx.save();
      ctx.translate(cx + r * Math.cos(a), cy - r * Math.sin(a));
      ctx.rotate(left ? Math.PI - a : -a);
      ctx.textAlign = left ? "right" : "left";
      ctx.fillText(leaf, 0, 0);
      ctx.restore();
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...linkDatasets, ...arcDatasets, ...leafDatasets] },
  plugins: [leafLabels],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 4, bottom: 8, left: 70, right: 70 } },
    scales: {
      x: { type: "linear", min: -1.3, max: 1.3, display: false },
      y: { type: "linear", min: -1.3, max: 1.3, display: false },
    },
    plugins: {
      title: {
        display: true,
        text: "edge-bundling-hierarchical · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 14, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: `Field exchanges between the components of a coupled ocean–atmosphere model · links colored by ${SOURCE_GROUP.toLowerCase()}, width = ${WEIGHT.toLowerCase()}`,
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 6 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          pointStyle: "circle",
          padding: 22,
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].order === 1,
        },
        // a click hides or shows the group's arc and links together with its dots
        onClick: (e, item, legend) => {
          const chart = legend.chart;
          const show = !chart.isDatasetVisible(item.datasetIndex);
          const g = chart.data.datasets[item.datasetIndex].group;
          chart.data.datasets.forEach((ds, i) => {
            if (ds.group === g) chart.setDatasetVisibility(i, show);
          });
          chart.update();
        },
      },
      tooltip: {
        filter: (item) => item.dataset.order === 1,
        callbacks: { label: (item) => `${item.raw.leaf} (${item.dataset.label})` },
      },
    },
  },
});
