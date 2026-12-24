// anyplot.ai
// treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const SEED = 42; // fixed seed for the initial site positions, so the layout is reproducible
const CIRCLE_SIDES = 160; // the bounding circle is drawn as a many-sided polygon
const TARGET_ERROR = 0.002; // stop once the area errors add up to 0.2 % of the divided area
const MAX_ITERATIONS = 600;
const LABEL_MIN_SHARE = 0.018; // cells below this share of the circle stay unlabeled
const MIN_LABEL_CONTRAST = 4.4; // fills below this contrast with both label inks are shifted in shade
const DARK_INK = "#1A1A17";
const LIGHT_INK = "#F0EFE8";

// a small fixed-seed generator, because the browser has no seeded random numbers
const makeLcg = (seed) => () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;

// polygon area (shoelace) and centroid of a polygon given as [x, y] vertices
const polyArea = (p) => Math.abs(p.reduce((s, a, k) => s + a[0] * p[(k + 1) % p.length][1] - p[(k + 1) % p.length][0] * a[1], 0)) / 2;
const centroid = (p) => {
  let [a, cx, cy] = [0, 0, 0];
  p.forEach((u, k) => {
    const v = p[(k + 1) % p.length];
    const c = u[0] * v[1] - v[0] * u[1];
    [a, cx, cy] = [a + c, cx + (u[0] + v[0]) * c, cy + (u[1] + v[1]) * c];
  });
  return a === 0 ? p[0] : [cx / (3 * a), cy / (3 * a)];
};

// keep the part of a convex polygon where ax * x + ay * y <= b (one half-plane cut)
const clip = (poly, ax, ay, b) => {
  const out = [];
  poly.forEach((p, k) => {
    const q = poly[(k + 1) % poly.length];
    const [dp, dq] = [ax * p[0] + ay * p[1] - b, ax * q[0] + ay * q[1] - b];
    if (dp <= 0) out.push(p);
    if (dp * dq < 0) out.push([p[0] + ((q[0] - p[0]) * dp) / (dp - dq), p[1] + ((q[1] - p[1]) * dp) / (dp - dq)]);
  });
  return out;
};

// power diagram: each site's cell is the region cut by one half-plane per other site
const powerCells = (region, sites, w) =>
  sites.map((s, i) =>
    sites.reduce(
      (poly, o, j) =>
        j === i || poly.length < 3
          ? poly
          : clip(poly, 2 * (o[0] - s[0]), 2 * (o[1] - s[1]), o[0] ** 2 + o[1] ** 2 - s[0] ** 2 - s[1] ** 2 - w[j] + w[i]),
      region,
    ),
  );

// iterative weighted Voronoi layout: move sites to their centroids, scale weights by the area ratio
const powerLayout = (region, values, rand) => {
  const regionArea = polyArea(region);
  const total = values.reduce((s, v) => s + v, 0);
  const goal = values.map((v) => (v / total) * regionArea);
  const xs = region.map((p) => p[0]);
  const ys = region.map((p) => p[1]);
  const inside = (p) =>
    region.every((a, k) => {
      const b = region[(k + 1) % region.length];
      return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0;
    });
  let sites = values.map(() => {
    let p = centroid(region);
    for (let tries = 0; tries < 1000; tries++) {
      const q = [Math.min(...xs) + rand() * (Math.max(...xs) - Math.min(...xs)), Math.min(...ys) + rand() * (Math.max(...ys) - Math.min(...ys))];
      if (inside(q)) {
        p = q;
        break;
      }
    }
    return p;
  });
  let w = goal.map((g) => g / Math.PI);
  let best = { error: Infinity, cells: [region] };
  for (let iter = 0; iter < MAX_ITERATIONS; iter++) {
    const cells = powerCells(region, sites, w);
    const areas = cells.map((c) => (c.length < 3 ? 0 : polyArea(c)));
    const error = areas.reduce((s, a, i) => s + Math.abs(a - goal[i]), 0) / regionArea;
    if (error < best.error) best = { error, cells };
    if (error < TARGET_ERROR) break;
    sites = cells.map((c, i) => (areas[i] > 0 ? centroid(c) : sites[i]));
    w = w.map((wi, i) => Math.max(1e-12, wi * Math.sqrt(goal[i] / Math.max(areas[i], goal[i] * 0.05))));
    w = w.map((wi, i) => Math.min(wi, ...sites.map((o, j) => (j === i ? Infinity : (o[0] - sites[i][0]) ** 2 + (o[1] - sites[i][1]) ** 2))));
  }
  return best;
};

