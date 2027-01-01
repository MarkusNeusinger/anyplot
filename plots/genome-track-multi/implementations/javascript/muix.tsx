// anyplot.ai
// genome-track-multi: Genome Track Viewer
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { AreaPlot, LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale, useDrawingArea } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants
const REGION_OFFSET = 140700000; // chr7 coordinate of the window's first base
const TARGET_LABELS = 6;
const READ_DEPTH_AXIS = { id: "depth", title: "Read depth (×)", step: 40 };
const QUALITY_AXIS = { id: "quality", title: "Quality (Phred)", step: 30 };
const AXIS_FONT = 14;
const TITLE_HEIGHT = 40;
const LEGEND_HEIGHT = 30;
const X_AXIS_HEIGHT = 64;
const MARGIN = { left: 110, right: 100, top: 16, bottom: 16 };
const BAND_GAP = 12;
const BASELINE_PAD = 6; // space between a band's bottom edge and its zero line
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

// Layout: the four tracks share one drawing area, so each quantitative
// y axis is given the domain that puts its zero line and its top tick inside
// its own band
const CHART_WIDTH = window.ANYPLOT_SIZE.width - 32;
const CHART_HEIGHT = window.ANYPLOT_SIZE.height - TITLE_HEIGHT - LEGEND_HEIGHT;
const DRAW_HEIGHT =
  CHART_HEIGHT - MARGIN.top - MARGIN.bottom - X_AXIS_HEIGHT;
const BAND_HEIGHT =
  (DRAW_HEIGHT - BAND_GAP * (tracks.length - 1)) / tracks.length;

const axisTop = (max, step) => Math.ceil(max / step) * step;
const bandDomain = (trackIndex, span, top) => {
  const zeroPx =
    trackIndex * (BAND_HEIGHT + BAND_GAP) + BAND_HEIGHT - BASELINE_PAD;
  return {
    min: ((zeroPx - DRAW_HEIGHT) * top) / span,
    max: (zeroPx * top) / span,
  };
};

// Read-depth samples (no feature type) and variants (a single position)
const depthSamples = data
  .filter(
    (d) =>
      d[FEATURE_TYPE] == null &&
      Number.isFinite(d[VALUE]) &&
      Number.isFinite(d[START]),
  )
  .sort((a, b) => a[START] - b[START]);
const variantRows = data.filter(
  (d) =>
    d[FEATURE_TYPE] != null &&
    d[START] === d[END] &&
    Number.isFinite(d[VALUE]),
);
const depthTop = axisTop(
  Math.max(...depthSamples.map((d) => d[VALUE])),
  READ_DEPTH_AXIS.step,
);
const qualityTop = axisTop(
  Math.max(...variantRows.map((d) => d[VALUE])),
  QUALITY_AXIS.step,
);
const depthSpan = BAND_HEIGHT - 14;
const qualitySpan = BAND_HEIGHT - 20;
const depthTrack = tracks.indexOf(depthSamples[0]?.[TRACK]);
const qualityTrack = tracks.indexOf(variantRows[0]?.[TRACK]);
const variantTypes = [...new Set(variantRows.map((d) => d[FEATURE_TYPE]))];

const TITLE = "genome-track-multi · javascript · muix · anyplot.ai";

// Right-edge value axis of a quantitative band: ticks, labels and a title
function ValueAxis({ axis, top, rightEdge }) {
  const yScale = useYScale(axis.id);
  const ticks = Array.from(
    { length: top / axis.step + 1 },
    (_, i) => i * axis.step,
  );
  return (
    <g>
      <line
        x1={rightEdge}
        x2={rightEdge}
        y1={yScale(0)}
        y2={yScale(top)}
        stroke={t.inkSoft}
        strokeWidth={1}
      />
      {ticks.map((v) => (
        <g key={`${axis.id}-tick-${v}`}>
          <line
            x1={rightEdge}
            x2={rightEdge + 5}
            y1={yScale(v)}
            y2={yScale(v)}
            stroke={t.inkSoft}
            strokeWidth={1}
          />
          <text
            x={rightEdge + 9}
            y={yScale(v)}
            dominantBaseline="middle"
            fontSize={AXIS_FONT}
            fill={t.inkSoft}
          >
            {v}
          </text>
        </g>
      ))}
      <text
        transform={`translate(${rightEdge + 62} ${(yScale(0) + yScale(top)) / 2}) rotate(90)`}
        textAnchor="middle"
        dominantBaseline="middle"
        fontSize={AXIS_FONT}
        fill={t.inkSoft}
      >
        {axis.title}
      </text>
    </g>
  );
}

