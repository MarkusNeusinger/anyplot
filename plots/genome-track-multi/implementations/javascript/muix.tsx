// anyplot.ai
// genome-track-multi: Genome Track Viewer
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { LineChart } from "@mui/x-charts/LineChart";
import { useXScale, useDrawingArea } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants
const GRID_STEP = 1000;
const TITLE_HEIGHT = 40;
const LEGEND_HEIGHT = 30;
const AXIS_WIDTH = 60;
const RIGHT_MARGIN = 30;
const LABEL_WIDTH = 130;
const X_AXIS_HEIGHT = 64;
const FORWARD_STRAND = "+";

// Columns: set these to your data's column names
const CHROMOSOME = "Chromosome region"; // role: chromosome
const START = "Position (bp)"; // role: start
const END = "End (bp)"; // role: end
const TRACK = "Track"; // role: track
const FEATURE_TYPE = "Feature type"; // role: feature_type
const VALUE = "Signal / quality"; // role: value
const STRAND = "Strand"; // role: strand
const LABEL = "Gene / feature label"; // role: label

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Fictional contig and gene symbols: the layout is synthetic, not a real locus
  const region = "contig_7";
  const genes = [
    {
      symbol: "ANYA1",
      strand: "+",
      exons: [
        [400, 1100],
        [1900, 2300],
        [3100, 3900],
        [4400, 4900],
      ],
    },
    {
      symbol: "ANYB2",
      strand: "-",
      exons: [
        [6600, 7200],
        [7900, 8300],
        [9000, 9600],
        [10100, 10700],
        [11100, 11600],
      ],
    },
  ];
  const regulatory = [
    { type: "Promoter", start: 100, end: 400 },
    { type: "Enhancer", start: 5100, end: 5500 },
    { type: "Promoter", start: 6300, end: 6600 },
    { type: "Enhancer", start: 11800, end: 12000 },
  ];
  const variants = [
    { pos: 550, type: "SNP", quality: 42 },
    { pos: 1050, type: "Indel", quality: 28 },
    { pos: 2150, type: "SNP", quality: 55 },
    { pos: 3400, type: "SNP", quality: 33 },
    { pos: 4650, type: "Indel", quality: 47 },
    { pos: 5800, type: "SNP", quality: 50 },
    { pos: 7000, type: "SNP", quality: 38 },
    { pos: 8900, type: "Indel", quality: 52 },
    { pos: 10300, type: "SNP", quality: 44 },
  ];

  const allExons = genes.flatMap((g) => g.exons);
  const insideExon = (offset) =>
    allExons.some(([s, e]) => offset >= s && offset <= e);

  let lcgSeed = 42;
  const nextRandom = () => {
    lcgSeed = (lcgSeed * 1103515245 + 12345) & 0x7fffffff;
    return lcgSeed / 0x7fffffff;
  };

  const rows = [];
  genes.forEach((gene) => {
    gene.exons.forEach(([s, e]) => {
      rows.push({
        [CHROMOSOME]: region,
        [START]: s,
        [END]: e,
        [TRACK]: "Genes",
        [FEATURE_TYPE]: "Exon",
        [VALUE]: null,
        [STRAND]: gene.strand,
        [LABEL]: gene.symbol,
      });
    });
  });
  regulatory.forEach((el) => {
    rows.push({
      [CHROMOSOME]: region,
      [START]: el.start,
      [END]: el.end,
      [TRACK]: "Regulatory",
      [FEATURE_TYPE]: el.type,
      [VALUE]: null,
      [STRAND]: null,
      [LABEL]: null,
    });
  });
  for (let offset = 0; offset <= 12000; offset += 200) {
    const baseline = 6 + nextRandom() * 5;
    const exonBoost = insideExon(offset) ? 45 + nextRandom() * 25 : 0;
    rows.push({
      [CHROMOSOME]: region,
      [START]: offset,
      [END]: offset,
      [TRACK]: "Coverage",
      [FEATURE_TYPE]: null,
      [VALUE]: baseline + exonBoost,
      [STRAND]: null,
      [LABEL]: null,
    });
  }
  variants.forEach((v) => {
    rows.push({
      [CHROMOSOME]: region,
      [START]: v.pos,
      [END]: v.pos,
      [TRACK]: "Variants",
      [FEATURE_TYPE]: v.type,
      [VALUE]: v.quality,
      [STRAND]: null,
      [LABEL]: null,
    });
  });
  return rows;
})();

