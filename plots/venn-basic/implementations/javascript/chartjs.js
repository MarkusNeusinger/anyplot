// anyplot.ai
// venn-basic: Venn Diagram
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants: pure formulas that hold for any data
function withAlpha(hex, alpha) {
  const n = parseInt(hex.slice(1), 16);
  const r = (n >> 16) & 255;
  const g = (n >> 8) & 255;
  const b = n & 255;
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Circle-circle lens (intersection) area for radii r1, r2 with center
// distance d — the standard two-circle-lens formula.
function lensArea(r1, r2, d) {
  if (d >= r1 + r2) return 0;
  if (d <= Math.abs(r1 - r2)) return Math.PI * Math.min(r1, r2) ** 2;
  const r1sq = r1 * r1;
  const r2sq = r2 * r2;
  const dsq = d * d;
  const alpha = Math.acos((dsq + r1sq - r2sq) / (2 * d * r1));
  const beta = Math.acos((dsq + r2sq - r1sq) / (2 * d * r2));
  const triangleTerm =
    0.5 * Math.sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2));
  return r1sq * alpha + r2sq * beta - triangleTerm;
}

// Binary-search the center distance that makes lensArea(r1, r2, d) equal
// targetArea — lensArea is monotonically decreasing in d, so bisection works.
function solveDistanceForArea(r1, r2, targetArea) {
  const maxArea = Math.PI * Math.min(r1, r2) ** 2;
  if (targetArea >= maxArea) return Math.abs(r1 - r2) + 1e-3;
  if (targetArea <= 0) return r1 + r2;
  let lo = Math.abs(r1 - r2) + 1e-6;
  let hi = r1 + r2 - 1e-6;
  for (let i = 0; i < 50; i++) {
    const mid = (lo + hi) / 2;
    if (lensArea(r1, r2, mid) > targetArea) lo = mid;
    else hi = mid;
  }
  return (lo + hi) / 2;
}

// Columns: set these to your data's column names
const SET_A = "Crime";  // role: set_a
const SET_B = "Romance";  // role: set_b
const SET_C = "Science fiction";  // role: set_c
const SIZE = "Books";  // role: size

// Data: replace this block with your own records, one object per row.
// Each row flags the sets it covers; its size counts every element in all
// of those sets, so an overlap row includes the elements shared with more sets.
const data = [
  { [SET_A]: true, [SET_B]: false, [SET_C]: false, [SIZE]: 417 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: false, [SIZE]: 356 },
  { [SET_A]: false, [SET_B]: false, [SET_C]: true, [SIZE]: 268 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: false, [SIZE]: 113 },
  { [SET_A]: true, [SET_B]: false, [SET_C]: true, [SIZE]: 96 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: true, [SIZE]: 74 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: true, [SIZE]: 36 },
];

// Plot: reads only data and the constants above
// Sets present in the table (the third is optional); a row's flags become a bit mask.
const setCols = [SET_A, SET_B, SET_C].filter((c) => data.some((d) => d[c] != null));
const n = setCols.length;
const inclusive = new Map();
data.forEach((d) => {
  const mask = setCols.reduce((m, c, i) => m | (d[c] ? 1 << i : 0), 0);
  inclusive.set(mask, (inclusive.get(mask) ?? 0) + (d[SIZE] ?? 0));
});
const sizeOf = (mask) => inclusive.get(mask) ?? 0;
const bitCount = (mask) => setCols.filter((_, i) => mask & (1 << i)).length;

// Exclusive count of a region by inclusion-exclusion over the rows that
// contain it: add the rows with one more set, subtract those with two more…
const allMasks = Array.from({ length: 1 << n }, (_, m) => m).filter((m) => m > 0);
const exclusive = (mask) =>
  Math.max(
    0,
    allMasks
      .filter((s) => (s & mask) === mask)
      .reduce((sum, s) => sum + (-1) ** (bitCount(s) - bitCount(mask)) * sizeOf(s), 0)
  );
const totals = setCols.map((_, i) => sizeOf(1 << i));
const readers = allMasks.reduce((sum, m) => sum + exclusive(m), 0);

const unit = SIZE.toLowerCase();
const listNames = (names) => (names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0]);
// A region's words: its sets, on two lines for a pair ("Romance &" / "Science fiction").
const captionLines = (mask) => {
  const names = setCols.filter((_, i) => mask & (1 << i));
  if (names.length === 1) return [`${names[0]} only`];
  if (names.length === 2) return [`${names[0]} &`, names[1]];
  return ["All three"];
};
const hoverText = (mask) => {
  const names = setCols.filter((_, i) => mask & (1 << i));
  return `${listNames(names)}${names.length < n ? " only" : ""}: ${exclusive(mask)} ${unit}`;
};

