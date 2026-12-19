// anyplot.ai
// heatmap-clustered: Clustered Heatmap
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
// Palette positions for the row-group strip: green first, then hues clear of
// the diverging heatmap's red/blue so the strip is never read as data.
const GROUP_PALETTE_ORDER = [0, 1, 3, 5, 6, 7, 2, 4];

// Columns: set these to your data's column names
const Y = 'Sample'; // role: y
const X = 'Gene'; // role: x
const VALUE = 'Expression (z)'; // role: value
const ROW_GROUP = 'Condition'; // role: row_group

// Data: replace this block with your own long table, one object per cell
// Simulated qPCR expression (z-score): 16 samples under 3 conditions x 12
// genes from 3 functional modules, rows and columns in scrambled order on
// purpose so the clustering below recovers the hidden structure.
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function randNormal(mean, sd) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + sd * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const conditionNames = ['Control', 'Heat Shock', 'Oxidative Stress'];
const conditionAbbr = ['Ctrl', 'Heat', 'Oxid'];
const sampleCondition = [2, 0, 1, 0, 2, 1, 0, 1, 2, 0, 2, 1, 0, 1, 2, 0];
const genes = ['IL6', 'HSP90AA1', 'FOS', 'NFKB1', 'DNAJB1', 'ATF3', 'TNF', 'HSPB1', 'EGR1', 'SOD1', 'HSPA1A', 'JUN'];
const geneModule = [2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1];
// Typical z-scored response per (condition, module) pair.
const moduleEffect = [
  [-1.0, -0.5, -0.3],
  [2.2, 0.8, -0.4],
  [0.6, -0.2, 2.0],
];
const replicateCount = [0, 0, 0];
const sampleNames = sampleCondition.map((cond) => {
  replicateCount[cond] += 1;
  return `${conditionAbbr[cond]}-${replicateCount[cond]}`;
});
const data = sampleCondition.flatMap((cond, s) =>
  genes.map((gene, g) => ({
    [Y]: sampleNames[s],
    [X]: gene,
    [VALUE]: moduleEffect[cond][geneModule[g]] + randNormal(0, 0.45),
    [ROW_GROUP]: conditionNames[cond],
  }))
);

// Plot: everything below is derived from data and the constants above
const hasGroup = data.some((d) => d[ROW_GROUP] != null);
const present = data.filter((d) => d[VALUE] != null);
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

const domain = Math.max(...present.map((d) => Math.abs(d[VALUE])), 1e-9);

// Clustering distances use the present values only: a missing cell is imputed
// with its column mean for the ordering, never drawn as a value.
const colMean = colNames.map((_, c) => {
  const vals = matrix.map((row) => row[c]).filter((v) => v != null);
  return vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : 0;
});
const filled = matrix.map((row) => row.map((v, c) => (v == null ? colMean[c] : v)));

// Ward's method (centroid form), Euclidean distance. Returns the leaf order
// plus the dendrogram links, merge heights normalised to [0, 1].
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
    const height = Math.max(bestD, a.height, b.height);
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
    const hMerge = node.height / maxHeight;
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

// Consecutive rows of the same group form one strip segment.
const rowRuns = [];
rowGroups.forEach((g, i) => {
  const last = rowRuns[rowRuns.length - 1];
  if (last && last.group === g) last.end = i;
  else rowRuns.push({ group: g, start: i, end: i });
});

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
function textColorFor(color) {
  const [r, g, b] = color.startsWith('#') ? hexToRgb(color) : [0, 0, 0];
  return 0.299 * r + 0.587 * g + 0.114 * b > 150 ? '#1A1A17' : '#F0EFE8';
}

