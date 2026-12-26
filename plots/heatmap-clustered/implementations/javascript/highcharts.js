// anyplot.ai
// heatmap-clustered: Clustered Heatmap
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-19
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
// Palette positions for the row-group strip: green first, then hues clear of
// the diverging heatmap's red/blue so the strip is never read as data.
const GROUP_PALETTE_ORDER = [0, 1, 3, 5, 6, 7, 2, 4];
// A joint is never drawn lower than this share of the tree's height.
const MIN_JOINT_HEIGHT = 0.1;
// Missing cells are drawn in this neutral grey, never in a ramp color.
const MISSING_FILL = '#8A897F';

// Columns: set these to your data's column names
const Y = 'District'; // role: y
const X = 'Indicator'; // role: x
const VALUE = 'Level (z-score per indicator)'; // role: value
const ROW_GROUP = 'Kind'; // role: row_group

// Data: replace this block with your own long table, one object per cell
// Invented city districts: 20 districts of 4 kinds x 12 indicators. Each
// indicator is standardized over all districts (mean 0, standard deviation 1).
// Rows and columns are in scrambled order on purpose so the clustering below
// recovers the structure; three districts have a profile of their own.
let seed = 7;
function rand() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 4294967296;
}
function randNormal(mean, sd) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + sd * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const kindNames = ['Center', 'Suburb', 'Industrial', 'Inner ring'];
const indicators = [
  'Rent',
  'Median age',
  'Green space',
  'Traffic noise',
  'Job density',
  'Transit access',
  'Industrial land',
  'Population density',
  'Income',
  'School places',
  'Shops',
  'Air quality',
];
// Typical level of each indicator per kind, in units of its spread.
const kindEffect = [
  [1.4, -0.3, -1.0, 1.2, 1.6, 1.5, -0.8, 1.3, 0.6, 0.0, 1.6, -0.8],
  [0.3, 0.8, 1.2, -1.1, -1.0, -0.9, -0.7, -1.0, 0.9, 1.0, -0.5, 1.0],
  [-1.2, 0.2, -0.7, 0.7, 0.5, -0.2, 2.0, -0.6, -1.0, -1.1, -0.9, -1.4],
  [0.2, -1.0, -0.2, 0.6, 0.2, 0.9, 0.1, 1.0, -0.4, -0.2, 0.6, -0.3],
];
// [name, kind, fits no cluster]
const districts = [
  ['Willow Glen', 1, false],
  ['Slagworks', 2, false],
  ['Crown Square', 0, false],
  ['Tannery Row', 3, false],
  ['Larkfield', 1, false],
  ['Canal Bend', 3, true],
  ['Dockside', 2, false],
  ['Old Market', 0, false],
  ['Birchmere', 1, false],
  ['Elm Junction', 3, false],
  ['Foxhollow', 1, true],
  ['Kiln Yard', 2, false],
  ['Guild Row', 0, false],
  ['Bridgeport', 3, false],
  ['Oak Terrace', 1, false],
  ['Mint Court', 0, true],
  ['Rail Depot', 2, false],
  ['Cathedral Hill', 0, false],
  ['Meadowvale', 1, false],
  ['Brewers Gate', 3, false],
];
const rawLevels = districts.map(([, kind, odd]) =>
  indicators.map((_, c) => randNormal(kindEffect[kind][c], odd ? 1.0 : 0.45))
);
const levelMean = indicators.map((_, c) => rawLevels.reduce((s, row) => s + row[c], 0) / rawLevels.length);
const levelSd = indicators.map((_, c) =>
  Math.sqrt(rawLevels.reduce((s, row) => s + (row[c] - levelMean[c]) ** 2, 0) / rawLevels.length)
);
const data = districts.flatMap(([name, kind], r) =>
  indicators.map((indicator, c) => ({
    [Y]: name,
    [X]: indicator,
    [VALUE]: (rawLevels[r][c] - levelMean[c]) / levelSd[c],
    [ROW_GROUP]: kindNames[kind],
  }))
);

