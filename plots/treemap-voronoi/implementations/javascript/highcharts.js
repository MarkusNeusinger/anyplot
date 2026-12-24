// anyplot.ai
// treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const CIRCLE_SIDES = 180;  // the bounding circle, drawn as a many-sided polygon
const MAX_ITERATIONS = 600;
const TARGET_ERROR = 0.002;  // stop once the absolute area errors add up to 0.2 % of the region
const LABEL_MIN_SHARE = 0.02;  // cells below this share of the circle stay unlabeled
const ITEM_BORDER = 1.5;
const GROUP_BORDER = 6;

// seeded generator, since the browser has none
const makeLcg = (seed) => () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;

// signed area and centroid of a polygon [[x, y], ...]
const polygonArea = (poly) =>
  poly.reduce((s, [x0, y0], i) => {
    const [x1, y1] = poly[(i + 1) % poly.length];
    return s + x0 * y1 - x1 * y0;
  }, 0) / 2;
const polygonCentroid = (poly) => {
  const a6 = 6 * polygonArea(poly);
  return poly.reduce(([cx, cy], [x0, y0], i) => {
    const [x1, y1] = poly[(i + 1) % poly.length];
    const c = x0 * y1 - x1 * y0;
    return [cx + ((x0 + x1) * c) / a6, cy + ((y0 + y1) * c) / a6];
  }, [0, 0]);
};

// the part of a convex polygon where ax * x + ay * y <= b (one Sutherland–Hodgman pass)
const clipHalfPlane = (poly, ax, ay, b) =>
  poly.flatMap((p, i) => {
    const q = poly[(i + 1) % poly.length];
    const fp = ax * p[0] + ay * p[1] - b;
    const fq = ax * q[0] + ay * q[1] - b;
    const kept = fp <= 0 ? [p] : [];
    if (fp * fq < 0) kept.push([p[0] + (fp / (fp - fq)) * (q[0] - p[0]), p[1] + (fp / (fp - fq)) * (q[1] - p[1])]);
    return kept;
  });

// power-diagram cell of each weighted site inside a convex region: one half-plane cut per other site
const powerCells = (region, sites, weights) =>
  sites.map(([xi, yi], i) =>
    sites.reduce(
      (cell, [xj, yj], j) =>
        j === i || cell.length < 3
          ? cell
          : clipHalfPlane(cell, 2 * (xj - xi), 2 * (yj - yi), xj * xj + yj * yj - xi * xi - yi * yi - weights[j] + weights[i]),
      region,
    ),
  );

// iterative weighted Voronoi layout (Lloyd-style): cells inside a convex region with areas in proportion to shares
const voronoiLevel = (region, shares, seed) => {
  const rand = makeLcg(seed);
  const total = Math.abs(polygonArea(region));
  const targets = shares.map((s) => s * total);
  const xs = region.map((p) => p[0]);
  const ys = region.map((p) => p[1]);
  const [xMin, xMax, yMin, yMax] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const inside = ([x, y]) =>
    region.every(([x0, y0], i) => {
      const [x1, y1] = region[(i + 1) % region.length];
      return (x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) >= 0;
    });
  let sites = shares.map(() => {
    let p = [xMin + rand() * (xMax - xMin), yMin + rand() * (yMax - yMin)];
    while (!inside(p)) p = [xMin + rand() * (xMax - xMin), yMin + rand() * (yMax - yMin)];
    return p;
  });
  // small equal start weights: the cells grow into their areas instead of oscillating around them
  let weights = shares.map(() => total / shares.length / 20);
  let best = { error: Infinity, cells: [region] };
  for (let iter = 0; iter < MAX_ITERATIONS && best.error > TARGET_ERROR; iter++) {
    const cells = powerCells(region, sites, weights);
    const areas = cells.map((c) => (c.length >= 3 ? Math.abs(polygonArea(c)) : 0));
    const error = areas.reduce((s, a, i) => s + Math.abs(a - targets[i]), 0) / total;
    if (error < best.error) best = { error, cells };
    sites = cells.map((c, i) => (areas[i] > 0 ? polygonCentroid(c) : sites[i]));
    weights = weights.map((w, i) => w * Math.min(1.6, Math.max(0.6, areas[i] > 0 ? targets[i] / areas[i] : 1.6)));
    // no weight may outgrow a neighbor's by more than their squared distance, so every site keeps its own cell
    sites.forEach(([xi, yi], i) =>
      sites.forEach(([xj, yj], j) => {
        const d2 = (xi - xj) ** 2 + (yi - yj) ** 2;
        if (i !== j && weights[i] - weights[j] > d2) weights[i] = weights[j] + 0.99 * d2;
      }),
    );
  }
  return best;
};