const TITLE_TEXT = 'Gene Expression Clustering · heatmap-clustered · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// Geometry in CSS px of the 1600x900 mount.
const CHART_MARGIN = [190, 200, 100, 220]; // top, right, bottom, left
const cellW = (window.ANYPLOT_SIZE.width - CHART_MARGIN[1] - CHART_MARGIN[3]) / nCols;
const cellH = (window.ANYPLOT_SIZE.height - CHART_MARGIN[0] - CHART_MARGIN[2]) / nRows;
const MARKER_RADIUS = Math.max(Math.min(cellW, cellH) / 2 - 2, 3);

const ROW_DENDRO_ROOT_X = 8;
const ROW_DENDRO_LEAF_X = 98;
const ROW_GROUPBAR_X0 = ROW_DENDRO_LEAF_X + 4;
const ROW_GROUPBAR_W = 20;
const ROW_LABEL_X = CHART_MARGIN[3] - 10;
const COL_DENDRO_LEAF_Y = CHART_MARGIN[0] - 8;
const COL_DENDRO_ROOT_Y = COL_DENDRO_LEAF_Y - 90;

const rowHeightX = (h) => ROW_DENDRO_LEAF_X - h * (ROW_DENDRO_LEAF_X - ROW_DENDRO_ROOT_X);
const colHeightY = (h) => COL_DENDRO_LEAF_Y - h * (COL_DENDRO_LEAF_Y - COL_DENDRO_ROOT_Y);

const drawn = [];
function drawAll() {
  const chart = this;
  drawn.forEach((el) => el.destroy());
  drawn.length = 0;
  const r = chart.renderer;
  const cw = chart.plotWidth / nCols;
  const ch = chart.plotHeight / nRows;
  const add = (el) => drawn.push(el.add());

  // Cells; a missing value stays an uncolored cell.
  M.forEach((row, i) =>
    row.forEach((v, j) => {
      if (v == null) return;
      add(r.rect(chart.plotLeft + j * cw + 0.5, chart.plotTop + i * ch + 0.5, cw - 1, ch - 1, 1).attr({ fill: valueFill(v), zIndex: 2 }));
    })
  );

  rowLabels.forEach((lbl, i) => {
    add(
      r
        .text(lbl, ROW_LABEL_X, chart.plotTop + (i + 0.5) * ch + 5)
        .attr({ align: 'right', zIndex: 2 })
        .css({ color: t.inkSoft, fontSize: '14px' })
    );
  });
  colLabels.forEach((lbl, j) => {
    add(
      r
        .text(lbl, chart.plotLeft + (j + 0.5) * cw, chart.plotTop + chart.plotHeight + 22)
        .attr({ align: 'center', rotation: -35, zIndex: 2 })
        .css({ color: t.inkSoft, fontSize: '14px' })
    );
  });

  // Row-group strip with its label inside each segment that is tall enough.
  if (hasGroup) {
    rowRuns.forEach((run) => {
      if (run.group == null) return;
      const y0 = chart.plotTop + run.start * ch;
      const h = (run.end - run.start + 1) * ch;
      const color = groupColor(run.group);
      add(r.rect(ROW_GROUPBAR_X0, y0 + 1, ROW_GROUPBAR_W, h - 2, 1).attr({ fill: color, zIndex: 2 }));
      if (h - 2 > run.group.length * 6.5) {
        add(
          r
            .text(run.group, ROW_GROUPBAR_X0 + ROW_GROUPBAR_W / 2 + 4, y0 + h / 2)
            .attr({ align: 'center', rotation: -90, zIndex: 3 })
            .css({ color: textColorFor(color), fontSize: '11px', fontWeight: '600' })
        );
      }
    });
  }

  const link = (pts) => r.path(pts).attr({ stroke: t.inkSoft, 'stroke-width': 1.4, fill: 'none', zIndex: 2 });
  rowDendro.links.forEach((l) => {
    const y1 = chart.plotTop + (l.pos1 + 0.5) * ch;
    const y2 = chart.plotTop + (l.pos2 + 0.5) * ch;
    const xm = rowHeightX(l.hMerge);
    add(link([['M', rowHeightX(l.h1), y1], ['L', xm, y1], ['L', xm, y2], ['L', rowHeightX(l.h2), y2]]));
  });
  colDendro.links.forEach((l) => {
    const x1 = chart.plotLeft + (l.pos1 + 0.5) * cw;
    const x2 = chart.plotLeft + (l.pos2 + 0.5) * cw;
    const ym = colHeightY(l.hMerge);
    add(link([['M', x1, colHeightY(l.h1)], ['L', x1, ym], ['L', x2, ym], ['L', x2, colHeightY(l.h2)]]));
  });

  // Diverging colorbar and group legend in the right margin.
  const barLeft = chart.plotLeft + chart.plotWidth + 55;
  const barTop = chart.plotTop + 10;
  const barWidth = 26;
  const barHeight = chart.plotHeight * 0.55;
  const segments = 60;
  const segH = barHeight / segments;
  for (let i = 0; i < segments; i++) {
    add(r.rect(barLeft, barTop + i * segH, barWidth, segH + 0.5).attr({ fill: valueFill(domain - (2 * domain * i) / (segments - 1)), zIndex: 2 }));
  }
  add(r.rect(barLeft, barTop, barWidth, barHeight).attr({ fill: 'none', stroke: t.inkSoft, 'stroke-width': 1, zIndex: 2 }));
  [[domain, 0], [0, 0.5], [-domain, 1]].forEach(([v, frac]) => {
    add(
      r
        .text(v.toFixed(1), barLeft + barWidth + 10, barTop + frac * barHeight + 5)
        .attr({ align: 'left', zIndex: 2 })
        .css({ color: t.inkSoft, fontSize: '14px' })
    );
  });
  add(r.text(VALUE, barLeft, barTop - 16).attr({ align: 'left', zIndex: 2 }).css({ color: t.inkSoft, fontSize: '14px', fontWeight: '500' }));

  if (hasGroup) {
    const legTop = barTop + barHeight + 40;
    add(r.text(ROW_GROUP, barLeft, legTop).attr({ align: 'left', zIndex: 2 }).css({ color: t.inkSoft, fontSize: '14px', fontWeight: '500' }));
    groupNames.forEach((g, k) => {
      const y = legTop + 14 + k * 26;
      add(r.rect(barLeft, y, 18, 18, 2).attr({ fill: groupColor(g), zIndex: 2 }));
      add(r.text(g, barLeft + 26, y + 14).attr({ align: 'left', zIndex: 2 }).css({ color: t.inkSoft, fontSize: '14px' }));
    });
  }
}