// Bands, grid, track labels, gene and regulatory glyphs, variant stems and
// value axes; the coverage area and variant points are MUI X series
function GenomeTracks() {
  const xScale = useXScale();
  const drawing = useDrawingArea();
  const bandTop = (index) => drawing.top + index * (BAND_HEIGHT + BAND_GAP);
  const rightEdge = drawing.left + drawing.width;
  const yQuality = useYScale(QUALITY_AXIS.id);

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
            height={BAND_HEIGHT}
            fill={t.elevatedBg}
          />
        ) : null,
      )}
      {trackBands.map(({ label }, index) => (
        <text
          key={`label-${index}`}
          x={drawing.left - 14}
          y={bandTop(index) + BAND_HEIGHT / 2}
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

        // Gene rows carry a strand: exons joined by an intron line with chevrons
        if (rows.some((d) => d[STRAND])) {
          const centerY = top + BAND_HEIGHT / 2;
          const exonHeight = Math.min(28, BAND_HEIGHT * 0.4);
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

        // Read-depth samples: the area itself is a series; only the axis here
        if (index === depthTrack) {
          return (
            <ValueAxis
              key={`track-${index}`}
              axis={READ_DEPTH_AXIS}
              top={depthTop}
              rightEdge={rightEdge}
            />
          );
        }

        // Variants: the heads are a scatter series; the stems run to the baseline
        if (index === qualityTrack) {
          return (
            <g key={`track-${index}`}>
              <ValueAxis
                axis={QUALITY_AXIS}
                top={qualityTop}
                rightEdge={rightEdge}
              />
              {rows.map((variant, i) => (
                <line
                  key={`stem-${i}`}
                  x1={xScale(variant[START])}
                  x2={xScale(variant[START])}
                  y1={yQuality(0)}
                  y2={yQuality(variant[VALUE])}
                  stroke={featureColor[variant[FEATURE_TYPE]]}
                  strokeWidth={1.5}
                />
              ))}
            </g>
          );
        }

        // Anything else is an interval: regulatory rectangles
        const rectHeight = BAND_HEIGHT * 0.55;
        return (
          <g key={`track-${index}`}>
            {rows.map((element) => (
              <rect
                key={`${element[FEATURE_TYPE]}-${element[START]}`}
                x={xScale(element[START])}
                y={top + (BAND_HEIGHT - rectHeight) / 2}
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
        width={CHART_WIDTH}
        height={CHART_HEIGHT}
        skipAnimation
        margin={MARGIN}
        series={[
          {
            type: "line",
            id: "coverage",
            label: READ_DEPTH_AXIS.title,
            data: depthSamples.map((d) => d[VALUE]),
            xAxisId: "genomicPosition",
            yAxisId: READ_DEPTH_AXIS.id,
            area: true,
            curve: "linear",
            showMark: false,
            color: t.palette[0],
            valueFormatter: (v) => (v == null ? "" : `${v.toFixed(0)}×`),
          },
          ...variantTypes.map((type) => ({
            type: "scatter",
            id: `variant-${type}`,
            label: type,
            xAxisId: "genomicPosition",
            yAxisId: QUALITY_AXIS.id,
            markerSize: 6,
            color: featureColor[type],
            data: variantRows
              .filter((d) => d[FEATURE_TYPE] === type)
              .map((d, i) => ({ id: i, x: d[START], y: d[VALUE] })),
            valueFormatter: (p) =>
              p
                ? `${p.x.toLocaleString("en-US")} bp, quality ${p.y} (Phred)`
                : "",
          })),
        ]}
        xAxis={[
          {
            id: "genomicPosition",
            scaleType: "linear",
            data: depthSamples.map((d) => d[START]),
            min: regionStart,
            max: regionEnd,
            height: X_AXIS_HEIGHT,
            tickInterval: gridOffsets,
            valueFormatter: (value) => value.toLocaleString("en-US"),
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            label: `${START} — ${regionLabel}`,
            labelStyle: { fontSize: 16, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            id: READ_DEPTH_AXIS.id,
            position: "none",
            domainLimit: "strict",
            ...bandDomain(depthTrack, depthSpan, depthTop),
          },
          {
            id: QUALITY_AXIS.id,
            position: "none",
            domainLimit: "strict",
            ...bandDomain(qualityTrack, qualitySpan, qualityTop),
          },
        ]}
      >
        <GenomeTracks />
        <AreaPlot />
        <LinePlot />
        <ScatterPlot />
        <ChartsXAxis axisId="genomicPosition" />
        <ChartsTooltip trigger="item" />
      </ChartsContainer>
    </Box>
  );
}
