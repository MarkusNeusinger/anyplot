// anyplot.ai
// voronoi-basic: Voronoi Diagram for Spatial Partitioning
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Fixed-seed LCG (Numerical Recipes constants, Math.imul keeps it 32-bit safe)
// since the browser has no seeded RNG.
function makeLcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Columns: set these to your data's column names
const EAST = "Distance east (km)"; // role: x
const NORTH = "Distance north (km)"; // role: y
const STORE = "Store"; // role: label

// Data: replace this block with your own records, one object per row
// Retail store locations across a service area, kept inset from the edges of
// the area so their labels stay clear of the plot border.
const rand = makeLcg(42);
const storeNames = [
  "Downtown", "Riverside", "Hillcrest", "Northgate", "Eastwood",
  "Westfield", "Lakeside", "Summit", "Brookline", "Fairview",
  "Cedar Park", "Maple Grove", "Oakridge", "Pinehurst", "Meadowbrook",
  "Sunnyvale",
];
const data = storeNames.map((name) => ({
  [EAST]: 8 + rand() * 84,
  [NORTH]: 8 + rand() * 84,
  [STORE]: name,
}));

// Plot: reads only data and the constants above
// Highcharts core has no polygon/voronoi series (only highcharts-more/modules
// ship those, and they are not vendored), so each cell is a convex polygon
// built by intersecting, for every other site, the half-plane closer to this
// site than to that one, starting from the bounding box.
const sideOf = (v, mid, dir) => (v.x - mid.x) * dir.x + (v.y - mid.y) * dir.y;

function clipHalfPlane(poly, p, q) {
  const mid = { x: (p.x + q.x) / 2, y: (p.y + q.y) / 2 };
  const dir = { x: q.x - p.x, y: q.y - p.y };
  const out = [];
  for (let i = 0; i < poly.length; i++) {
    const curr = poly[i];
    const prev = poly[(i - 1 + poly.length) % poly.length];
    const sideCurr = sideOf(curr, mid, dir);
    const sidePrev = sideOf(prev, mid, dir);
    const currIn = sideCurr <= 1e-9;
    const prevIn = sidePrev <= 1e-9;
    if (currIn !== prevIn) {
      const f = sidePrev / (sidePrev - sideCurr);
      out.push({ x: prev.x + f * (curr.x - prev.x), y: prev.y + f * (curr.y - prev.y) });
    }
    if (currIn) out.push(curr);
  }
  return out;
}

const sites = data.map((d) => ({ x: d[EAST], y: d[NORTH], label: d[STORE] }));

// Bounding box: the data's extent plus a margin, rounded outward to a tick step
const extent = (key) => {
  const lo = Math.min(...sites.map((s) => s[key]));
  const hi = Math.max(...sites.map((s) => s[key]));
  const step = 10 ** Math.floor(Math.log10(hi - lo));
  const pad = 0.05 * (hi - lo);
  return [Math.floor((lo - pad) / step) * step, Math.ceil((hi + pad) / step) * step];
};
const [minX, maxX] = extent("x");
const [minY, maxY] = extent("y");

const cells = sites.map((site, i) => {
  let poly = [
    { x: minX, y: minY }, { x: maxX, y: minY },
    { x: maxX, y: maxY }, { x: minX, y: maxY },
  ];
  sites.forEach((other, j) => {
    if (j !== i && poly.length > 0) poly = clipHalfPlane(poly, site, other);
  });
  return poly;
});

// Cells that share a clipped bisector edge list it as exact reverses of one
// another. A greedy graph coloring then gives every cell a hue that differs
// from all of its neighbors.
const sameVertex = (a, b) => Math.abs(a.x - b.x) < 1e-6 && Math.abs(a.y - b.y) < 1e-6;
const sharesEdge = (polyA, polyB) =>
  polyA.some((a1, i) => {
    const a2 = polyA[(i + 1) % polyA.length];
    return polyB.some((b1, j) => sameVertex(a1, polyB[(j + 1) % polyB.length]) && sameVertex(a2, b1));
  });
const cellColors = [];
cells.forEach((poly, i) => {
  const used = new Set(
    cells.flatMap((other, j) => (j < i && sharesEdge(poly, other) ? [cellColors[j]] : []))
  );
  let colorIdx = 0;
  while (used.has(colorIdx)) colorIdx++;
  cellColors.push(colorIdx % t.palette.length);
});

// Label placement: try above, below, right, left of each seed and take the
// first box (in CSS px around the marker) clear of every other marker and of
// the labels already placed. Marks never move; only labels do.
const pxPerUnit = (window.ANYPLOT_SIZE.width * 0.85) / Math.max(maxX - minX, maxY - minY);
const MARKER = 12;
const placed = [];
// True when a label box (CSS px around seed s) covers the marker of `other`.
const hitsMarker = (box, s, other) => {
  const dx = (other.x - s.x) * pxPerUnit;
  const dy = (s.y - other.y) * pxPerUnit;
  return !(box[2] < dx - MARKER || box[0] > dx + MARKER || box[3] < dy - MARKER || box[1] > dy + MARKER);
};
const labelSlots = sites.map((s, i) => {
  const w = s.label.length * 7.5 + 4;
  const options = [
    { box: [-w / 2, -32, w / 2, -12], dl: { align: "center", x: 0, y: -14 } },
    { box: [-w / 2, 12, w / 2, 32], dl: { align: "center", x: 0, y: 28 } },
    { box: [12, -9, 12 + w, 9], dl: { align: "left", x: 14, y: 4 } },
    { box: [-12 - w, -9, -12, 9], dl: { align: "right", x: -14, y: 4 } },
  ];
  const free = options.find((o) =>
    sites.every((other, j) => j === i || !hitsMarker(o.box, s, other)) &&
    placed.every((p) => {
      const dx = (s.x - p.s.x) * pxPerUnit;
      const dy = (p.s.y - s.y) * pxPerUnit;
      return o.box[2] + dx < p.box[0] || o.box[0] + dx > p.box[2] || o.box[3] + dy < p.box[1] || o.box[1] + dy > p.box[3];
    })
  ) || options[0];
  placed.push({ s, box: free.box });
  return free.dl;
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load() {
        const xAxis = this.xAxis[0];
        const yAxis = this.yAxis[0];
        const group = this.renderer.g("voronoi-cells").attr({ zIndex: 2 }).add();
        cells.forEach((poly, i) => {
          if (poly.length < 3) return;
          const path = poly.map((v, idx) => [idx === 0 ? "M" : "L", xAxis.toPixels(v.x), yAxis.toPixels(v.y)]);
          path.push(["Z"]);
          this.renderer
            .path(path)
            .attr({
              fill: Highcharts.color(t.palette[cellColors[i]]).setOpacity(0.4).get(),
              stroke: t.pageBg,
              "stroke-width": 3,
            })
            .add(group);
        });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "voronoi-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    min: minX,
    max: maxX,
    title: { text: EAST, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: minY,
    max: maxY,
    title: { text: NORTH, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: {
    pointFormat: "<b>{point.name}</b><br/>({point.x:.1f}, {point.y:.1f}) km",
  },
  plotOptions: {
    series: { animation: false },
  },
  series: [
    {
      name: STORE,
      data: sites.map((s, i) => ({ x: s.x, y: s.y, name: s.label, dataLabels: labelSlots[i] })),
      color: t.ink,
      marker: { radius: 9, fillColor: t.ink, lineColor: t.pageBg, lineWidth: 2 },
      zIndex: 3,
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        allowOverlap: true,
        style: { color: t.ink, fontSize: "13px", fontWeight: "500", textOutline: "none" },
      },
    },
  ],
});