// Plot: reads only data and the constants above
const regionLabel = data[0][CHROMOSOME];
const regionStart = Math.min(...data.map((d) => d[START]));
const regionEnd = Math.max(...data.map((d) => d[END]));
const discreteTypes = [
  ...new Set(data.map((d) => d[FEATURE_TYPE]).filter((ft) => ft !== null)),
];
// Slot 5 (matte red) is the semantic anchor for bad/loss/error, so the
// feature types draw from the categorical pool without it
const categoricalPool = t.palette.filter((_, i) => i !== 4);
const featureColor = Object.fromEntries(
  discreteTypes.map((ft, i) => [ft, categoricalPool[i]]),
);
const rowsOf = (track) => data.filter((d) => d[TRACK] === track);
const geneRows = rowsOf("Genes");
const regulatoryRows = rowsOf("Regulatory");
const isSample = (d) => Number.isFinite(d[START]) && Number.isFinite(d[VALUE]);
const coverage = rowsOf("Coverage")
  .filter(isSample)
  .sort((a, b) => a[START] - b[START]);
const variants = rowsOf("Variants").filter(isSample);
const variantTypes = [...new Set(variants.map((d) => d[FEATURE_TYPE]))];
const TITLE = "genome-track-multi · javascript · muix · anyplot.ai";

// Every track shares this x axis, so features line up from track to track
const gridTicks = Array.from(
  {
    length:
      Math.floor((regionEnd - Math.ceil(regionStart / GRID_STEP) * GRID_STEP) / GRID_STEP) + 1,
  },
  (_, i) => Math.ceil(regionStart / GRID_STEP) * GRID_STEP + i * GRID_STEP,
);
const sharedX = (extra) => ({
  id: "position",
  scaleType: "linear",
  min: regionStart,
  max: regionEnd,
  tickInterval: gridTicks,
  valueFormatter: (value) => value.toLocaleString("en-US"),
  tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
  labelStyle: { fontSize: 16, fill: t.inkSoft },
  ...extra,
});
const hiddenX = (xData) => sharedX({ position: "none", height: 0, data: xData });

// Gene and regulatory glyphs have no series type: one layer draws each
function GeneLayer() {
  const xScale = useXScale();
  const drawing = useDrawingArea();
  const centerY = drawing.top + drawing.height / 2;
  const exonHeight = Math.min(28, drawing.height * 0.3);
  const exonTop = centerY - exonHeight / 2;
  const symbols = [...new Set(geneRows.map((d) => d[LABEL]))];
  return (
    <g>
      {symbols.map((symbol) => {
        const exons = geneRows.filter((d) => d[LABEL] === symbol);
        const strand = exons[0][STRAND];
        const geneStart = Math.min(...exons.map((e) => e[START]));
        const geneEnd = Math.max(...exons.map((e) => e[END]));
        const dx = strand === FORWARD_STRAND ? 5 : -5;
        const chevrons = [];
        for (let at = geneStart + 300; at < geneEnd; at += 500) chevrons.push(at);
        return (
          <g key={symbol}>
            <line
              x1={xScale(geneStart)}
              x2={xScale(geneEnd)}
              y1={centerY}
              y2={centerY}
              stroke={t.inkSoft}
              strokeWidth={2}
            />
            {chevrons.map((at) => (
              <path
                key={`${symbol}-chevron-${at}`}
                d={`M ${xScale(at) - dx} ${centerY - 5} L ${xScale(at) + dx} ${centerY} L ${xScale(at) - dx} ${centerY + 5}`}
                stroke={t.inkSoft}
                strokeWidth={1.5}
                fill="none"
              />
            ))}
            {exons.map((exon) => (
              <rect
                key={`${symbol}-${exon[START]}`}
                x={xScale(exon[START])}
                y={exonTop}
                width={Math.max(1, xScale(exon[END]) - xScale(exon[START]))}
                height={exonHeight}
                fill={featureColor[exon[FEATURE_TYPE]]}
              />
            ))}
            <text
              x={xScale(geneStart)}
              y={exonTop - 8}
              fontSize={15}
              fill={t.inkSoft}
            >
              {`${symbol} (${strand})`}
            </text>
          </g>
        );
      })}
    </g>
  );
}

function RegulatoryLayer() {
  const xScale = useXScale();
  const drawing = useDrawingArea();
  const rectHeight = drawing.height * 0.55;
  return (
    <g>
      {regulatoryRows.map((element) => (
        <rect
          key={`${element[FEATURE_TYPE]}-${element[START]}`}
          x={xScale(element[START])}
          y={drawing.top + (drawing.height - rectHeight) / 2}
          width={Math.max(2, xScale(element[END]) - xScale(element[START]))}
          height={rectHeight}
          fill={featureColor[element[FEATURE_TYPE]]}
          rx={2}
        />
      ))}
    </g>
  );
}

// Variant lollipops: one line series per type, each variant a stem from 0 to
// its quality (a [0, q, null] triple at one position) with a dot on top
const stemX = variants.flatMap((v) => [v[START], v[START], v[START]]);
const stemSeries = variantTypes.map((type) => ({
  id: `variant-${type}`,
  label: type,
  color: featureColor[type],
  curve: "linear",
  showMark: ({ index }) =>
    index % 3 === 1 && variants[Math.floor(index / 3)][FEATURE_TYPE] === type,
  data: variants.flatMap((v) =>
    v[FEATURE_TYPE] === type ? [0, v[VALUE], null] : [null, null, null],
  ),
}));