// Invisible scatter layer aligned to each cell: native Highcharts tooltips
// for the hand-drawn grid (the core bundle has no heatmap module).
const cellPoints = [];
M.forEach((row, i) =>
  row.forEach((v, j) => {
    if (v != null) cellPoints.push({ x: j, y: i, value: v, sample: rowLabels[i], group: rowGroups[i], gene: colLabels[j] });
  })
);

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: CHART_MARGIN,
    events: { load: drawAll, redraw: drawAll },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: TITLE_TEXT, style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' } },
  subtitle: {
    text: `Ward's-method clustering reorders ${nRows} ${Y.toLowerCase()}s × ${nCols} ${X.toLowerCase()}s from scrambled input`,
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: { visible: false, min: -0.5, max: nCols - 0.5 },
  yAxis: { visible: false, gridLineWidth: 0, min: -0.5, max: nRows - 0.5, reversed: true, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: '14px' },
    formatter: function () {
      const p = this.point;
      const grp = p.group != null ? ` (${p.group})` : '';
      return `<b>${p.sample}</b>${grp}<br/><b>${p.gene}</b><br/>z = ${p.value.toFixed(2)}`;
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      stickyTracking: false,
      marker: { enabled: true, symbol: 'circle', radius: MARKER_RADIUS, fillColor: 'rgba(0,0,0,0.001)', lineWidth: 0, states: { hover: { enabled: false } } },
    },
  },
  series: [{ type: 'scatter', name: VALUE, data: cellPoints }],
});