// Plot: everything below is derived from data and the constants above
const hasGroup = data.some((d) => d[ROW_GROUP] != null);
const rowNames = [...new Set(data.map((d) => d[Y]))];
const colNames = [...new Set(data.map((d) => d[X]))];
const nRows = rowNames.length;
const nCols = colNames.length;
const rowIndex = new Map(rowNames.map((n, i) => [n, i]));
const colIndex = new Map(colNames.map((n, i) => [n, i]));
const matrix = rowNames.map(() => colNames.map(() => null));
const rowGroupOf = rowNames.map(() => null);
data.forEach((d) => {
  const i = rowIndex.get(d[Y]);
  matrix[i][colIndex.get(d[X])] = d[VALUE];
  if (d[ROW_GROUP] != null) rowGroupOf[i] = d[ROW_GROUP];
});
const groupNames = [...new Set(rowGroupOf.filter((g) => g != null))];
const groupColor = (g) => t.palette[GROUP_PALETTE_ORDER[groupNames.indexOf(g) % GROUP_PALETTE_ORDER.length]];

// Symmetric color range of +-3 standard deviations: the color bar reads -3 to 3.
const domain = 3;

// Clustering distances use the present values only: a missing cell is imputed
// with its column mean for the ordering, never drawn as a value.
const colMean = colNames.map((_, c) => {
  const vals = matrix.map((row) => row[c]).filter((v) => v != null);
  return vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : 0;
});
const filled = matrix.map((row) => row.map((v, c) => (v == null ? colMean[c] : v)));

// Ward's method (centroid form), Euclidean distance. Returns the leaf order
// plus the dendrogram links; merge heights are Ward distances (as scipy
// reports them), normalised to [0, 1] and never below MIN_JOINT_HEIGHT.
function buildDendrogram(vectors) {
  let clusters = vectors.map((v, i) => ({ members: [i], minMember: i, size: 1, centroid: v.slice(), height: 0, left: null, right: null }));
  while (clusters.length > 1) {
    let bi = -1;
    let bj = -1;
    let bestD = Infinity;
    for (let i = 0; i < clusters.length; i++) {
      for (let j = i + 1; j < clusters.length; j++) {
        const a = clusters[i];
        const b = clusters[j];
        let sq = 0;
        for (let k = 0; k < a.centroid.length; k++) sq += (a.centroid[k] - b.centroid[k]) ** 2;
        const wardD = ((a.size * b.size) / (a.size + b.size)) * sq;
        if (wardD < bestD) {
          bestD = wardD;
          bi = i;
          bj = j;
        }
      }
    }
    const a = clusters[bi];
    const b = clusters[bj];
    const left = a.minMember <= b.minMember ? a : b;
    const right = left === a ? b : a;
    const size = a.size + b.size;
    const centroid = a.centroid.map((v, k) => (v * a.size + b.centroid[k] * b.size) / size);
    // Clamp so a merge is never drawn lower than either child.
    const height = Math.max(Math.sqrt(2 * bestD), a.height, b.height);
    clusters = clusters.filter((_, idx) => idx !== bi && idx !== bj);
    clusters.push({ members: [...left.members, ...right.members], minMember: left.minMember, size, centroid, height, left, right });
  }
  const root = clusters[0];
  const posOf = new Map(root.members.map((leaf, pos) => [leaf, pos]));
  const maxHeight = root.height || 1;
  const links = [];
  function walk(node) {
    if (!node.left) return { pos: posOf.get(node.members[0]), h: 0 };
    const l = walk(node.left);
    const r = walk(node.right);
    const hMerge = Math.max(node.height / maxHeight, MIN_JOINT_HEIGHT, l.h, r.h);
    links.push({ pos1: l.pos, h1: l.h, pos2: r.pos, h2: r.h, hMerge });
    return { pos: (l.pos + r.pos) / 2, h: hMerge };
  }
  walk(root);
  return { order: root.members, links };
}

const rowDendro = buildDendrogram(filled);
const colDendro = buildDendrogram(colNames.map((_, c) => filled.map((row) => row[c])));
const M = rowDendro.order.map((r) => colDendro.order.map((c) => matrix[r][c]));
const rowLabels = rowDendro.order.map((r) => rowNames[r]);
const colLabels = colDendro.order.map((c) => colNames[c]);
const rowGroups = rowDendro.order.map((r) => rowGroupOf[r]);

// Diverging ramp from the theme's field stops (page color at zero).
const hexToRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const divStops = t.divFields.map(([pos, hex]) => [pos, hexToRgb(hex)]);
function valueFill(v) {
  const f = Math.min(1, Math.max(0, (v + domain) / (2 * domain)));
  let k = 1;
  while (k < divStops.length - 1 && f > divStops[k][0]) k++;
  const [p0, c0] = divStops[k - 1];
  const [p1, c1] = divStops[k];
  const u = (f - p0) / (p1 - p0);
  return `rgb(${c0.map((c, i) => Math.round(c + (c1[i] - c) * u)).join(',')})`;
}

