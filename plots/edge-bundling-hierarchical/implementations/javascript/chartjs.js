// anyplot.ai
// edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 89/100 | Created: 2026-12-24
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
// An invented coupled ocean-atmosphere model: which fields each component hands to another
const data = (() => {
  let seed = 20261224;
  const rand = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
  const components = {
    Atmosphere: ["air_temp", "humidity", "precip", "wind_u", "wind_v", "sw_radiation", "lw_radiation", "sea_level_press", "cloud_cover"],
    Biogeochemistry: ["phytoplankton", "nitrate", "dissolved_co2", "oxygen", "chlorophyll", "detritus", "alkalinity"],
    Ocean: ["sst", "salinity", "mixed_layer", "surface_current", "heat_flux", "freshwater_flux", "sea_surface_height", "upwelling"],
    "Land surface": ["soil_moisture", "runoff", "snow_cover", "albedo", "evapotranspiration", "dust_flux", "river_discharge"],
    "Ocean waves": ["wave_height", "wave_period", "stokes_drift", "whitecap_frac", "wave_stress", "wave_direction"],
    "Sea ice": ["ice_conc", "ice_thickness", "ice_drift", "brine_flux", "melt_ponds", "snow_on_ice"],
  };
  const names = Object.keys(components);
  // coupling probability between two leaves of each pair of components
  const coupling = [
    [0.12, 0.03, 0.3, 0.24, 0.16, 0.16],
    [0.03, 0.32, 0.26, 0.05, 0.01, 0.05],
    [0.3, 0.26, 0.15, 0.08, 0.24, 0.32],
    [0.24, 0.05, 0.08, 0.26, 0.0, 0.03],
    [0.16, 0.01, 0.24, 0.0, 0.26, 0.1],
    [0.16, 0.05, 0.32, 0.03, 0.1, 0.32],
  ];
  const leaves = names.flatMap((g, gi) => components[g].map((leaf) => ({ leaf, g, gi })));
  const rows = [];
  leaves.forEach((a, i) =>
    leaves.slice(i + 1).forEach((b) => {
      const p = coupling[a.gi][b.gi];
      if (rand() >= p) return;
      const [s, d] = rand() < 0.5 ? [a, b] : [b, a];
      rows.push({
        order: leaves.indexOf(s),
        [SOURCE]: s.leaf,
        [SOURCE_GROUP]: s.g,
        [TARGET]: d.leaf,
        [TARGET_GROUP]: d.g,
        [WEIGHT]: Math.min(6, 1 + Math.floor(rand() * (1 + 14 * p))),
      });
    }),
  );
  return rows.sort((x, y) => x.order - y.order).map(({ order, ...row }) => row);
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
      },
      tooltip: {
        filter: (item) => item.dataset.order === 1,
        callbacks: { label: (item) => `${item.raw.leaf} (${item.dataset.label})` },
      },
    },
  },
});
