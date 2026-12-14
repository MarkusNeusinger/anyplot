// anyplot.ai
// heatmap-adjacency: Network Adjacency Matrix Heatmap
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = 'Researcher A'; // role: source
const TARGET = 'Researcher B'; // role: target
const WEIGHT = 'Joint papers'; // role: weight

// Data: co-authorship network across five university research labs, one row per
// directed pair of an undirected edge (both directions listed)
const LABS = ['Neuroscience', 'Robotics', 'Genomics', 'Climate Science', 'Materials Science'];
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
}
const rand = makeLcg(42);
const people = LABS.flatMap((lab) =>
  Array.from({ length: 8 }, (_, k) => ({ name: `${lab} ${k + 1}`, lab }))
);
const rows = [];
for (let i = 0; i < people.length; i++) {
  for (let j = i + 1; j < people.length; j++) {
    const sameLab = people[i].lab === people[j].lab;
    if (rand() < (sameLab ? 0.6 : 0.07)) {
      const papers = 1 + Math.round(rand() * ((sameLab ? 12 : 4) - 1));
      rows.push({ [SOURCE]: people[i].name, [TARGET]: people[j].name, [WEIGHT]: papers });
      rows.push({ [SOURCE]: people[j].name, [TARGET]: people[i].name, [WEIGHT]: papers });
    }
  }
}
const data = rows;

// Plot: nodes ordered by lab (cluster) so the block-diagonal structure shows
// A node's lab is its name without the trailing member number
const edges = data.filter((d) => d[SOURCE] != null && d[TARGET] != null && d[WEIGHT] != null);
const labOf = (name) => String(name).replace(/\s+\d+$/, '');
const labByNode = new Map(edges.flatMap((d) => [[d[SOURCE], labOf(d[SOURCE])], [d[TARGET], labOf(d[TARGET])]]));
const labOrder = [...new Set(labByNode.values())];
const nodes = [...labByNode.keys()].sort(
  (a, b) => labOrder.indexOf(labByNode.get(a)) - labOrder.indexOf(labByNode.get(b)) || a.localeCompare(b, undefined, { numeric: true })
);
const N = nodes.length;
const index = new Map(nodes.map((name, i) => [name, i]));
const weightOf = new Map(edges.map((d) => [`${index.get(d[SOURCE])},${index.get(d[TARGET])}`, d[WEIGHT]]));
const weights = edges.map((d) => d[WEIGHT]);
const minWeight = Math.min(...weights);
const maxWeight = Math.max(...weights);

// Lab blocks as [lab, first row, row count] along the node order
const blocks = labOrder
  .map((lab) => {
    const members = nodes.map((n, i) => (labByNode.get(n) === lab ? i : -1)).filter((i) => i >= 0);
    return { lab, start: members[0], size: members.length };
  })
  .filter((b) => b.size > 0);