const TITLE_TEXT = 'City Districts · heatmap-clustered · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// Geometry. One coordinate system holds everything: a cell is one unit wide
// and tall, centred on its (column, row) index; the dendrograms, the strip,
// the row labels and the colorbar sit beside the cells in the same units.
// Pixel sizes (CSS px of the 1600x900 mount) are converted to units below.
const MARGIN = { top: 80, right: 10, bottom: 95, left: 10 };
const LABEL_W = 118; // row names, right of the cells
const STRIP_W = hasGroup ? 22 : 0; // touches the row tree and the cells
const GAP = 6;
const ROW_DENDRO_W = 90;
const COL_DENDRO_H = 90;
const RIGHT_W = 380; // row names, colorbar, its labels and the legend
const plotW = window.ANYPLOT_SIZE.width - MARGIN.left - MARGIN.right;
const plotH = window.ANYPLOT_SIZE.height - MARGIN.top - MARGIN.bottom;
const leftPx = STRIP_W + ROW_DENDRO_W;
const cellW = (plotW - leftPx - RIGHT_W) / nCols;
const cellH = (plotH - COL_DENDRO_H - GAP) / nRows;
// A pixel distance left of the cells / above the cells / right of the cells, in units.
const xLeft = (px) => -0.5 - px / cellW;
const xRight = (px) => nCols - 0.5 + px / cellW;
const yUp = (px) => -0.5 - px / cellH;

const xStripCenter = xLeft(STRIP_W / 2);
const xRowLeaf = xLeft(STRIP_W);
const xRowRoot = xLeft(leftPx);
const yColLeaf = yUp(GAP);
const yColRoot = yUp(GAP + COL_DENDRO_H);
const rowHeightX = (h) => xRowLeaf + h * (xRowRoot - xRowLeaf);
const colHeightY = (h) => yColLeaf + h * (yColRoot - yColLeaf);

// Dendrogram paths: one polyline per link, separated by null.
const rowPath = rowDendro.links.flatMap((l) => [
  [rowHeightX(l.h1), l.pos1],
  [rowHeightX(l.hMerge), l.pos1],
  [rowHeightX(l.hMerge), l.pos2],
  [rowHeightX(l.h2), l.pos2],
  null,
]);
const colPath = colDendro.links.flatMap((l) => [
  [l.pos1, colHeightY(l.h1)],
  [l.pos1, colHeightY(l.hMerge)],
  [l.pos2, colHeightY(l.hMerge)],
  [l.pos2, colHeightY(l.h2)],
  null,
]);

// Cells; a missing value is still drawn, in the neutral grey.
const cellPoints = [];
M.forEach((row, i) =>
  row.forEach((v, j) => {
    cellPoints.push({ x: j, y: i, color: v == null ? MISSING_FILL : valueFill(v), value: v, sample: rowLabels[i], group: rowGroups[i], gene: colLabels[j] });
  })
);

// Diverging colorbar right of the row names: stacked squares plus round ticks.
const BAR_STEPS = 60;
const barTop = 0;
const barRows = nRows * 0.55;
const barX = xRight(LABEL_W + 36);
const barY = (v) => barTop + ((domain - v) / (2 * domain)) * barRows;
const barCells = Array.from({ length: BAR_STEPS }, (_, k) => {
  const v = domain - ((2 * domain) / (BAR_STEPS - 1)) * k;
  return { x: barX, y: barY(v), color: valueFill(v) };
});
const tickValues = [];
// Round tick step (1, 2 or 5 times a power of ten) giving about 6 ticks.
const rawStep = (2 * domain) / 6;
const stepBase = 10 ** Math.floor(Math.log10(rawStep));
const tickStep = [1, 2, 5, 10].map((m) => m * stepBase).find((s) => s >= rawStep);
for (let v = Math.ceil(-domain / tickStep) * tickStep; v <= domain; v += tickStep) tickValues.push(Math.round(v / tickStep) * tickStep);
const barTicks = tickValues.map((v) => ({ x: barX, y: barY(v), name: String(v) }));

// The built-in square marker is always w = h, so each rectangle size gets its
// own marker symbol: a rectangle of the given pixel size around the point.
const defineRect = (name, w, h) => {
  Highcharts.SVGRenderer.prototype.symbols[name] = (x, y, mw, mh) => {
    const cx = x + mw / 2;
    const cy = y + mh / 2;
    return ['M', cx - w / 2, cy - h / 2, 'L', cx + w / 2, cy - h / 2, 'L', cx + w / 2, cy + h / 2, 'L', cx - w / 2, cy + h / 2, 'Z'];
  };
  return name;
};
const CELL_SYMBOL = defineRect('anyplotCell', cellW - 1, cellH - 1);
const STRIP_SYMBOL = defineRect('anyplotStrip', STRIP_W, cellH - 1);
const BAR_SYMBOL = defineRect('anyplotBar', 26, (barRows * cellH) / BAR_STEPS + 1);

