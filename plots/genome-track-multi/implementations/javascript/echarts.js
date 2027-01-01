// anyplot.ai
// genome-track-multi: Genome Track Viewer
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: the track kinds this plot type draws, with their heights in px
const GENES = "genes";
const COVERAGE = "coverage";
const VARIANTS = "variants";
const REGULATORY = "regulatory";
const KIND_HEIGHT = { [GENES]: 190, [COVERAGE]: 170, [VARIANTS]: 190, [REGULATORY]: 150 };
const UNIT_LABEL = { [COVERAGE]: "Depth (×)", [VARIANTS]: "Quality (Phred)" };

// Columns: set these to your data's column names
const CHROMOSOME = "chromosome"; // role: chromosome
const START = "start"; // role: start
const END = "end"; // role: end
const TRACK = "track"; // role: track
const FEATURE_TYPE = "feature_type"; // role: feature_type
const VALUE = "value"; // role: value
const STRAND = "strand"; // role: strand
const LABEL = "label"; // role: label

// Data: replace this block with your own records, one object per genomic feature
const data = (() => {
  const chrom = "chr7";
  const regionStart = 140700000;
  const regionEnd = 140720000;
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };

  const genes = [
    { name: "CDK19L", strand: "+", exons: [[140701000, 140701500], [140702800, 140703400], [140704600, 140705100], [140706400, 140707000], [140707600, 140708000]] },
    { name: "SLC52B", strand: "-", exons: [[140710500, 140711100], [140712300, 140712900], [140714000, 140714600], [140715800, 140716400], [140717800, 140718500]] },
  ];
  const variants = [
    [140701200, 42, "SNP"], [140702900, 55, "SNP"], [140703600, 28, "Indel"], [140704800, 60, "SNP"], [140706100, 33, "SNP"],
    [140707800, 47, "Indel"], [140709200, 38, "SNP"], [140710700, 52, "SNP"], [140711900, 25, "Indel"], [140713100, 58, "SNP"],
    [140714300, 30, "SNP"], [140715600, 44, "Indel"], [140716900, 36, "SNP"], [140718100, 50, "SNP"], [140719300, 40, "Indel"],
  ];
  const regulatory = [
    ["Promoter", 140700550, 140701000], ["Enhancer", 140708800, 140709400],
    ["Promoter", 140718150, 140718650], ["Enhancer", 140719200, 140719800],
  ];
  const insideExon = (pos) => genes.some((g) => g.exons.some(([s, e]) => pos >= s && pos <= e));

  const row = (track, start, end, featureType, value, strand, label) => ({
    [CHROMOSOME]: chrom, [START]: start, [END]: end, [TRACK]: track,
    [FEATURE_TYPE]: featureType, [VALUE]: value, [STRAND]: strand, [LABEL]: label,
  });
  const rows = [];
  genes.forEach((g) => g.exons.forEach(([s, e]) => rows.push(row("genes", s, e, "exon", null, g.strand, g.name))));
  for (let x = regionStart; x <= regionEnd; x += 200) {
    const depth = 18 + 6 * Math.sin((x - regionStart) / 2200) + (insideExon(x) ? 20 : 0) + (rand() - 0.5) * 6;
    rows.push(row("coverage", x, x, null, Math.max(2, Math.round(depth * 10) / 10), null, null));
  }
  variants.forEach(([pos, quality, type]) => rows.push(row("variants", pos, pos, type, quality, null, null)));
  regulatory.forEach(([name, s, e]) => rows.push(row("regulatory", s, e, name, null, null, name)));
  return rows;
})();

// Plot: reads only data and the constants above
const CHROM = data[0][CHROMOSOME];
const num = (v) => v != null && Number.isFinite(v);
const unique = (values) => [...new Set(values.filter((v) => v != null))];
// A track's kind comes from the shape of its rows, so any track names work: a strand marks genes,
// no feature type marks coverage, a value marks variants, the rest are regulatory elements
const rowsByTrack = {};
data.forEach((d) => (rowsByTrack[d[TRACK]] ??= []).push(d));
const kindOf = (rows) =>
  rows.some((d) => d[STRAND] != null)
    ? GENES
    : rows.every((d) => d[FEATURE_TYPE] == null)
      ? COVERAGE
      : rows.some((d) => num(d[VALUE]))
        ? VARIANTS
        : REGULATORY;