const TRACKS = [
  { label: "Genes", height: 190 },
  { label: "Regulatory", height: 110 },
  { label: "Coverage depth (reads)", height: 200 },
  { label: "Variant quality", height: 210 + X_AXIS_HEIGHT },
];

const trackSx = {
  "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
  "& .MuiLineChart-line": { strokeWidth: 1.5 },
  "& .MuiLineChart-area": { fillOpacity: 0.35 },
};

const yAxisFor = (extra) => [
  {
    id: "value",
    min: 0,
    width: AXIS_WIDTH,
    tickNumber: 4,
    tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
    ...extra,
  },
];

export default function Chart() {
  const width = window.ANYPLOT_SIZE.width;
  const height = window.ANYPLOT_SIZE.height;
  const chartWidth = width - 32 - LABEL_WIDTH;
  const common = {
    width: chartWidth,
    skipAnimation: true,
    sx: trackSx,
  };
  const featureMargin = { left: AXIS_WIDTH, right: RIGHT_MARGIN, top: 4, bottom: 4 };
  const valueMargin = { left: 0, right: RIGHT_MARGIN, top: 12, bottom: 4 };

  const charts = [
    <ChartsContainer
      key="genes"
      {...common}
      height={TRACKS[0].height}
      series={[]}
      margin={featureMargin}
      xAxis={[hiddenX()]}
      yAxis={[{ id: "none", position: "none" }]}
    >
      <ChartsGrid vertical />
      <GeneLayer />
    </ChartsContainer>,
    <ChartsContainer
      key="regulatory"
      {...common}
      height={TRACKS[1].height}
      series={[]}
      margin={featureMargin}
      xAxis={[hiddenX()]}
      yAxis={[{ id: "none", position: "none" }]}
    >
      <ChartsGrid vertical />
      <RegulatoryLayer />
    </ChartsContainer>,
    <LineChart
      key="coverage"
      {...common}
      height={TRACKS[2].height}
      hideLegend
      margin={valueMargin}
      grid={{ vertical: true }}
      xAxis={[hiddenX(coverage.map((d) => d[START]))]}
      yAxis={yAxisFor({ valueFormatter: (v) => `${v}×` })}
      series={[
        {
          id: "coverage",
          label: "Coverage depth",
          color: t.palette[0],
          area: true,
          showMark: false,
          curve: "linear",
          data: coverage.map((d) => d[VALUE]),
        },
      ]}
    />,
    <LineChart
      key="variants"
      {...common}
      height={TRACKS[3].height}
      hideLegend
      margin={{ ...valueMargin, bottom: 8 }}
      grid={{ vertical: true }}
      xAxis={[
        sharedX({
          data: stemX,
          height: X_AXIS_HEIGHT,
          label: `${START} — ${regionLabel}`,
        }),
      ]}
      yAxis={yAxisFor({})}
      series={stemSeries}
    />,
  ];

  return (
    <Box
      sx={{
        width,
        height,
        display: "flex",
        flexDirection: "column",
        boxSizing: "border-box",
        px: 2,
      }}
    >
      <Typography
        sx={{
          fontSize: 22,
          fontWeight: 500,
          color: t.ink,
          lineHeight: `${TITLE_HEIGHT}px`,
        }}
      >
        {TITLE}
      </Typography>
      <Box
        sx={{
          display: "flex",
          alignItems: "center",
          gap: 3,
          height: LEGEND_HEIGHT,
        }}
      >
        {discreteTypes.map((ft) => (
          <Box
            key={ft}
            sx={{ display: "flex", alignItems: "center", gap: 0.75 }}
          >
            <Box
              sx={{
                width: 12,
                height: 12,
                borderRadius: "2px",
                bgcolor: featureColor[ft],
              }}
            />
            <Typography sx={{ fontSize: 15, color: t.inkSoft }}>{ft}</Typography>
          </Box>
        ))}
      </Box>
      {TRACKS.map(({ label, height: trackHeight }, index) => (
        <Box
          key={label}
          sx={{
            display: "flex",
            height: trackHeight,
            bgcolor: index % 2 === 1 ? t.elevatedBg : "transparent",
          }}
        >
          <Box
            sx={{
              width: LABEL_WIDTH,
              flexShrink: 0,
              display: "flex",
              alignItems: "center",
              justifyContent: "flex-end",
              pr: 1.5,
              height: index === TRACKS.length - 1 ? trackHeight - X_AXIS_HEIGHT : trackHeight,
            }}
          >
            <Typography
              sx={{ fontSize: 15, fontWeight: 500, color: t.ink, textAlign: "right" }}
            >
              {label}
            </Typography>
          </Box>
          {charts[index]}
        </Box>
      ))}
    </Box>
  );
}
