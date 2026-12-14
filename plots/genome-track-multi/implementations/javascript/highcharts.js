// anyplot.ai
// genome-track-multi: Genome Track Viewer
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
// Relative pane heights per track and the gap between panes, in percent of the plot height
const TRACK_WEIGHT = [18, 26, 23, 17]; // genes, coverage, variants, regulatory, in the order the tracks appear
const TRACK_GAP = 5.5;
const STRAND_ARROW = { "+": "▶", "-": "◀" }; // chevron pointing along the strand
const VALUE_LABEL = { coverage: "read depth", variants: "QUAL" }; // quantity and unit named on each quantitative track
const FEATURE_ROW = 1; // feature tracks draw their rectangles on one row of a 0-2 axis

// Columns: set these to your data's column names
const CHROM = "chromosome"; // role: chromosome
const START = "start"; // role: start
const END = "end"; // role: end
const TRACK = "track"; // role: track
const FEATURE = "feature_type"; // role: feature_type
const VALUE = "value"; // role: value
const STRAND = "strand"; // role: strand

// Data: replace this block with your own features, one object per row
// (chr7:2,050,000-2,075,000, a 25 kb window of the fictional ZNF-142 locus)
const geneExons = [
  [2050400, 2050650],
  [2053100, 2053420],
  [2057800, 2058050],
  [2061200, 2061600],
  [2065400, 2065700],
  [2070800, 2071250],
];
const geneRows = geneExons.map(([s, e]) => ({
  [CHROM]: "chr7", [START]: s, [END]: e, [TRACK]: "genes", [FEATURE]: "exon", [VALUE]: null, [STRAND]: "+",
}));
// Read depth in 200 bp bins, higher over the exons
const coverageRows = Array.from({ length: 125 }, (_, i) => {
  const s = 2050000 + i * 200;
  const depth = geneExons.reduce(
    (sum, [es, ee]) => sum + 42 * Math.exp(-(((s + 100 - (es + ee) / 2) ** 2) / (2 * 350 ** 2))),
    9
  );
  return { [CHROM]: "chr7", [START]: s, [END]: s + 200, [TRACK]: "coverage", [FEATURE]: "depth", [VALUE]: Math.round(depth), [STRAND]: null };
});
// Variants carry a Phred-like quality score (0-60)
const variantRows = [
  [2050900, 34, "SNP"],
  [2051700, 18, "indel"],
  [2052600, 47, "SNP"],
  [2054200, 12, "SNP"],
  [2056100, 29, "indel"],
  [2058700, 55, "SNP"],
  [2059500, 22, "SNP"],
  [2062400, 41, "indel"],
  [2063900, 15, "SNP"],
  [2066200, 38, "SNP"],
  [2067600, 26, "indel"],
  [2069300, 51, "SNP"],
  [2072100, 19, "SNP"],
  [2073400, 33, "indel"],
].map(([pos, quality, type]) => ({
  [CHROM]: "chr7", [START]: pos, [END]: pos, [TRACK]: "variants", [FEATURE]: type, [VALUE]: quality, [STRAND]: null,
}));
const regulatoryRows = [
  [2050050, 2050380, "promoter"],
  [2054700, 2055300, "enhancer"],
  [2068400, 2069100, "enhancer"],
].map(([s, e, kind]) => ({
  [CHROM]: "chr7", [START]: s, [END]: e, [TRACK]: "regulatory", [FEATURE]: kind, [VALUE]: null, [STRAND]: null,
}));
const data = [...geneRows, ...coverageRows, ...variantRows, ...regulatoryRows];

// Plot: reads only data and the constants above
const regionStart = Math.min(...data.map((d) => d[START]));
const regionEnd = Math.max(...data.map((d) => d[END]));
const chromosome = data[0][CHROM];
const tracks = [...new Set(data.map((d) => d[TRACK]))];
const rowsOf = (track) => data.filter((d) => d[TRACK] === track);
const typesOf = (rows) => [...new Set(rows.map((d) => d[FEATURE]))];
const label = (s) => String(s ?? "").charAt(0).toUpperCase() + String(s ?? "").slice(1);
const maxOf = (rows) => Math.max(1, ...rows.map((d) => d[VALUE]).filter((v) => v != null));

const shading = Highcharts.color(t.elevatedBg).setOpacity(0.5).get();
const trackTitleStyle = { color: t.inkSoft, fontSize: "16px", fontWeight: "600", whiteSpace: "nowrap" };

