// anyplot.ai
// venn-basic: Venn Diagram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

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

function normalize(vx, vy) {
  const len = Math.hypot(vx, vy) || 1e-6;
  return [vx / len, vy / len];
}

// Columns: set these to your data's column names
const SET_A = "Fiction readers";  // role: set_a
const SET_B = "Nonfiction readers";  // role: set_b
const SET_C = "Memoir readers";  // role: set_c
const SIZE = "Readers";  // role: size

// Data: replace this block with your own records, one object per row.
// Each row flags the sets it covers; its size counts every element in all
// of those sets, so an overlap row includes the elements shared with more sets.
const data = [
  { [SET_A]: true, [SET_B]: false, [SET_C]: false, [SIZE]: 280 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: false, [SIZE]: 210 },
  { [SET_A]: false, [SET_B]: false, [SET_C]: true, [SIZE]: 150 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: false, [SIZE]: 95 },
  { [SET_A]: true, [SET_B]: false, [SET_C]: true, [SIZE]: 60 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: true, [SIZE]: 70 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: true, [SIZE]: 35 },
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

// Captions drop a trailing word that every set name shares ("… readers").
const lastWords = setCols.map((c) => c.split(" ").pop());
const shared = n > 1 && setCols.every((c) => c.includes(" ")) && lastWords.every((w) => w === lastWords[0]);
const shortName = (c) => (shared ? c.slice(0, c.length - lastWords[0].length - 1) : c);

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

// Text on the circles: set names outside, exclusive counts inside each region.
// The circles themselves are the datasets below.
const vennLabels = {
  id: "vennLabels",
  afterLayout(chart) {
    // The chart area's real aspect is only known after layout: refit once.
    const { chartArea: a } = chart;
    const aspect = (a.bottom - a.top) / (a.right - a.left);
    if (Math.abs(aspect - layoutAspect) < 1e-3) return;
    layoutAspect = aspect;
    vennLayout(aspect).forEach((c, i) => Object.assign(chart.data.datasets[i], { data: [{ x: c.x, y: c.y }], radius: c.r }));
    chart.options.scales.y.min = -aspect;
    chart.options.scales.y.max = aspect;
    chart.update("none");
  },
  afterDatasetsDraw(chart) {
    const { ctx, chartArea: area, scales } = chart;
    const ppu = unitsToPixels(chart);
    const centers = chart.data.datasets.map((ds) => ({
      x: scales.x.getPixelForValue(ds.data[0].x),
      y: scales.y.getPixelForValue(ds.data[0].y),
      r: ds.radius * ppu,
    }));
    const cxMid = (area.left + area.right) / 2;
    const cyMid = (area.top + area.bottom) / 2;

    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    // Set names, placed radially outward from the cluster center so they
    // clear the neighboring circles regardless of the layout.
    setCols.forEach((name, i) => {
      const c = centers[i];
      const [dx, dy] = normalize(c.x - cxMid, c.y - cyMid);
      ctx.fillStyle = t.ink;
      ctx.font = "bold 24px -apple-system, sans-serif";
      // Above or below the circle, so a wide name never leaves the canvas.
      ctx.fillText(name, c.x, c.y + Math.sign(dy) * (c.r + 28));
    });

    // Region anchors: an exclusive region sits inside its circle, away from
    // the cluster; a pairwise-only region sits between its two centers, pushed
    // away from the third circle; the triple overlap sits at the centroid.
    const anchor = (mask) => {
      const members = centers.filter((_, i) => mask & (1 << i));
      if (members.length === 1) {
        const c = members[0];
        const [dx, dy] = normalize(c.x - cxMid, c.y - cyMid);
        return { x: c.x + dx * c.r * 0.45, y: c.y + dy * c.r * 0.45 };
      }
      if (members.length === n && n === 3) return { x: cxMid, y: cyMid };
      const mid = {
        x: (members[0].x + members[1].x) / 2,
        y: (members[0].y + members[1].y) / 2,
      };
      if (n < 3) return mid;
      const other = centers.find((_, i) => !(mask & (1 << i)));
      const [dx, dy] = normalize(mid.x - other.x, mid.y - other.y);
      return { x: mid.x + dx * 22, y: mid.y + dy * 22 };
    };
    const caption = (mask) => {
      const names = setCols.filter((_, i) => mask & (1 << i)).map(shortName);
      if (names.length === 1) return `${names[0]} only`;
      return names.length === n && n === 3 ? "All three" : names.join(" & ");
    };

    allMasks.forEach((mask) => {
      const p = anchor(mask);
      ctx.fillStyle = t.ink;
      ctx.font = "bold 26px -apple-system, sans-serif";
      ctx.fillText(String(exclusive(mask)), p.x, p.y - 12);
      ctx.fillStyle = t.inkSoft;
      ctx.font = "14px -apple-system, sans-serif";
      ctx.fillText(caption(mask), p.x, p.y + 12);
    });

    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    // One point per set at its circle center; the point's pixel radius is the
    // circle's radius, so the datasets draw the circles themselves.
    datasets: setCols.map((name, i) => ({
      label: name,
      data: [{ x: circles[i].x, y: circles[i].y }],
      radius: circles[i].r,
      pointStyle: "circle",
      pointRadius: (c) => c.dataset.radius * unitsToPixels(c.chart),
      pointHoverRadius: (c) => c.dataset.radius * unitsToPixels(c.chart),
      backgroundColor: withAlpha(t.palette[i], 0.5),
      borderColor: withAlpha(t.palette[i], 0.9),
      borderWidth: 1.5,
      clip: false,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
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
        text: `Reading habits: ${readers} adults read at least one genre`,
        color: t.inkSoft,
        font: { size: 16 },
        padding: { bottom: 10 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { display: false, min: -1, max: 1 },
      y: { display: false, min: -layoutAspect, max: layoutAspect },
    },
  },
  plugins: [vennLabels],
});