// the [left, right] extent of a convex polygon along the horizontal line at height y
const chordAt = (poly, y) => {
  const xs = poly.flatMap((p, k) => {
    const q = poly[(k + 1) % poly.length];
    return (p[1] - y) * (q[1] - y) <= 0 && p[1] !== q[1] ? [p[0] + ((q[0] - p[0]) * (y - p[1])) / (q[1] - p[1])] : [];
  });
  return xs.length ? [Math.min(...xs), Math.max(...xs)] : [0, 0];
};

// a text block of this width and height, centred at (cx, cy), fits when its corners lie inside the cell
const labelFits = (poly, cx, cy, width, height) =>
  [cy - height / 2, cy + height / 2].every((y) => {
    const [lo, hi] = chordAt(poly, y);
    return lo <= cx - width / 2 - 0.012 && cx + width / 2 + 0.012 <= hi;
  });

// blend a hex color toward black (f < 0) or white (f > 0)
const shade = (hex, f) =>
  "#" +
  [0, 1, 2]
    .map((k) => {
      const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
      return Math.round(f < 0 ? c * (1 + f) : c + (255 - c) * f).toString(16).padStart(2, "0");
    })
    .join("");

// WCAG relative luminance, to pick the ink that reads best on a fill
const luminance = (hex) =>
  [0, 1, 2]
    .map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
    .reduce((s, c, k) => s + c * [0.2126, 0.7152, 0.0722][k], 0);
const contrast = (a, b) => (Math.max(luminance(a), luminance(b)) + 0.05) / (Math.min(luminance(a), luminance(b)) + 0.05);
const bestContrast = (hex) => Math.max(contrast(hex, DARK_INK), contrast(hex, LIGHT_INK));

// a mid-tone fill that neither ink reads well on moves along its hue: the darkest item of a group
// darker (light ink), the others lighter (dark ink), in small steps until one ink reaches the minimum
const readable = (hex, f, darker) => {
  let g = f;
  while (bestContrast(shade(hex, g)) < MIN_LABEL_CONTRAST && Math.abs(g) < 0.9) g += darker ? -0.02 : 0.02;
  return shade(hex, g);
};

// whether point (x, y) lies inside a convex polygon of [x, y] vertices
const containsPoint = (poly, x, y) => {
  const side = poly.map((a, k) => {
    const b = poly[(k + 1) % poly.length];
    return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]);
  });
  return side.every((v) => v >= 0) || side.every((v) => v <= 0);
};

// Columns: set these to your data's column names
const SECTOR = "Sector"; // role: group
const SOURCE = "Emission source"; // role: item
const EMISSIONS = "Emissions (Mt CO₂e per year)"; // role: value

// Data: replace this block with your own records, one object per row
// Annual greenhouse gas emissions of an invented industrial economy
const data = [
  { [SECTOR]: "Energy supply", [SOURCE]: "Coal power", [EMISSIONS]: 82 },
  { [SECTOR]: "Energy supply", [SOURCE]: "Gas power", [EMISSIONS]: 41 },
  { [SECTOR]: "Energy supply", [SOURCE]: "Oil refining", [EMISSIONS]: 12 },
  { [SECTOR]: "Energy supply", [SOURCE]: "District heat", [EMISSIONS]: 9 },
  { [SECTOR]: "Transport", [SOURCE]: "Passenger cars", [EMISSIONS]: 58 },
  { [SECTOR]: "Transport", [SOURCE]: "Trucks and buses", [EMISSIONS]: 34 },
  { [SECTOR]: "Transport", [SOURCE]: "Domestic aviation", [EMISSIONS]: 11 },
  { [SECTOR]: "Transport", [SOURCE]: "Shipping", [EMISSIONS]: 6 },
  { [SECTOR]: "Transport", [SOURCE]: "Rail", [EMISSIONS]: 2 },
  { [SECTOR]: "Industry", [SOURCE]: "Steel", [EMISSIONS]: 38 },
  { [SECTOR]: "Industry", [SOURCE]: "Chemicals", [EMISSIONS]: 24 },
  { [SECTOR]: "Industry", [SOURCE]: "Cement", [EMISSIONS]: 21 },
  { [SECTOR]: "Industry", [SOURCE]: "Other manufacturing", [EMISSIONS]: 15 },
  { [SECTOR]: "Buildings", [SOURCE]: "Home heating", [EMISSIONS]: 44 },
  { [SECTOR]: "Buildings", [SOURCE]: "Office and retail heating", [EMISSIONS]: 19 },
  { [SECTOR]: "Buildings", [SOURCE]: "Cooking and hot water", [EMISSIONS]: 7 },
  { [SECTOR]: "Agriculture", [SOURCE]: "Livestock digestion", [EMISSIONS]: 26 },
  { [SECTOR]: "Agriculture", [SOURCE]: "Fertilised soils", [EMISSIONS]: 14 },
  { [SECTOR]: "Agriculture", [SOURCE]: "Manure", [EMISSIONS]: 9 },
  { [SECTOR]: "Agriculture", [SOURCE]: "Farm machinery", [EMISSIONS]: 4 },
  { [SECTOR]: "Waste", [SOURCE]: "Landfill methane", [EMISSIONS]: 11 },
  { [SECTOR]: "Waste", [SOURCE]: "Wastewater", [EMISSIONS]: 4 },
  { [SECTOR]: "Waste", [SOURCE]: "Incineration", [EMISSIONS]: 3 },
];