// Columns: set these to your data's column names
const FAMILY = "Bird group";  // role: group
const SPECIES = "Species";  // role: item
const PAIRS = "Breeding pairs";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [FAMILY]: "Ducks & Geese", [SPECIES]: "Mallard", [PAIRS]: 420 },
  { [FAMILY]: "Ducks & Geese", [SPECIES]: "Greylag Goose", [PAIRS]: 180 },
  { [FAMILY]: "Ducks & Geese", [SPECIES]: "Tufted Duck", [PAIRS]: 140 },
  { [FAMILY]: "Ducks & Geese", [SPECIES]: "Gadwall", [PAIRS]: 95 },
  { [FAMILY]: "Ducks & Geese", [SPECIES]: "Common Shelduck", [PAIRS]: 60 },
  { [FAMILY]: "Ducks & Geese", [SPECIES]: "Garganey", [PAIRS]: 25 },
  { [FAMILY]: "Reed Songbirds", [SPECIES]: "Reed Warbler", [PAIRS]: 460 },
  { [FAMILY]: "Reed Songbirds", [SPECIES]: "Sedge Warbler", [PAIRS]: 230 },
  { [FAMILY]: "Reed Songbirds", [SPECIES]: "Reed Bunting", [PAIRS]: 210 },
  { [FAMILY]: "Reed Songbirds", [SPECIES]: "Bearded Reedling", [PAIRS]: 75 },
  { [FAMILY]: "Reed Songbirds", [SPECIES]: "Bluethroat", [PAIRS]: 40 },
  { [FAMILY]: "Gulls & Terns", [SPECIES]: "Black-headed Gull", [PAIRS]: 380 },
  { [FAMILY]: "Gulls & Terns", [SPECIES]: "Common Tern", [PAIRS]: 140 },
  { [FAMILY]: "Gulls & Terns", [SPECIES]: "Little Tern", [PAIRS]: 30 },
  { [FAMILY]: "Waders", [SPECIES]: "Northern Lapwing", [PAIRS]: 260 },
  { [FAMILY]: "Waders", [SPECIES]: "Common Redshank", [PAIRS]: 120 },
  { [FAMILY]: "Waders", [SPECIES]: "Black-tailed Godwit", [PAIRS]: 85 },
  { [FAMILY]: "Waders", [SPECIES]: "Common Snipe", [PAIRS]: 55 },
  { [FAMILY]: "Rails", [SPECIES]: "Eurasian Coot", [PAIRS]: 310 },
  { [FAMILY]: "Rails", [SPECIES]: "Common Moorhen", [PAIRS]: 150 },
  { [FAMILY]: "Rails", [SPECIES]: "Water Rail", [PAIRS]: 70 },
  { [FAMILY]: "Herons", [SPECIES]: "Grey Heron", [PAIRS]: 90 },
  { [FAMILY]: "Herons", [SPECIES]: "Little Egret", [PAIRS]: 65 },
  { [FAMILY]: "Herons", [SPECIES]: "Eurasian Bittern", [PAIRS]: 18 },
  { [FAMILY]: "Grebes", [SPECIES]: "Great Crested Grebe", [PAIRS]: 110 },
  { [FAMILY]: "Grebes", [SPECIES]: "Little Grebe", [PAIRS]: 85 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[FAMILY] != null && d[SPECIES] != null && Number.isFinite(d[PAIRS]) && d[PAIRS] > 0);
const families = [...new Set(rows.map((d) => d[FAMILY]))];
const grandTotal = rows.reduce((s, d) => s + d[PAIRS], 0);
const familyTotals = families.map((f) => rows.filter((d) => d[FAMILY] === f).reduce((s, d) => s + d[PAIRS], 0));

// level 1: the family regions inside the circle; level 2: the species inside each region
const circle = Array.from({ length: CIRCLE_SIDES }, (_, k) => [Math.cos((2 * Math.PI * k) / CIRCLE_SIDES), Math.sin((2 * Math.PI * k) / CIRCLE_SIDES)]);
const familyLayout = voronoiLevel(circle, familyTotals.map((v) => v / grandTotal), 42);
const cells = families.flatMap((f, g) => {
  const members = rows.filter((d) => d[FAMILY] === f);
  const layout = voronoiLevel(familyLayout.cells[g], members.map((d) => d[PAIRS] / familyTotals[g]), 43 + g);
  return members.map((d, k) => ({ row: d, family: g, rank: k, size: members.length, poly: layout.cells[k] }));
});

// canvas geometry: a square plot area, so the circle stays round
const size = window.ANYPLOT_SIZE;
const [marginTop, marginBottom] = [118, 92];
const plotSize = Math.min(size.height - marginTop - marginBottom, size.width - 40);
const sideMargin = (size.width - plotSize) / 2;
const pxPerUnit = plotSize / 2;

