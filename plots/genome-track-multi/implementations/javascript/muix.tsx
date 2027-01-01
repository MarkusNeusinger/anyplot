// anyplot.ai
// genome-track-multi: Genome Track Viewer
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { useXScale, useDrawingArea } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants
const REGION_OFFSET = 140700000; // chr7 coordinate of the window's first base
const TARGET_LABELS = 6;
const READ_DEPTH_AXIS = { title: "Read depth (×)", step: 40 };
const QUALITY_AXIS = { title: "Quality (Phred)", step: 30 };
const AXIS_FONT = 14;
const TITLE_HEIGHT = 40;
const LEGEND_HEIGHT = 30;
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
  const region = "chr7:140,700,000-140,712,000";
  // Fictional gene symbols: the exon layout is synthetic, not a real locus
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
    { type: "Promoter", start: 11400, end: 11700 },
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
        [START]: REGION_OFFSET + s,
        [END]: REGION_OFFSET + e,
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
      [START]: REGION_OFFSET + el.start,
      [END]: REGION_OFFSET + el.end,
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
      [START]: REGION_OFFSET + offset,
      [END]: REGION_OFFSET + offset,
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
      [START]: REGION_OFFSET + v.pos,
      [END]: REGION_OFFSET + v.pos,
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
const tracks = [...new Set(data.map((d) => d[TRACK]))];
const discreteTypes = [
  ...new Set(
    data.map((d) => d[FEATURE_TYPE]).filter((ft) => ft !== null),
  ),
];
// Slot 5 (matte red) is the semantic anchor for bad/loss/error, so the
// feature types draw from the categorical pool without it
const categoricalPool = t.palette.filter((_, i) => i !== 4);
const featureColor = Object.fromEntries(
  discreteTypes.map((ft, i) => [ft, categoricalPool[i]]),
);
const trackBands = tracks.map((label) => ({
  label,
  rows: data.filter((d) => d[TRACK] === label),
}));

// Label step: the smallest 1-2-5 step that gives at most TARGET_LABELS labels
const rawStep = (regionEnd - regionStart) / TARGET_LABELS;
const stepMagnitude = 10 ** Math.floor(Math.log10(rawStep));
const GRID_STEP = [1, 2, 5, 10]
  .map((m) => m * stepMagnitude)
  .find((step) => step >= rawStep);
const firstGrid = Math.ceil(regionStart / GRID_STEP) * GRID_STEP;
const gridOffsets = Array.from(
  { length: Math.floor((regionEnd - firstGrid) / GRID_STEP) + 1 },
  (_, i) => firstGrid + i * GRID_STEP,
);

const TITLE = "genome-track-multi · javascript · muix · anyplot.ai";