// Geometry in chart units: the x scale spans -1..1 and the y scale +-aspect, so
// one unit is the same length on both axes and a scatter point's pixel radius
// equals its radius in units times the pixels per unit.
//
// Circle radii scale with sqrt(set size) (area proportional to size). Each
// pairwise center distance is solved so the two-circle lens area matches that
// pair's overlap size at the same area-per-element scale; the third circle is
// trilaterated from its two solved distances, then the cluster is scaled to
// fill a chart area of the given aspect (height / width) and centered.
function vennLayout(aspect) {
  const radii = totals.map((v) => Math.sqrt(v));
  const dist = (i, j) => solveDistanceForArea(radii[i], radii[j], Math.PI * sizeOf((1 << i) | (1 << j)));
  const dAB = dist(0, 1);
  const raw = [{ x: 0, y: 0 }, { x: dAB, y: 0 }];
  if (n === 3) {
    const dAC = dist(0, 2);
    const dBC = dist(1, 2);
    const px = (dAC * dAC - dBC * dBC + dAB * dAB) / (2 * dAB);
    raw.push({ x: px, y: Math.sqrt(Math.max(dAC * dAC - px * px, 0)) });
  }
  const minX = Math.min(...raw.map((p, i) => p.x - radii[i]));
  const maxX = Math.max(...raw.map((p, i) => p.x + radii[i]));
  const minY = Math.min(...raw.map((p, i) => p.y - radii[i]));
  const maxY = Math.max(...raw.map((p, i) => p.y + radii[i]));
  // Room around the cluster for the set names (in units of half the chart width).
  const marginX = 0.1;
  const marginY = 0.1;
  const scale = Math.min((2 - 2 * marginX) / (maxX - minX), (2 * aspect - 2 * marginY) / (maxY - minY));
  const midX = (minX + maxX) / 2;
  const midY = (minY + maxY) / 2;
  return raw.map((p, i) => ({ x: (p.x - midX) * scale, y: (p.y - midY) * scale, r: radii[i] * scale }));
}

// Before the first layout there is no chart area yet; the mount width stands in.
const unitsToPixels = (chart) =>
  chart.chartArea ? (chart.chartArea.right - chart.chartArea.left) / 2 : window.ANYPLOT_SIZE.width / 2;
let layoutAspect = 0.95;
const circles = vennLayout(layoutAspect);

// The circles in canvas pixels, read from the first n datasets.
const circlePixels = (chart) =>
  chart.data.datasets.slice(0, n).map((ds) => ({
    x: chart.scales.x.getPixelForValue(ds.data[0].x),
    y: chart.scales.y.getPixelForValue(ds.data[0].y),
    r: ds.radius * unitsToPixels(chart),
  }));
const maskAt = (cs, x, y) => cs.reduce((m, c, i) => m | (Math.hypot(x - c.x, y - c.y) < c.r ? 1 << i : 0), 0);
// Distance from a point to the nearest circle outline.
const outlineGap = (cs, x, y) => Math.min(...cs.map((c) => Math.abs(Math.hypot(x - c.x, y - c.y) - c.r)));

// Where each region's text stands (canvas pixels), set while drawing and read by the tooltip.
const placed = new Map();

// The spot of a region where its text block sits farthest from every outline;
// every sample point of the block must lie in the region itself.
const findSpot = (cs, mask, halfW, halfH) => {
  const xs = cs.flatMap((c) => [c.x - c.r, c.x + c.r]);
  const ys = cs.flatMap((c) => [c.y - c.r, c.y + c.r]);
  const samples = [-1, -0.5, 0, 0.5, 1].flatMap((fx) => [-1, -0.5, 0, 0.5, 1].map((fy) => [fx * halfW, fy * halfH]));
  let best = { x: 0, y: 0, gap: -Infinity };
  for (let x = Math.min(...xs); x <= Math.max(...xs); x += 4) {
    for (let y = Math.min(...ys); y <= Math.max(...ys); y += 4) {
      let gap = Infinity;
      for (const [dx, dy] of samples) {
        if (maskAt(cs, x + dx, y + dy) !== mask) {
          gap = -Infinity;
          break;
        }
        gap = Math.min(gap, outlineGap(cs, x + dx, y + dy));
      }
      if (gap > best.gap) best = { x, y, gap };
    }
  }
  return best;
};

// Hovering picks the region under the pointer, not the circle nearest to it.
Chart.Interaction.modes.region = (chart, e) => {
  const pos = Chart.helpers.getRelativePosition(e, chart);
  const mask = maskAt(circlePixels(chart), pos.x, pos.y);
  const datasetIndex = chart.data.datasets.findIndex((ds) => ds.mask === mask);
  return datasetIndex < 0 ? [] : [{ element: chart.getDatasetMeta(datasetIndex).data[0], datasetIndex, index: 0 }];
};
Chart.Tooltip.positioners.region = function (items) {
  // Chart.js also asks while the pointer is over no region (no items).
  if (!items.length) return false;
  return placed.get(this.chart.data.datasets[items[0].datasetIndex].mask) ?? false;
};