const labelStyle = { color: t.inkSoft, fontSize: '14px', fontWeight: '400', textOutline: 'none' };
const noInteraction = { enableMouseTracking: false, showInLegend: false, marker: { enabled: false }, states: { inactive: { opacity: 1 } } };
const labelSeries = (name, points, align, dx) => ({
  ...noInteraction,
  type: 'scatter',
  name,
  data: points,
  dataLabels: { enabled: true, format: '{point.name}', align, verticalAlign: 'middle', x: dx, y: 0, allowOverlap: true, crop: false, overflow: 'allow', style: labelStyle },
});

const stripSeries = groupNames.map((g) => ({
  type: 'scatter',
  name: g,
  color: groupColor(g),
  legendSymbol: 'rectangle',
  enableMouseTracking: false,
  states: { inactive: { opacity: 1 } },
  marker: { symbol: STRIP_SYMBOL, radius: 4, lineWidth: 0, states: { hover: { enabled: false } } },
  data: rowGroups.map((rg, i) => (rg === g ? { x: xStripCenter, y: i } : null)).filter((p) => p != null),
}));

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: TITLE_TEXT, style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' } },
  subtitle: {
    text: `Ward's-method clustering reorders ${nRows} ${Y.toLowerCase()}s × ${nCols} ${X.toLowerCase()}s from scrambled input`,
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: {
    min: xLeft(leftPx),
    max: xRight(RIGHT_W),
    categories: colLabels,
    tickPositions: colLabels.map((_, j) => j),
    startOnTick: false,
    endOnTick: false,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { rotation: -35, align: 'right', x: 8, y: 22, style: { color: t.inkSoft, fontSize: '14px' } },
  },
  yAxis: {
    visible: false,
    gridLineWidth: 0,
    min: yUp(GAP + COL_DENDRO_H),
    max: nRows - 0.5,
    reversed: true,
    startOnTick: false,
    endOnTick: false,
  },
  legend: {
    enabled: hasGroup,
    floating: true,
    layout: 'vertical',
    align: 'right',
    verticalAlign: 'bottom',
    x: -MARGIN.right,
    y: -MARGIN.bottom - 20,
    itemStyle: { color: t.inkSoft, fontSize: '14px', fontWeight: '400' },
    itemMarginBottom: 6,
    symbolWidth: 18,
    symbolHeight: 18,
    symbolRadius: 2,
    title: { text: ROW_GROUP, style: { color: t.inkSoft, fontSize: '14px', fontWeight: '500' } },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: '14px' },
    formatter: function () {
      const p = this.point;
      const grp = p.group != null ? ` (${p.group})` : '';
      const shown = p.value == null ? 'missing' : p.value.toFixed(2);
      return `<b>${p.sample}</b>${grp}<br/><b>${p.gene}</b><br/>${VALUE}: ${shown}`;
    },
  },
  plotOptions: {
    // A legend click changes nothing: the strip stays whole.
    series: { animation: false, cropThreshold: Infinity, events: { legendItemClick: () => false } },
    scatter: { stickyTracking: false },
    line: { ...noInteraction, lineWidth: 1.4, color: t.inkSoft },
  },
  series: [
    {
      type: 'scatter',
      name: VALUE,
      showInLegend: false,
      data: cellPoints,
      marker: { symbol: CELL_SYMBOL, radius: 4, lineWidth: 0, states: { hover: { enabled: false } } },
    },
    { type: 'line', name: 'Row dendrogram', data: rowPath },
    { type: 'line', name: 'Column dendrogram', data: colPath },
    ...stripSeries,
    labelSeries('Row labels', rowLabels.map((name, i) => ({ x: nCols - 0.5, y: i, name })), 'left', 8),
    {
      ...noInteraction,
      type: 'scatter',
      name: 'Colorbar',
      data: barCells,
      marker: { symbol: BAR_SYMBOL, radius: 4, lineWidth: 0, enabled: true },
    },
    labelSeries('Colorbar ticks', barTicks, 'left', 22),
    labelSeries('Colorbar title', [{ x: barX, y: barTop - 1.0, name: VALUE }], 'left', -13),
  ],
});