function GenomeTracks() {
  const xScale = useXScale();
  const drawing = useDrawingArea();
  const gap = 12;
  const bandHeight =
    (drawing.height - gap * (trackBands.length - 1)) / trackBands.length;
  const bandTop = (index) => drawing.top + index * (bandHeight + gap);
  const rightEdge = drawing.left + drawing.width;

  // Value axis at the right edge of a quantitative band, ending at a round
  // value at or above the largest one
  const valueAxis = (key, axis, top, height, baseline, maxValue) => {
    const axisMax = Math.ceil(maxValue / axis.step) * axis.step;
    const ticks = Array.from(
      { length: axisMax / axis.step + 1 },
      (_, i) => i * axis.step,
    );
    const yOf = (v) => baseline - (v / axisMax) * height;
    return {
      yOf,
      node: (
        <g key={key}>
          <line
            x1={rightEdge}
            x2={rightEdge}
            y1={yOf(0)}
            y2={yOf(axisMax)}
            stroke={t.inkSoft}
            strokeWidth={1}
          />
          {ticks.map((v) => (
            <g key={`${key}-tick-${v}`}>
              <line
                x1={rightEdge}
                x2={rightEdge + 5}
                y1={yOf(v)}
                y2={yOf(v)}
                stroke={t.inkSoft}
                strokeWidth={1}
              />
              <text
                x={rightEdge + 9}
                y={yOf(v)}
                dominantBaseline="middle"
                fontSize={AXIS_FONT}
                fill={t.inkSoft}
              >
                {v}
              </text>
            </g>
          ))}
          <text
            transform={`translate(${rightEdge + 62} ${(yOf(0) + yOf(axisMax)) / 2}) rotate(90)`}
            textAnchor="middle"
            dominantBaseline="middle"
            fontSize={AXIS_FONT}
            fill={t.inkSoft}
          >
            {axis.title}
          </text>
        </g>
      ),
    };
  };

  return (
    <g>
      {gridOffsets.map((offset) => (
        <line
          key={`grid-${offset}`}
          x1={xScale(offset)}
          x2={xScale(offset)}
          y1={drawing.top}
          y2={drawing.top + drawing.height}
          stroke={t.grid}
          strokeWidth={1}
        />
      ))}
      {trackBands.map((_, index) =>
        index % 2 === 1 ? (
          <rect
            key={`band-${index}`}
            x={drawing.left}
            y={bandTop(index)}
            width={drawing.width}
            height={bandHeight}
            fill={t.elevatedBg}
          />
        ) : null,
      )}
      {trackBands.map(({ label }, index) => (
        <text
          key={`label-${index}`}
          x={drawing.left - 14}
          y={bandTop(index) + bandHeight / 2}
          textAnchor="end"
          dominantBaseline="middle"
          fontSize={15}
          fontWeight={500}
          fill={t.ink}
        >
          {label}
        </text>
      ))}
      {trackBands.map(({ rows }, index) => {
        const top = bandTop(index);
        const baseline = top + bandHeight - 6;

        // Gene rows carry a strand: exons joined by an intron line with chevrons
        if (rows.some((d) => d[STRAND])) {
          const centerY = top + bandHeight / 2;
          const exonHeight = Math.min(28, bandHeight * 0.4);
          const exonTop = centerY - exonHeight / 2;
          const symbols = [...new Set(rows.map((d) => d[LABEL]))];
          return (
            <g key={`track-${index}`}>
              {symbols.map((symbol) => {
                const exons = rows.filter((d) => d[LABEL] === symbol);
                const strand = exons[0][STRAND];
                const geneStart = Math.min(...exons.map((e) => e[START]));
                const geneEnd = Math.max(...exons.map((e) => e[END]));
                const dx = strand === FORWARD_STRAND ? 5 : -5;
                const chevrons = [];
                for (let at = geneStart + 300; at < geneEnd; at += 500) {
                  chevrons.push(at);
                }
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
                        width={Math.max(
                          1,
                          xScale(exon[END]) - xScale(exon[START]),
                        )}
                        height={exonHeight}
                        fill={featureColor[exon[FEATURE_TYPE]]}
                      >
                        <title>{`${symbol} exon: ${exon[START].toLocaleString("en-US")}–${exon[END].toLocaleString("en-US")} bp`}</title>
                      </rect>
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

        // Rows without a feature type are read-depth samples: a filled area
        if (rows.every((d) => !d[FEATURE_TYPE])) {
          const samples = rows
            .filter((d) => Number.isFinite(d[VALUE]) && Number.isFinite(d[START]))
            .sort((a, b) => a[START] - b[START]);
          if (samples.length === 0) return null;
          const maxDepth = Math.max(...samples.map((d) => d[VALUE]));
          const depthHeight = bandHeight - 14;
          const depthAxis = valueAxis(
            `axis-${index}`,
            READ_DEPTH_AXIS,
            top,
            depthHeight,
            baseline,
            maxDepth,
          );
          const points = samples.map(
            (s) => `${xScale(s[START])},${depthAxis.yOf(s[VALUE])}`,
          );
          const firstX = xScale(samples[0][START]);
          const lastX = xScale(samples[samples.length - 1][START]);
          return (
            <g key={`track-${index}`}>
              <path
                d={`M ${firstX},${baseline} L ${points.join(" L ")} L ${lastX},${baseline} Z`}
                fill={t.palette[0]}
                fillOpacity={0.35}
                stroke={t.palette[0]}
                strokeWidth={1.5}
              />
              {depthAxis.node}
            </g>
          );
        }

        // Single-position rows are variants: lollipops from the baseline
        if (rows.every((d) => d[START] === d[END])) {
          const maxQuality = Math.max(...rows.map((d) => d[VALUE]));
          const qualityAxis = valueAxis(
            `axis-${index}`,
            QUALITY_AXIS,
            top,
            bandHeight - 20,
            baseline,
            maxQuality,
          );
          return (
            <g key={`track-${index}`}>
              {qualityAxis.node}
              {rows.map((variant, i) => {
                const x = xScale(variant[START]);
                const stemTop = qualityAxis.yOf(variant[VALUE]);
                const color = featureColor[variant[FEATURE_TYPE]];
                return (
                  <g key={`variant-${i}`}>
                    <line
                      x1={x}
                      x2={x}
                      y1={baseline}
                      y2={stemTop}
                      stroke={color}
                      strokeWidth={1.5}
                    />
                    <circle cx={x} cy={stemTop} r={5} fill={color}>
                      <title>{`${variant[FEATURE_TYPE]} at ${variant[START].toLocaleString("en-US")} bp, quality ${variant[VALUE]} (Phred)`}</title>
                    </circle>
                  </g>
                );
              })}
            </g>
          );
        }

        // Anything else is an interval: regulatory rectangles
        const rectHeight = bandHeight * 0.55;
        return (
          <g key={`track-${index}`}>
            {rows.map((element) => (
              <rect
                key={`${element[FEATURE_TYPE]}-${element[START]}`}
                x={xScale(element[START])}
                y={top + (bandHeight - rectHeight) / 2}
                width={Math.max(
                  2,
                  xScale(element[END]) - xScale(element[START]),
                )}
                height={rectHeight}
                fill={featureColor[element[FEATURE_TYPE]]}
                rx={2}
              >
                <title>{`${element[FEATURE_TYPE]}: ${element[START].toLocaleString("en-US")}–${element[END].toLocaleString("en-US")} bp`}</title>
              </rect>
            ))}
          </g>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const width = window.ANYPLOT_SIZE.width;
  const height = window.ANYPLOT_SIZE.height;
  const chartHeight = height - TITLE_HEIGHT - LEGEND_HEIGHT;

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
            <Typography sx={{ fontSize: 15, color: t.inkSoft }}>
              {ft}
            </Typography>
          </Box>
        ))}
      </Box>
      <ChartsContainer
        width={width - 32}
        height={chartHeight}
        series={[]}
        skipAnimation
        margin={{ left: 110, right: 100, top: 16, bottom: 16 }}
        xAxis={[
          {
            id: "genomicPosition",
            scaleType: "linear",
            min: regionStart,
            max: regionEnd,
            height: 64,
            tickInterval: gridOffsets,
            valueFormatter: (value) => value.toLocaleString("en-US"),
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            label: `${START} — ${regionLabel}`,
            labelStyle: { fontSize: 16, fill: t.inkSoft },
          },
        ]}
        yAxis={[{ position: "none" }]}
      >
        <ChartsXAxis axisId="genomicPosition" />
        <GenomeTracks />
      </ChartsContainer>
    </Box>
  );
}