// Plot: reads only data and the constants above
// a cell needs a group, a name and a value above zero
const rows = data.filter((d) => d[SECTOR] != null && d[SOURCE] != null && Number.isFinite(d[EMISSIONS]) && d[EMISSIONS] > 0);
const grandTotal = rows.reduce((s, d) => s + d[EMISSIONS], 0);
const groups = [...new Set(rows.map((d) => d[SECTOR]))];
const members = groups.map((g) => rows.filter((d) => d[SECTOR] === g));
const groupTotals = members.map((m) => m.reduce((s, d) => s + d[EMISSIONS], 0));

// top-down: the group regions inside the circle first, then the items inside each region
const rand = makeLcg(SEED);
const circle = Array.from({ length: CIRCLE_SIDES }, (_, k) => [Math.cos((2 * Math.PI * k) / CIRCLE_SIDES), Math.sin((2 * Math.PI * k) / CIRCLE_SIDES)]);
const circleArea = polyArea(circle);
const groupCells = powerLayout(circle, groupTotals, rand).cells;
const itemCells = members.map((m, gi) => powerLayout(groupCells[gi], m.map((d) => d[EMISSIONS]), rand).cells);

// one hue per group from the Imprint palette, its items in shades from dark to light
const groupColor = groups.map((_, gi) => t.palette[gi]);
const closed = (poly) => [...poly, poly[0]].map(([x, y]) => ({ x, y }));
const fmtShare = (v) => `${((100 * v) / grandTotal).toFixed(1)}%`;

const itemDatasets = members.flatMap((m, gi) =>
  m.map((d, k) => {
    const fill = readable(groupColor[gi], m.length === 1 ? 0 : -0.3 + (0.62 * k) / (m.length - 1), k === 0);
    return {
      label: d[SOURCE],
      group: d[SECTOR],
      value: d[EMISSIONS],
      polygon: itemCells[gi][k] ?? [],
      fillColor: fill,
      data: closed(itemCells[gi][k] ?? []),
      showLine: true,
      fill: "shape",
      backgroundColor: fill,
      borderColor: t.pageBg,
      borderWidth: 1.5,
      pointRadius: 0,
      pointHoverRadius: 0,
      order: 3,
    };
  }),
);
const groupDatasets = groups.map((g, gi) => ({
  label: g,
  isGroup: true,
  data: closed(groupCells[gi]),
  showLine: true,
  fill: false,
  borderColor: t.pageBg,
  borderWidth: 7,
  pointRadius: 0,
  pointHoverRadius: 0,
  order: 2,
}));
const outline = {
  label: "outline",
  isGroup: true,
  data: closed(circle),
  showLine: true,
  fill: false,
  borderColor: t.inkSoft,
  borderWidth: 2,
  pointRadius: 0,
  pointHoverRadius: 0,
  order: 1,
};

