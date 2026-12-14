// anyplot.ai
// heatmap-adjacency: Network Adjacency Matrix Heatmap
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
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

// The plot area is exactly the square matrix; margins hold titles, labels and the colorbar row
const size = window.ANYPLOT_SIZE;
const MARGIN = { top: 150, bottom: 100, left: 190 };
const gridSpan = Math.min(size.width - MARGIN.left - 30, size.height - MARGIN.top - MARGIN.bottom);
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
const selfPairs = nodes.map((name, i) => ({ x: i, y: i, from: name, to: name, papers: 0 }));

// Lab names sit at the block centers (per-node labels would crowd 40 rows)
const labAt = new Map(blocks.map((b) => [b.start + (b.size - 1) / 2, b.lab]));
const labAxis = {
  min: -0.5,
  max: N - 0.5,
  startOnTick: false,
  endOnTick: false,
  tickPositions: [...labAt.keys()],
  tickLength: 6,
  tickColor: t.inkSoft,
  lineWidth: 0,
  gridLineWidth: 0,
  title: { text: 'Researcher (grouped by lab)', style: { color: t.inkSoft, fontSize: '16px' } },
  labels: { formatter: function () { return labAt.get(this.value); }, style: { color: t.inkSoft, fontSize: '16px', fontWeight: '500' } },
  plotLines: blocks.slice(1).map((b) => ({ value: b.start - 0.5, color: t.inkSoft, width: 1.5, zIndex: 4 })),
};

// Colorbar for the weight scale, drawn once the chart exists: a gradient over the ramp stops
function drawColorbar() {
  const r = this.renderer;
  const barW = 300;
  const barH = 16;
  const barTop = 82;
  const ink = { color: t.inkSoft, fontSize: '14px' };
  r.text(WEIGHT, this.plotLeft, barTop - 10).css({ ...ink, fontWeight: '500' }).add();
  r.rect(this.plotLeft, barTop, barW, barH)
    .attr({ fill: { linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 }, stops: t.seqFields }, stroke: t.inkSoft, 'stroke-width': 1 })
    .add();
  [minWeight, Math.round((minWeight + maxWeight) / 2), maxWeight].forEach((w) => {
    const x = this.plotLeft + ((w - minWeight) / (maxWeight - minWeight)) * barW;
    r.path(['M', x, barTop + barH, 'L', x, barTop + barH + 5]).attr({ stroke: t.inkSoft, 'stroke-width': 1 }).add();
    r.text(String(w), x, barTop + barH + 21).attr({ align: 'center' }).css(ink).add();
  });
}

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [MARGIN.top, size.width - MARGIN.left - gridSpan, size.height - MARGIN.top - gridSpan, MARGIN.left],
    plotBorderColor: t.inkSoft,
    plotBorderWidth: 1.5,
    events: { load: drawColorbar },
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
  xAxis: labAxis,
  yAxis: { ...labAxis, reversed: true },
  legend: {
    floating: true,
    align: 'right',
    verticalAlign: 'top',
    x: 0,
    y: 78,
    symbolRadius: 0,
    itemStyle: { color: t.inkSoft, fontSize: '14px', fontWeight: '400' },
    itemHoverStyle: { color: t.ink },
  },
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
    series: { animation: false, stickyTracking: false, states: { hover: { enabled: false } } },
    scatter: { turboThreshold: 0 },
  },
  series: [
    {
      type: 'scatter',
      name: 'Collaboration',
      showInLegend: false,
      data: cells,
      marker: { enabled: true, symbol: 'square', radius: CELL / 2 - 0.5, lineWidth: 0 },
    },
    {
      type: 'scatter',
      name: 'No papers',
      data: [],
      marker: { enabled: true, symbol: 'square', radius: 7, fillColor: t.elevatedBg, lineColor: t.inkSoft, lineWidth: 1 },
    },
    {
      type: 'scatter',
      name: 'Self-pair (n/a)',
      data: selfPairs,
      color: t.inkSoft,
      opacity: 0.55,
      marker: { enabled: true, symbol: 'cross', radius: CELL * 0.3, lineWidth: 1.2, lineColor: t.inkSoft, fillColor: 'transparent' },
    },
  ],
});