const kindRows = {};
const kindName = {};
Object.entries(rowsByTrack).forEach(([name, rows]) => {
  const kind = kindOf(rows);
  kindRows[kind] = (kindRows[kind] ?? []).concat(rows);
  kindName[kind] ??= name;
});
const rowsOf = (kind) => kindRows[kind] ?? [];
const REGION_START = Math.min(...data.map((d) => d[START]));
const REGION_END = Math.max(...data.map((d) => d[END]));
const trackNames = unique(Object.keys(rowsByTrack).map((name) => kindOf(rowsByTrack[name])));

// Shared pixel layout: one x-mapping reused by every track, tracks stacked in order of appearance
const GRID_LEFT = 130;
const GRID_RIGHT = 70;
const GRID_WIDTH = window.ANYPLOT_SIZE.width - GRID_LEFT - GRID_RIGHT;
const TRACK_GAP = 14;
const TRACK_PAD = 15;
const xPix = (bp) => GRID_LEFT + ((bp - REGION_START) / (REGION_END - REGION_START)) * GRID_WIDTH;
const layout = {};
let cursor = 76;
trackNames.forEach((n) => {
  layout[n] = { top: cursor, h: KIND_HEIGHT[n] };
  cursor += KIND_HEIGHT[n] + TRACK_GAP;
});
const AXIS_Y = cursor - TRACK_GAP;
// Row position inside a gene or regulatory track: v runs 0 (bottom) to 10 (top)
const yIn = (track, v) => layout[track].top + layout[track].h - TRACK_PAD - (v / 10) * (layout[track].h - 2 * TRACK_PAD);

// Colors: Imprint positions handed out in track order, one per gene, per variant or element type
const colorKeys = [];
const colorFor = (track, key) => {
  const id = `${track}|${key}`;
  if (!colorKeys.includes(id)) colorKeys.push(id);
  return t.palette[colorKeys.indexOf(id) % t.palette.length];
};
trackNames.forEach((n) => {
  if (n === GENES) unique(rowsOf(n).map((d) => d[LABEL])).forEach((g) => colorFor(n, g));
  else if (n === COVERAGE) colorFor(n, n);
  else unique(rowsOf(n).map((d) => d[FEATURE_TYPE])).forEach((k) => colorFor(n, k));
});

const graphicEls = [];

// Background bands behind the tracks that have no chart axis of their own
trackNames
  .filter((n) => n === GENES || n === REGULATORY)
  .forEach((n) =>
    graphicEls.push({ type: "rect", z: -10, shape: { x: GRID_LEFT, y: layout[n].top, width: GRID_WIDTH, height: layout[n].h }, style: { fill: t.elevatedBg } }),
  );

// Track name labels (left column, shared by every track)
trackNames.forEach((n) => {
  graphicEls.push({
    type: "text",
    x: 16,
    y: layout[n].top + layout[n].h / 2,
    style: { text: String(kindName[n]).charAt(0).toUpperCase() + String(kindName[n]).slice(1), fill: t.ink, fontSize: 15, fontWeight: "bold", textVerticalAlign: "middle" },
  });
});