// item name and share inside the larger cells, in the ink that contrasts most with the fill
const cellLabels = {
  id: "cellLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const unit = scales.x.getPixelForValue(1) - scales.x.getPixelForValue(0);
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    itemDatasets.forEach((ds) => {
      if (ds.polygon.length < 3 || polyArea(ds.polygon) < LABEL_MIN_SHARE * circleArea) return;
      const [cx, cy] = centroid(ds.polygon);
      const words = ds.label.split(" ");
      const split = [words.slice(0, Math.ceil(words.length / 2)).join(" "), words.slice(Math.ceil(words.length / 2)).join(" ")];
      const preferred = Math.max(13, Math.min(17, Math.sqrt(polyArea(ds.polygon)) * unit * 0.11));
      // try the one-line and the two-line label at the preferred size, then one size smaller
      const choice = [preferred, 13]
        .flatMap((size) => [[ds.label], split].map((lines) => ({ size, lines })))
        .find(({ size, lines }) => {
          ctx.font = `600 ${size}px sans-serif`;
          const widest = Math.max(...lines.map((l) => ctx.measureText(l).width));
          return labelFits(ds.polygon, cx, cy, widest / unit, ((lines.length + 1) * size * 1.25) / unit);
        });
      if (!choice) return;
      const { size, lines } = choice;
      ctx.font = `600 ${size}px sans-serif`;
      const ink = contrast(ds.fillColor, DARK_INK) >= contrast(ds.fillColor, LIGHT_INK) ? DARK_INK : LIGHT_INK;
      const x = scales.x.getPixelForValue(cx);
      const top = scales.y.getPixelForValue(cy) - (lines.length * size * 1.25) / 2;
      ctx.fillStyle = ink;
      lines.forEach((l, k) => ctx.fillText(l, x, top + k * size * 1.25));
      ctx.font = `400 ${size}px sans-serif`;
      ctx.fillText(fmtShare(ds.value), x, top + lines.length * size * 1.25);
    });
    ctx.restore();
  },
};

const title = "GHG Emissions by Sector · treemap-voronoi · javascript · chartjs · anyplot.ai";
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// hovering picks the cell under the pointer, not the nearest data point of some other cell
Chart.Interaction.modes.cell = (chart, e) => {
  const [x, y] = [chart.scales.x.getValueForPixel(e.x), chart.scales.y.getValueForPixel(e.y)];
  const index = chart.data.datasets.findIndex((ds) => ds.polygon && containsPoint(ds.polygon, x, y));
  return index < 0 ? [] : [{ element: chart.getDatasetMeta(index).data[0], datasetIndex: index, index: 0 }];
};

const hiddenAxis = { type: "linear", display: false, min: -1.02, max: 1.02 };
const chart = new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...itemDatasets, ...groupDatasets, outline] },
  plugins: [cellLabels],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 8, left: 24 } },
    interaction: { mode: "cell", intersect: false },
    scales: { x: { ...hiddenAxis }, y: { ...hiddenAxis } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: Math.max(15, Math.round((22 * 67) / Math.max(67, title.length))), weight: "600" },
        padding: { top: 12, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: `Cell area proportional to ${EMISSIONS} · total ${Number(grandTotal.toPrecision(4))} · shares of the total in %`,
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 8 },
      },
      legend: {
        position: "bottom",
        onClick: () => {},
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 22,
          boxHeight: 22,
          padding: 18,
          generateLabels: () =>
            groups.map((g, gi) => ({
              text: `${g} · ${fmtShare(groupTotals[gi])}`,
              fillStyle: groupColor[gi],
              strokeStyle: groupColor[gi],
              fontColor: t.ink,
              lineWidth: 0,
              hidden: false,
            })),
        },
      },
      tooltip: {
        filter: (item) => !item.dataset.isGroup,
        callbacks: {
          title: (items) => items[0]?.dataset.group ?? "",
          label: (item) => `${item.dataset.label}: ${item.dataset.value} (${fmtShare(item.dataset.value)})`,
        },
      },
    },
  },
});

// equal aspect: widen the hidden axis that has more room, so the circle stays round
const { width, height } = chart.chartArea;
chart.options.scales.x.min = -1.02 * Math.max(1, width / height);
chart.options.scales.x.max = 1.02 * Math.max(1, width / height);
chart.options.scales.y.min = -1.02 * Math.max(1, height / width);
chart.options.scales.y.max = 1.02 * Math.max(1, height / width);
chart.update();