// Text on the circles: each region's count and words inside it, each set's name
// and total in the free canvas corner beside its circle. The circles themselves
// are the datasets below.
const vennLabels = {
  id: "vennLabels",
  afterLayout(chart) {
    // The chart area's real aspect is only known after layout: refit once.
    const { chartArea: a } = chart;
    const aspect = (a.bottom - a.top) / (a.right - a.left);
    if (Math.abs(aspect - layoutAspect) < 1e-3) return;
    layoutAspect = aspect;
    const fitted = vennLayout(aspect);
    chart.data.datasets.forEach((ds) => {
      if (ds.circle != null) {
        const c = fitted[ds.circle];
        Object.assign(ds, { data: [{ x: c.x, y: c.y }], radius: c.r });
      }
    });
    chart.options.scales.y.min = -aspect;
    chart.options.scales.y.max = aspect;
    chart.update("none");
  },
  afterDatasetsDraw(chart) {
    const { ctx, chartArea: area } = chart;
    const cs = circlePixels(chart);
    const cxMid = (area.left + area.right) / 2;
    const cyMid = (area.top + area.bottom) / 2;

    ctx.save();
    ctx.textBaseline = "middle";
    ctx.fillStyle = t.ink;

    // Set name and total in the canvas corner beside the circle.
    setCols.forEach((name, i) => {
      const left = cs[i].x < cxMid || (cs[i].x === cxMid && i % 2 === 0);
      const top = cs[i].y < cyMid;
      ctx.textAlign = left ? "left" : "right";
      const x = left ? area.left : area.right;
      const y = top ? area.top + 34 : area.bottom - 34;
      ctx.font = "bold 32px -apple-system, sans-serif";
      ctx.fillText(name, x, y + (top ? 0 : -28));
      ctx.font = "22px -apple-system, sans-serif";
      ctx.fillText(`${totals[i]} ${unit}`, x, y + (top ? 30 : 0));
    });

    // Region text: the count over its words, inside the region and clear of the outlines.
    ctx.textAlign = "center";
    allMasks.forEach((mask) => {
      const lines = captionLines(mask);
      ctx.font = "16px -apple-system, sans-serif";
      const textW = Math.max(...lines.map((l) => ctx.measureText(l).width));
      ctx.font = "bold 30px -apple-system, sans-serif";
      const halfW = Math.max(textW, ctx.measureText(String(exclusive(mask))).width) / 2;
      const halfH = (34 + 20 * lines.length) / 2;
      const spot = findSpot(cs, mask, halfW, halfH);
      placed.set(mask, { x: spot.x, y: spot.y });
      const top = spot.y - halfH;
      ctx.fillText(String(exclusive(mask)), spot.x, top + 17);
      ctx.font = "16px -apple-system, sans-serif";
      lines.forEach((l, k) => ctx.fillText(l, spot.x, top + 44 + 20 * k));
    });

    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// One point per set at its circle center, whose pixel radius is the circle's
// radius: the datasets draw the circles themselves. The outlines come first, so
// they are drawn in front of the fills.
const circleSet = (i, style) => ({
  label: setCols[i],
  circle: i,
  data: [{ x: circles[i].x, y: circles[i].y }],
  radius: circles[i].r,
  pointStyle: "circle",
  pointRadius: (c) => c.dataset.radius * unitsToPixels(c.chart),
  pointHoverRadius: (c) => c.dataset.radius * unitsToPixels(c.chart),
  clip: false,
  ...style,
});

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      ...setCols.map((_, i) => circleSet(i, { backgroundColor: "transparent", borderColor: t.ink, borderWidth: 1.5 })),
      ...setCols.map((_, i) => circleSet(i, { backgroundColor: withAlpha(t.palette[i], 0.5), borderWidth: 0 })),
      // Invisible points that carry each region's hover text.
      ...allMasks.map((mask) => ({
        label: hoverText(mask),
        mask,
        data: [{ x: 0, y: 0 }],
        pointRadius: 0,
        pointHoverRadius: 0,
      })),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "region", intersect: false },
    layout: { autoPadding: false, padding: { top: 20, bottom: 30, left: 30, right: 30 } },
    plugins: {
      title: {
        display: true,
        text: "venn-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 4 },
      },
      subtitle: {
        display: true,
        text: `Library ${unit} by genre, ${readers} altogether`,
        color: t.inkSoft,
        font: { size: 16 },
        padding: { bottom: 10 },
      },
      legend: { display: false },
      tooltip: {
        position: "region",
        displayColors: false,
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        bodyFont: { size: 16 },
        callbacks: { title: () => "", label: (item) => item.dataset.label },
      },
    },
    scales: {
      x: { display: false, min: -1, max: 1 },
      y: { display: false, min: -layoutAspect, max: layoutAspect },
    },
  },
  plugins: [vennLabels],
});