// Gene models: intron backbone, exon blocks, strand chevrons, name labels
if (layout[GENES]) {
  unique(rowsOf(GENES).map((d) => d[LABEL])).forEach((name) => {
    const exons = rowsOf(GENES).filter((d) => d[LABEL] === name).sort((a, b) => a[START] - b[START]);
    const strand = exons[0][STRAND];
    const color = colorFor(GENES, name);
    const yMid = yIn(GENES, 5);
    const gStart = exons[0][START];
    const gEnd = Math.max(...exons.map((e) => e[END]));

    graphicEls.push({ type: "line", shape: { x1: xPix(gStart), y1: yMid, x2: xPix(gEnd), y2: yMid }, style: { stroke: color, lineWidth: 2.5 } });
    exons.forEach((e) =>
      graphicEls.push({
        type: "rect",
        shape: { x: xPix(e[START]), y: yIn(GENES, 7), width: xPix(e[END]) - xPix(e[START]), height: yIn(GENES, 3) - yIn(GENES, 7) },
        style: { fill: color },
      }),
    );
    const dir = strand === "-" ? -1 : 1;
    const half = 6;
    for (let i = 0; i < exons.length - 1; i++) {
      const midX = xPix((exons[i][END] + exons[i + 1][START]) / 2);
      graphicEls.push({
        type: "polygon",
        shape: { points: [[midX - dir * half, yMid - half], [midX + dir * half, yMid], [midX - dir * half, yMid + half]] },
        style: { fill: color },
      });
    }
    graphicEls.push({
      type: "text",
      x: xPix(gStart),
      y: yIn(GENES, 9.5),
      style: { text: `${name} (${strand})`, fill: color, fontSize: 14, fontWeight: "bold" },
    });
  });
}

// Regulatory rectangles + name labels
rowsOf(REGULATORY).forEach((r) => {
  const color = colorFor(REGULATORY, r[FEATURE_TYPE]);
  graphicEls.push({
    type: "rect",
    shape: { x: xPix(r[START]), y: yIn(REGULATORY, 7), width: xPix(r[END]) - xPix(r[START]), height: yIn(REGULATORY, 3) - yIn(REGULATORY, 7) },
    style: { fill: color },
  });
  // A label whose right neighbour starts close behind the element is right-aligned to the element's end
  const crowded = rowsOf(REGULATORY).some((o) => o[START] > r[START] && xPix(o[START]) - xPix(r[START]) < 240);
  graphicEls.push({
    type: "text",
    x: crowded ? xPix(r[END]) : xPix(r[START]),
    y: yIn(REGULATORY, 9.2),
    style: { text: r[LABEL] ?? r[FEATURE_TYPE], fill: color, fontSize: 14, fontWeight: "bold", textAlign: crowded ? "right" : "left" },
  });
});

// Shared genomic-position axis + vertical alignment guides across all tracks
const rawStep = (REGION_END - REGION_START) / 4;
const stepMag = 10 ** Math.floor(Math.log10(rawStep));
const TICK_STEP = ([1, 2, 5, 10].find((m) => m * stepMag >= rawStep) ?? 10) * stepMag;
const ticks = [];
for (let x = Math.ceil(REGION_START / TICK_STEP) * TICK_STEP; x <= REGION_END; x += TICK_STEP) ticks.push(x);

graphicEls.push({ type: "line", shape: { x1: GRID_LEFT, y1: AXIS_Y, x2: GRID_LEFT + GRID_WIDTH, y2: AXIS_Y }, style: { stroke: t.inkSoft, lineWidth: 1 } });
ticks.forEach((x) => {
  const px = xPix(x);
  graphicEls.push(
    { type: "line", z: -10, shape: { x1: px, y1: layout[trackNames[0]].top, x2: px, y2: AXIS_Y }, style: { stroke: t.grid, lineWidth: 1 } },
    { type: "line", shape: { x1: px, y1: AXIS_Y, x2: px, y2: AXIS_Y + 6 }, style: { stroke: t.inkSoft, lineWidth: 1 } },
    { type: "text", x: px, y: AXIS_Y + 26, style: { text: x.toLocaleString("en-US"), fill: t.inkSoft, fontSize: 14, textAlign: "center" } },
  );
});
graphicEls.push({
  type: "text",
  x: GRID_LEFT + GRID_WIDTH / 2,
  y: AXIS_Y + 52,
  style: { text: `${CHROM} position (bp)`, fill: t.inkSoft, fontSize: 16, textAlign: "center" },
});