// one hue per family, its species in shades from light to dark, largest first
// (a blend with white or black keeps the hue, so every cell stays a shade of its legend color)
const shade = (c) => {
  const amount = c.size > 1 ? 0.25 - (0.55 * c.rank) / (c.size - 1) : 0;
  return Highcharts.color(t.palette[c.family]).tweenTo(Highcharts.color(amount > 0 ? "rgb(255,255,255)" : "rgb(0,0,0)"), Math.abs(amount));
};
const luminance = (color) => {
  const [r, g, b] = Highcharts.color(color).rgba.slice(0, 3).map((v) => v / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const contrast = (a, b) => (Math.max(luminance(a), luminance(b)) + 0.05) / (Math.min(luminance(a), luminance(b)) + 0.05);
const labelInk = (fill) => (contrast(fill, t.ink) >= contrast(fill, t.pageBg) ? t.ink : t.pageBg);
const closed = (poly) => [...poly, poly[0]].map(([x, y]) => [x, y]);

const cellSeries = cells.map((c) => ({
  type: "area",
  name: c.row[SPECIES],
  linkedTo: `family-${c.family}`,
  data: closed(c.poly),
  threshold: c.poly[0][1],
  color: shade(c),
  fillOpacity: 1,
  lineColor: t.pageBg,
  lineWidth: ITEM_BORDER,
  custom: { family: c.row[FAMILY], pairs: c.row[PAIRS], share: ((100 * c.row[PAIRS]) / grandTotal).toFixed(1) },
}));

const familySeries = families.map((f, g) => ({
  type: "line",
  id: `family-${g}`,
  name: f,
  data: closed(familyLayout.cells[g]),
  color: t.pageBg,
  lineWidth: GROUP_BORDER,
  legendSymbol: "rectangle",
  legendSymbolColor: t.palette[g],
  enableMouseTracking: false,
  zIndex: 3,
}));

// one label series per family, linked to it, so a legend click hides the labels with the cells
const labelSeries = families.map((f, g) => ({
  type: "scatter",
  name: `${f} labels`,
  linkedTo: `family-${g}`,
  showInLegend: false,
  enableMouseTracking: false,
  zIndex: 4,
  marker: { enabled: false },
  data: cells
    .filter((c) => c.family === g && c.row[PAIRS] / grandTotal >= LABEL_MIN_SHARE)
    .map((c) => {
      const [x, y] = polygonCentroid(c.poly);
      const cellPx = Math.sqrt(Math.abs(polygonArea(c.poly))) * pxPerUnit;
      return {
        x,
        y,
        name: c.row[SPECIES],
        share: ((100 * c.row[PAIRS]) / grandTotal).toFixed(1),
        dataLabels: {
          style: {
            color: labelInk(shade(c)),
            fontSize: `${Math.round(Math.min(20, Math.max(13, cellPx / 9)))}px`,
            width: `${Math.round(cellPx * 0.7)}px`,
          },
        },
      };
    }),
  dataLabels: {
    enabled: true,
    allowOverlap: true,
    crop: false,
    overflow: "allow",
    align: "center",
    verticalAlign: "middle",
    y: 0,
    format: "{point.name}<br><span style=\"font-weight:400\">{point.share} %</span>",
    style: { fontWeight: "600", textOutline: "none", textAlign: "center" },
  },
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop,
    marginBottom,
    marginLeft: sideMargin,
    marginRight: sideMargin,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "treemap-voronoi · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${PAIRS} counted in a wetland reserve survey: ${grandTotal.toLocaleString("en-US")} pairs, cell area by ${SPECIES.toLowerCase()}, regions by ${FAMILY.toLowerCase()}`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: { visible: false, min: -1, max: 1, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  yAxis: { visible: false, min: -1, max: 1, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  legend: {
    enabled: true,
    title: { text: FAMILY, style: { color: t.ink, fontSize: "15px", fontWeight: "600" } },
    itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "400" },
    itemHoverStyle: { color: t.ink },
    symbolHeight: 14,
    symbolWidth: 14,
    symbolRadius: 3,
  },
  tooltip: {
    headerFormat: "",
    pointFormat: "<b>{series.name}</b><br>{series.options.custom.family}: {series.options.custom.pairs} pairs ({series.options.custom.share} %)",
  },
  plotOptions: {
    series: { animation: false, cropThreshold: Infinity, turboThreshold: 0, marker: { enabled: false }, states: { inactive: { opacity: 1 } } },
    area: { trackByArea: true, stickyTracking: false },
  },
  series: [...cellSeries, ...familySeries, ...labelSeries],
});