// imprint_seq fields ramp: interpolate the theme's [position, hex] stops
function hexToRgb(hex) {
  return [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
}
function weightFill(w) {
  const f = maxWeight === minWeight ? 0 : (w - minWeight) / (maxWeight - minWeight);
  const stops = t.seqFields;
  let k = 1;
  while (k < stops.length - 1 && f > stops[k][0]) k++;
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  const u = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  const [a, b] = [hexToRgb(c0), hexToRgb(c1)];
  return `rgb(${a.map((v, c) => Math.round(v + (b[c] - v) * u)).join(',')})`;
}

// Title: font size scaled off the 67-char baseline
const TITLE_TEXT = 'Co-authorship Network by Lab · heatmap-adjacency · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// The plot area is exactly the square matrix; margins hold titles, labels and the colorbar
const size = window.ANYPLOT_SIZE;
const MARGIN = { top: 110, right: 180, left: 190 };
const gridSpan = size.width - MARGIN.left - MARGIN.right;
const CELL = gridSpan / N;

const cells = [];
for (let row = 0; row < N; row++) {
  for (let col = 0; col < N; col++) {
    const papers = weightOf.get(`${row},${col}`) ?? 0;
    cells.push({
      x: col,
      y: row,
      color: papers > 0 ? weightFill(papers) : t.elevatedBg,
      papers,
      from: nodes[row],
      to: nodes[col],
    });
  }
}

// Decorations drawn once the chart exists: hatch, dividers, lab labels, colorbar, legend
function decorate() {
  const r = this.renderer;
  const gridLeft = this.plotLeft;
  const gridTop = this.plotTop;
  const text = (str, x, y, attrs, css) => r.text(str, x, y).attr({ zIndex: 5, ...attrs }).css({ color: t.inkSoft, ...css }).add();
  const line = (x1, y1, x2, y2, color, width, opacity = 1) =>
    r.path(['M', x1, y1, 'L', x2, y2]).attr({ stroke: color, 'stroke-width': width, opacity, zIndex: 4 }).add();
  const hatch = (x, y, s, pad) => {
    line(x + pad, y + pad, x + s - pad, y + s - pad, t.inkSoft, 1, 0.4);
    line(x + s - pad, y + pad, x + pad, y + s - pad, t.inkSoft, 1, 0.4);
  };

  // Self-pairs on the diagonal are not applicable: hatch them
  for (let i = 0; i < N; i++) hatch(gridLeft + i * CELL, gridTop + i * CELL, CELL, CELL * 0.15);

  // Block dividers and frame
  blocks.slice(1).forEach((b) => {
    line(gridLeft + b.start * CELL, gridTop, gridLeft + b.start * CELL, gridTop + gridSpan, t.inkSoft, 1.5);
    line(gridLeft, gridTop + b.start * CELL, gridLeft + gridSpan, gridTop + b.start * CELL, t.inkSoft, 1.5);
  });
  r.rect(gridLeft, gridTop, gridSpan, gridSpan).attr({ fill: 'none', stroke: t.inkSoft, 'stroke-width': 1.5, zIndex: 4 }).add();

  // Lab names at the block centers (per-node labels would crowd 40 rows)
  blocks.forEach((b) => {
    const center = (b.start + b.size / 2) * CELL;
    line(gridLeft + center, gridTop + gridSpan, gridLeft + center, gridTop + gridSpan + 6, t.inkSoft, 1);
    line(gridLeft - 6, gridTop + center, gridLeft, gridTop + center, t.inkSoft, 1);
    text(b.lab, gridLeft + center, gridTop + gridSpan + 30, { align: 'center' }, { fontSize: '16px', fontWeight: '500' });
    text(b.lab, gridLeft - 14, gridTop + center + 5, { align: 'right' }, { fontSize: '16px', fontWeight: '500' });
  });

  // Axis titles
  text('Researcher (grouped by lab)', gridLeft + gridSpan / 2, gridTop + gridSpan + 62, { align: 'center' }, { fontSize: '16px' });
  const yTitleX = 22;
  const yTitleY = gridTop + gridSpan / 2;
  text('Researcher (grouped by lab)', yTitleX, yTitleY, { align: 'center', rotation: -90, rotationOriginX: yTitleX, rotationOriginY: yTitleY }, { fontSize: '16px' });

  // Vertical colorbar to the right of the matrix
  const barLeft = gridLeft + gridSpan + 30;
  const barWidth = 22;
  const segments = 60;
  const segH = gridSpan / segments;
  for (let i = 0; i < segments; i++) {
    const w = maxWeight - ((maxWeight - minWeight) * i) / (segments - 1);
    r.rect(barLeft, gridTop + i * segH, barWidth, segH + 0.5).attr({ fill: weightFill(w), zIndex: 3 }).add();
  }
  r.rect(barLeft, gridTop, barWidth, gridSpan).attr({ fill: 'none', stroke: t.inkSoft, 'stroke-width': 1, zIndex: 4 }).add();
  [minWeight, Math.round((minWeight + maxWeight) / 2), maxWeight].forEach((w) => {
    const y = gridTop + ((maxWeight - w) / (maxWeight - minWeight)) * gridSpan;
    line(barLeft + barWidth, y, barLeft + barWidth + 5, y, t.inkSoft, 1);
    text(String(w), barLeft + barWidth + 9, y + 5, { align: 'left' }, { fontSize: '14px' });
  });
  text(WEIGHT, barLeft, gridTop - 16, { align: 'left' }, { fontSize: '15px', fontWeight: '500' });

  // Legend swatches for the two non-weighted states
  const swatch = (top, label, hatched) => {
    r.rect(barLeft, top, barWidth, barWidth).attr({ fill: t.elevatedBg, stroke: t.inkSoft, 'stroke-width': 1, zIndex: 3 }).add();
    if (hatched) hatch(barLeft, top, barWidth, barWidth * 0.15);
    text(label, barLeft + barWidth + 9, top + barWidth / 2 + 5, { align: 'left' }, { fontSize: '14px' });
  };
  swatch(gridTop + gridSpan + 20, 'No papers', false);
  swatch(gridTop + gridSpan + 20 + barWidth + 12, 'Self-pair (n/a)', true);
}

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [MARGIN.top, MARGIN.right, size.height - MARGIN.top - gridSpan, MARGIN.left],
    events: { load: decorate },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE_TEXT,
    style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' },
  },
  subtitle: {
    text: `${N} researchers across ${blocks.length} labs, ordered by lab to expose block-diagonal collaboration clusters`,
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: { visible: false, min: -0.5, max: N - 0.5 },
  yAxis: { visible: false, gridLineWidth: 0, min: -0.5, max: N - 0.5, reversed: true, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: '13px' },
    formatter: function () {
      const p = this.point;
      if (p.from === p.to) return `<b>${p.from}</b><br/>Self-pair — not applicable`;
      return p.papers > 0
        ? `<b>${p.from} ↔ ${p.to}</b><br/>${p.papers} joint paper${p.papers === 1 ? '' : 's'}`
        : `<b>${p.from} ↔ ${p.to}</b><br/>No collaboration`;
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      turboThreshold: 0,
      stickyTracking: false,
      marker: { enabled: true, symbol: 'square', radius: CELL / 2 - 0.5, lineWidth: 0, states: { hover: { enabled: false } } },
    },
  },
  series: [{ type: 'scatter', name: 'Collaboration', data: cells }],
});