// Value tracks (coverage, variants) are ECharts grids; their unit labels sit in the top-right corner
const valueTracks = trackNames.filter((n) => UNIT_LABEL[n]);
valueTracks.forEach((n) =>
  graphicEls.push({ type: "text", x: GRID_LEFT + GRID_WIDTH - 6, y: layout[n].top + 10, style: { text: UNIT_LABEL[n], fill: t.inkSoft, fontSize: 14, textAlign: "right" } }),
);
const niceMax = (v) => {
  const mag = 10 ** Math.floor(Math.log10(v));
  return (Math.ceil((v / mag) * 2) / 2) * mag;
};
const trackMax = (n) => niceMax(Math.max(...rowsOf(n).map((d) => d[VALUE]).filter(num), 1e-9));

const variantTypes = unique(rowsOf(VARIANTS).map((d) => d[FEATURE_TYPE]));
// Stems are a custom series drawn at the exact x pixel of each variant, so they never shift
// sideways when another type is toggled off in the legend (bar series would regroup)
const stemRender = (params, api) => {
  const top = api.coord([api.value(0), api.value(1)]);
  const base = api.coord([api.value(0), 0]);
  return { type: "line", shape: { x1: top[0], y1: base[1], x2: top[0], y2: top[1] }, style: { stroke: api.visual("color"), lineWidth: 3 } };
};
const variantSeries = (type, kind) => ({
  name: type,
  type: kind === "bar" ? "custom" : kind,
  xAxisIndex: valueTracks.indexOf(VARIANTS),
  yAxisIndex: valueTracks.indexOf(VARIANTS),
  ...(kind === "bar" ? { renderItem: stemRender, z: 2 } : { symbolSize: (val) => 6 + val[1] * 0.25, legendHoverLink: false, z: 3 }),
  itemStyle: { color: colorFor(VARIANTS, type) },
  data: rowsOf(VARIANTS)
    .filter((d) => d[FEATURE_TYPE] === type)
    .map((d) => [d[START], d[VALUE] ?? null]),
});

const valueAxis = (n) => ({
  gridIndex: valueTracks.indexOf(n),
  type: "value",
  min: 0,
  max: trackMax(n),
  interval: trackMax(n) / 2,
  position: "right",
  axisLine: { show: false },
  axisTick: { show: false },
  axisLabel: { color: t.inkSoft, fontSize: 14 },
  splitLine: { show: false },
});

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "genome-track-multi · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => `${p.seriesName} variant<br/>Position: ${p.value[0].toLocaleString("en-US")}<br/>Quality: ${p.value[1]} Phred`,
  },
  legend: {
    data: variantTypes,
    top: 14,
    right: GRID_RIGHT,
    itemWidth: 14,
    itemHeight: 14,
    itemGap: 16,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  grid: valueTracks.map((n) => ({ left: GRID_LEFT, right: GRID_RIGHT, top: layout[n].top, height: layout[n].h })),
  xAxis: valueTracks.map((n) => ({ gridIndex: valueTracks.indexOf(n), type: "value", min: REGION_START, max: REGION_END, show: false })),
  yAxis: valueTracks.map(valueAxis),
  series: [
    ...(layout[COVERAGE]
      ? [
          {
            name: COVERAGE,
            type: "line",
            xAxisIndex: valueTracks.indexOf(COVERAGE),
            yAxisIndex: valueTracks.indexOf(COVERAGE),
            data: rowsOf(COVERAGE)
              .sort((a, b) => a[START] - b[START])
              .map((d) => [d[START], d[VALUE] ?? null]),
            showSymbol: false,
            smooth: 0.3,
            lineStyle: { color: colorFor(COVERAGE, COVERAGE), width: 2 },
            areaStyle: { color: colorFor(COVERAGE, COVERAGE), opacity: 0.35 },
          },
        ]
      : []),
    ...variantTypes.map((type) => variantSeries(type, "bar")),
    ...variantTypes.map((type) => variantSeries(type, "scatter")),
  ],
  graphic: { elements: graphicEls },
});