// Pane geometry: weights scaled to fill 100 % with a gap between panes
const weightSum = tracks.reduce((sum, _, i) => sum + (TRACK_WEIGHT[i] ?? 20), 0);
const scale = (100 - TRACK_GAP * (tracks.length - 1)) / weightSum;
let cursor = 0;
const yAxis = tracks.map((name, i) => {
  const height = (TRACK_WEIGHT[i] ?? 20) * scale;
  const top = cursor;
  cursor += height + TRACK_GAP;
  const rows = rowsOf(name);
  const quantitative = rows.some((d) => d[VALUE] != null);
  const limit = quantitative ? maxOf(rows) * 1.18 : 2;
  return {
    title: { text: quantitative && VALUE_LABEL[name] ? `${label(name)} (${VALUE_LABEL[name]})` : label(name), align: "high", rotation: 0, textAlign: "left", x: 0, y: -6, style: trackTitleStyle },
    top: `${top}%`,
    height: `${height}%`,
    offset: 0,
    lineWidth: 0,
    tickLength: 0,
    min: 0,
    max: limit,
    startOnTick: false,
    endOnTick: false,
    gridLineColor: t.grid,
    gridLineWidth: quantitative ? 1 : 0,
    labels: { enabled: quantitative, style: { color: t.inkSoft, fontSize: "14px" } },
    plotBands: i % 2 === 0 ? [{ from: 0, to: limit, color: shading }] : [],
  };
});

const series = [];
const lineSeries = (axis, d, color, width, name, legend) => ({
  type: "line",
  yAxis: axis,
  data: [
    [d[START], FEATURE_ROW],
    [d[END], FEATURE_ROW],
  ],
  color,
  lineWidth: width,
  linecap: "square",
  marker: { enabled: false },
  enableMouseTracking: false,
  name,
  showInLegend: legend,
});

// Gene track: thick segments are exons, thin segments the introns between them, arrows the strand
const geneAxis = 0;
const exons = rowsOf(tracks[geneAxis]);
const introns = exons.slice(0, -1).map((d, i) => ({ [START]: d[END], [END]: exons[i + 1][START] }));
exons.forEach((d, i) => series.push(lineSeries(geneAxis, d, t.palette[0], 22, "Exon", i === 0)));
introns.forEach((d, i) => series.push(lineSeries(geneAxis, d, t.palette[0], 3, "Intron", i === 0)));
series.push({
  type: "scatter",
  yAxis: geneAxis,
  data: introns.map((d) => ({ x: (d[START] + d[END]) / 2, y: FEATURE_ROW })),
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: STRAND_ARROW[exons[0][STRAND]] ?? "▶",
    allowOverlap: true,
    verticalAlign: "middle",
    y: 1,
    style: { color: t.palette[0], fontSize: "13px", fontWeight: "700", textOutline: "none" },
  },
});

// Coverage track: filled area of read depth
series.push({
  type: "area",
  yAxis: 1,
  name: "Read Depth",
  data: rowsOf(tracks[1]).map((d) => [(d[START] + d[END]) / 2, d[VALUE]]),
  color: t.palette[1],
  fillOpacity: 0.35,
  lineWidth: 2,
  marker: { enabled: false },
  threshold: 0,
  showInLegend: true,
});

// Variant track: lollipops (thin stem plus marker head), quality sets the height
const variantAxis = 2;
const variantPoints = rowsOf(tracks[variantAxis]);
typesOf(variantPoints).forEach((type, i) => {
  const points = variantPoints.filter((d) => d[FEATURE] === type).map((d) => [d[START], d[VALUE]]);
  series.push({
    type: "column",
    yAxis: variantAxis,
    data: points,
    color: t.palette[2 + i],
    pointWidth: 3,
    borderWidth: 0,
    enableMouseTracking: false,
    showInLegend: false,
  });
  series.push({
    type: "scatter",
    yAxis: variantAxis,
    name: label(type),
    data: points,
    color: t.palette[2 + i],
    marker: { symbol: i === 0 ? "circle" : "diamond", radius: i === 0 ? 7 : 8, lineWidth: 0 },
    showInLegend: true,
  });
});

// Regulatory track: one colored rectangle per element, one color per kind
const regulatoryAxis = 3;
const elements = rowsOf(tracks[regulatoryAxis]);
const regulatoryKinds = typesOf(elements);
elements.forEach((d) => {
  const kind = regulatoryKinds.indexOf(d[FEATURE]);
  const first = elements.findIndex((r) => r[FEATURE] === d[FEATURE]) === elements.indexOf(d);
  series.push(lineSeries(regulatoryAxis, d, t.palette[5 + kind], 22, label(d[FEATURE]), first));
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "line", backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "genome-track-multi · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    min: regionStart,
    max: regionEnd,
    title: { text: `Genomic Position — ${chromosome} (bp)`, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return Highcharts.numberFormat(this.value, 0, ".", ",");
      },
    },
  },
  yAxis,
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    formatter() {
      const pos = Highcharts.numberFormat(this.x, 0, ".", ",");
      if (this.series.type === "line") return `<b>${this.series.name}</b><br/>pos ${pos}`;
      return `<b>${this.series.name}</b><br/>pos ${pos}<br/>value ${this.y}`;
    },
  },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: true } } },
  },
  series,
});
