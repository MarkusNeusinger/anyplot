// anyplot.ai
// heatmap-clustered: Clustered Heatmap
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-19
//# anyplot-orientation: square
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { useState } from "react";
import { useXScale, useYScale, useDrawingArea } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const SIZE = window.ANYPLOT_SIZE;
const TITLE = "heatmap-clustered · javascript · muix · anyplot.ai";

const HEADER_H = 80;
const COL_DENDRO_H = 92;
const ROW_DENDRO_LEFT = 22;
const ROW_DENDRO_W = 112;
const ROW_ANNOT_W = 16;
const TIP_FONT = 14; // hover text matches the gene and sample names
const Y_AXIS_WIDTH = 92;
const X_AXIS_HEIGHT = 96;

const MARGIN = {
  top: HEADER_H + COL_DENDRO_H + 16,
  right: 176,
  bottom: 24,
  left: ROW_DENDRO_LEFT + ROW_DENDRO_W + ROW_ANNOT_W,
};

// Columns: set these to your data's column names
const GENE = "Gene"; // role: y
const SAMPLE = "Sample"; // role: x
const EXPR = "Expression (z-score per gene)"; // role: value
const PATHWAY = "Pathway"; // role: row_group

// Data: replace this block with your own records, one row per gene × sample cell
const data = (() => {
// Invented expression, standardised per gene over all samples below
// gene|pathway|control base|treated base — each pathway holds two sub-modules
const GENE_SPECS = [
  "IL6|Inflammatory|-0.6|2.8",
  "TNF|Inflammatory|-0.6|2.8",
  "IL1B|Inflammatory|-0.6|2.8",
  "IFNG|Inflammatory|-0.4|2.1",
  "CXCL10|Inflammatory|-0.4|2.1",
  "STAT1|Inflammatory|-0.4|2.1",
  "COL1A1|Fibrosis|0.4|-2.6",
  "COL3A1|Fibrosis|0.4|-2.6",
  "FN1|Fibrosis|0.4|-2.6",
  "ACTA2|Fibrosis|0.2|-1.8",
  "VIM|Fibrosis|0.2|-1.8",
  "MKI67|Proliferation|1.4|0.7",
  "PCNA|Proliferation|1.4|0.7",
  "TOP2A|Proliferation|1.4|0.7",
  "CCND1|Proliferation|0.9|0.2",
  "CDK4|Proliferation|0.9|0.2",
];

// sample|response scale — two replicate sub-groups per condition
const SAMPLE_SPECS = [
  "Control-01|Control|0.6",
  "Control-02|Control|0.6",
  "Control-03|Control|0.6",
  "Control-04|Control|1.4",
  "Control-05|Control|1.4",
  "Control-06|Control|1.4",
  "Treated-01|Treated|0.75",
  "Treated-02|Treated|0.75",
  "Treated-03|Treated|0.75",
  "Treated-04|Treated|1.2",
  "Treated-05|Treated|1.2",
  "Treated-06|Treated|1.2",
];

let lcgState = 42 >>> 0;
const geneOffsets = GENE_SPECS.map(() => {
  lcgState = (lcgState * 1664525 + 1013904223) >>> 0;
  return ((lcgState / 4294967296) * 2 - 1) * 0.15;
});
const sampleBatches = SAMPLE_SPECS.map(() => {
  lcgState = (lcgState * 1664525 + 1013904223) >>> 0;
  return ((lcgState / 4294967296) * 2 - 1) * 0.12;
});

const rows: Record<string, string | number | null>[] = [];
for (let i = 0; i < GENE_SPECS.length; i++) {
  const [gene, pathway, ctrlStr, trtStr] = GENE_SPECS[i].split("|");
  const raw: number[] = [];
  const ctrlBase = Number(ctrlStr);
  const trtBase = Number(trtStr);
  for (let j = 0; j < SAMPLE_SPECS.length; j++) {
    const [sample, condition, scaleStr] = SAMPLE_SPECS[j].split("|");
    lcgState = (lcgState * 1664525 + 1013904223) >>> 0;
    const cellNoise = ((lcgState / 4294967296) * 2 - 1) * 1.5;
    const scale = Number(scaleStr);
    // Proliferation follows the replicate sub-group, not the condition
    const base =
      pathway === "Proliferation"
        ? scale >= 1.2 ? ctrlBase * 1.5 : -ctrlBase * 0.5
        : (condition === "Control" ? ctrlBase : trtBase) * scale;
    raw.push(base + geneOffsets[i] + sampleBatches[j] + cellNoise);
    rows.push({ [GENE]: gene, [SAMPLE]: sample, [EXPR]: null, [PATHWAY]: pathway });
  }
  // z-score per gene: mean 0, standard deviation 1 over its samples
  const mean = raw.reduce((a, b) => a + b, 0) / raw.length;
  const sd = Math.sqrt(raw.reduce((a, b) => a + (b - mean) ** 2, 0) / raw.length);
  raw.forEach((v, j) => {
    rows[i * SAMPLE_SPECS.length + j][EXPR] = Number(((v - mean) / sd).toFixed(4));
  });
}
return rows;
})();

// Plot: reads only data and the constants above
const genes = Array.from(new Set(data.map((r) => String(r[GENE]))));
const samples = Array.from(new Set(data.map((r) => String(r[SAMPLE]))));
const hasGroup = data.some((r) => r[PATHWAY] != null);
const pathways = Array.from(new Set(data.filter((r) => r[PATHWAY] != null).map((r) => String(r[PATHWAY]))));

// Group hues skip the two diverging poles so a strip never reads as a data value
const poles = new Set<string>([t.divFields[0][1].toUpperCase(), t.divFields[2][1].toUpperCase()]);
const groupColors = t.palette.filter((col) => !poles.has(col.toUpperCase()));
const pathwayColorMap = new Map<string, string>();
pathways.forEach((p, idx) => {
  pathwayColorMap.set(p, groupColors[idx % groupColors.length]);
});

const geneToPathway = new Map<string, string>();
const valLookup = new Map<string, number>();
for (const r of data) {
  const g = String(r[GENE]);
  const s = String(r[SAMPLE]);
  if (r[PATHWAY] != null) geneToPathway.set(g, String(r[PATHWAY]));
  if (r[EXPR] != null && Number.isFinite(Number(r[EXPR]))) valLookup.set(`${g}|${s}`, Number(r[EXPR]));
}

// Clustering distances use the values present; a missing cell takes its row's mean for the ordering only
const rowMean = genes.map((g) => {
  const present = samples.map((s) => valLookup.get(`${g}|${s}`)).filter((v): v is number => v !== undefined);
  return present.length ? present.reduce((a, b) => a + b, 0) / present.length : 0;
});
const filled = (gi: number, s: string) => valLookup.get(`${genes[gi]}|${s}`) ?? rowMean[gi];
const rowVectors = genes.map((_, gi) => samples.map((s) => filled(gi, s)));
const colVectors = samples.map((s) => genes.map((_, gi) => filled(gi, s)));

// z-scores of 12 samples stay within about ±3.3, so the scale runs symmetric over ±3
const colorDomain = 3;

type ClusterNode = {
  id: number;
  height: number;
  leaves: number[];
  leftId: number | null;
  rightId: number | null;
  pos: number;
  centroid: number[];
  size: number;
};

type DendroSeg = { p1: number; d1: number; p2: number; d2: number };

const clusterTargets = [
  { vectors: rowVectors, orderOut: [] as number[], segsOut: [] as DendroSeg[], maxHeight: 0 },
  { vectors: colVectors, orderOut: [] as number[], segsOut: [] as DendroSeg[], maxHeight: 0 },
];

for (const target of clusterTargets) {
  const vecs = target.vectors;
  const allNodes: ClusterNode[] = vecs.map((v, i) => ({
    id: i,
    height: 0,
    leaves: [i],
    leftId: null,
    rightId: null,
    pos: 0,
    centroid: v.slice(),
    size: 1,
  }));
  const activeIds = vecs.map((_, i) => i);

  while (activeIds.length > 1) {
    let minCost = Infinity;
    let bestAIdx = 0;
    let bestBIdx = 1;
    for (let i = 0; i < activeIds.length; i++) {
      for (let j = i + 1; j < activeIds.length; j++) {
        const nodeA = allNodes[activeIds[i]];
        const nodeB = allNodes[activeIds[j]];
        let sqDist = 0;
        for (let k = 0; k < nodeA.centroid.length; k++) {
          const diff = nodeA.centroid[k] - nodeB.centroid[k];
          sqDist += diff * diff;
        }
        const cost = ((nodeA.size * nodeB.size) / (nodeA.size + nodeB.size)) * sqDist;
        if (cost < minCost) {
          minCost = cost;
          bestAIdx = i;
          bestBIdx = j;
        }
      }
    }
    const idA = activeIds[bestAIdx];
    const idB = activeIds[bestBIdx];
    const nodeA = allNodes[idA];
    const nodeB = allNodes[idB];
    const mergedSize = nodeA.size + nodeB.size;
    const mergedCentroid = nodeA.centroid.map(
      (v, k) => (v * nodeA.size + nodeB.centroid[k] * nodeB.size) / mergedSize,
    );
    const newId = allNodes.length;
    allNodes.push({
      id: newId,
      height: Math.sqrt(minCost),
      leaves: [...nodeA.leaves, ...nodeB.leaves],
      leftId: idA,
      rightId: idB,
      pos: 0,
      centroid: mergedCentroid,
      size: mergedSize,
    });
    activeIds.splice(bestBIdx, 1);
    activeIds.splice(bestAIdx, 1);
    activeIds.push(newId);
  }

  const rootNode = allNodes[activeIds[0]];
  target.maxHeight = rootNode.height;

  const stack = [rootNode.id];
  while (stack.length > 0) {
    const curr = allNodes[stack.pop()!];
    if (curr.leftId === null || curr.rightId === null) {
      target.orderOut.push(curr.leaves[0]);
    } else {
      stack.push(curr.rightId);
      stack.push(curr.leftId);
    }
  }

  const posByLeaf = new Map<number, number>();
  target.orderOut.forEach((leafIdx, pos) => {
    posByLeaf.set(leafIdx, pos);
  });

  for (const node of allNodes) {
    if (node.leftId === null || node.rightId === null) {
      node.pos = posByLeaf.get(node.leaves[0])!;
    } else {
      node.pos = (allNodes[node.leftId].pos + allNodes[node.rightId].pos) / 2;
      const lNode = allNodes[node.leftId];
      const rNode = allNodes[node.rightId];
      target.segsOut.push(
        { p1: lNode.pos, d1: node.height, p2: rNode.pos, d2: node.height },
        { p1: lNode.pos, d1: lNode.height, p2: lNode.pos, d2: node.height },
        { p1: rNode.pos, d1: rNode.height, p2: rNode.pos, d2: node.height },
      );
    }
  }
}

const rowOrder = clusterTargets[0].orderOut;
const rowSegments = clusterTargets[0].segsOut;
const rowMaxHeight = clusterTargets[0].maxHeight;

const colOrder = clusterTargets[1].orderOut;
const colSegments = clusterTargets[1].segsOut;
const colMaxHeight = clusterTargets[1].maxHeight;

const orderedGeneLabels = rowOrder.map((i) => genes[i]);
const orderedSampleLabels = colOrder.map((j) => samples[j]);

// Imprint diverging ramp (fields): [position, hex] stops, sampled at the value's share of the domain
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const k = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[k - 1], stops[k]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, n: number) => parseInt(c.slice(1 + 2 * n, 3 + 2 * n), 16);
  return "#" + [0, 1, 2].map((n) => Math.round(ch(c0, n) + (ch(c1, n) - ch(c0, n)) * f).toString(16).padStart(2, "0")).join("");
};

const cells: { id: string; x: string; y: string; fill: string; value: number | undefined }[] = [];
for (let pr = 0; pr < orderedGeneLabels.length; pr++) {
  for (let pc = 0; pc < orderedSampleLabels.length; pc++) {
    const gLabel = orderedGeneLabels[pr];
    const sLabel = orderedSampleLabels[pc];
    const value = valLookup.get(`${gLabel}|${sLabel}`);
    // a missing value still draws, in the faint grid tone
    const fill = value === undefined ? t.grid : rampAt(t.divFields, 1 - (value + colorDomain) / (2 * colorDomain));
    cells.push({
      id: `${gLabel}-${sLabel}`,
      x: sLabel,
      y: gLabel,
      fill,
      value,
    });
  }
}

// Round tick values inside the symmetric domain
const colorbarTicks = Array.from({ length: 2 * Math.floor(colorDomain) + 1 }, (_, k) => k - Math.floor(colorDomain));

function ClusteredOverlay() {
  const xScale = useXScale() as unknown as ((v: string) => number) & { bandwidth: () => number };
  const yScale = useYScale() as unknown as ((v: string) => number) & { bandwidth: () => number };
  const drawingArea = useDrawingArea();

  const bw = xScale.bandwidth();
  const bh = yScale.bandwidth();

  const nCols = orderedSampleLabels.length;
  const nRows = orderedGeneLabels.length;
  const colStep = drawingArea.width / nCols;
  const rowStep = drawingArea.height / nRows;

  const colDendroYBottom = drawingArea.top - 10;
  const colDendroYTop = HEADER_H + 8;

  // tree, strip and matrix touch: the strip ends at the matrix, the tree at the strip
  const rowStripLeft = drawingArea.left - ROW_ANNOT_W;
  const rowDendroXRight = rowStripLeft;
  const rowDendroXLeft = rowDendroXRight - ROW_DENDRO_W;

  const labelsW = Y_AXIS_WIDTH; // gene names sit right of the matrix
  const cbX = drawingArea.left + drawingArea.width + labelsW + 28;
  const cbW = 18;
  const cbTop = drawingArea.top + drawingArea.height * 0.25;
  const cbH = drawingArea.height * 0.52;

  const legX = drawingArea.left + drawingArea.width + labelsW + 18;
  const legY = HEADER_H + 6;

  const [tip, setTip] = useState<{ gene: string; sample: string; value: number | undefined } | null>(null);
  const tipLines = tip
    ? [`${GENE}: ${tip.gene}`, `${SAMPLE}: ${tip.sample}`, `${EXPR}: ${tip.value === undefined ? "no value" : tip.value.toFixed(2)}`]
    : [];
  const tipW = Math.max(0, ...tipLines.map((l) => l.length)) * TIP_FONT * 0.58 + 20;
  const tipCx = tip ? (xScale(tip.sample) ?? 0) + bw / 2 : 0;
  const tipCy = tip ? (yScale(tip.gene) ?? 0) + bh / 2 : 0;
  const tipX = Math.min(Math.max(tipCx - tipW / 2, 4), SIZE.width - tipW - 4);
  const tipY = tipCy + bh / 2 + 6 + 4 * (TIP_FONT + 6) > SIZE.height ? tipCy - bh / 2 - 6 - tipLines.length * (TIP_FONT + 6) - 12 : tipCy + bh / 2 + 6;

  return (
    <g>
      <defs>
        <linearGradient id="clusteredHeatmapDivGrad" x1="0" y1="0" x2="0" y2="1">
          {t.divFields.map(([pos, hex]) => (
            <stop key={pos} offset={`${pos * 100}%`} stopColor={hex} />
          ))}
        </linearGradient>
      </defs>

      {/* Heatmap cells */}
      {cells.map((cell) => (
        <rect
          key={cell.id}
          x={xScale(cell.x)}
          y={yScale(cell.y)}
          width={bw}
          height={bh}
          fill={cell.fill}
          onMouseEnter={() => setTip({ gene: cell.y, sample: cell.x, value: cell.value })}
          onMouseLeave={() => setTip(null)}
        />
      ))}

      {/* Gene pathway annotation strip (only when the row_group column is given) */}
      {hasGroup && orderedGeneLabels.map((gLabel, pos) => {
        const pathway = geneToPathway.get(gLabel);
        if (pathway === undefined) return null;
        const cy = drawingArea.top + rowStep * (pos + 0.5);
        return (
          <rect
            key={`row-strip-${gLabel}`}
            x={rowStripLeft}
            y={cy - rowStep / 2}
            width={ROW_ANNOT_W}
            height={rowStep}
            fill={pathwayColorMap.get(pathway)}
          />
        );
      })}

      {/* Column dendrogram (samples) */}
      {colSegments.map((s, i) => {
        const x1 = drawingArea.left + colStep * (s.p1 + 0.5);
        const x2 = drawingArea.left + colStep * (s.p2 + 0.5);
        const y1 = colDendroYBottom - (s.d1 / colMaxHeight) * (colDendroYBottom - colDendroYTop);
        const y2 = colDendroYBottom - (s.d2 / colMaxHeight) * (colDendroYBottom - colDendroYTop);
        return (
          <line
            key={`col-seg-${i}`}
            x1={x1}
            y1={y1}
            x2={x2}
            y2={y2}
            stroke={t.ink}
            strokeWidth={1.5}
            strokeLinecap="round"
          />
        );
      })}

      {/* Row dendrogram (genes) */}
      {rowSegments.map((s, i) => {
        const x1 = rowDendroXRight - (s.d1 / rowMaxHeight) * (rowDendroXRight - rowDendroXLeft);
        const x2 = rowDendroXRight - (s.d2 / rowMaxHeight) * (rowDendroXRight - rowDendroXLeft);
        const y1 = drawingArea.top + rowStep * (s.p1 + 0.5);
        const y2 = drawingArea.top + rowStep * (s.p2 + 0.5);
        return (
          <line
            key={`row-seg-${i}`}
            x1={x1}
            y1={y1}
            x2={x2}
            y2={y2}
            stroke={t.ink}
            strokeWidth={1.5}
            strokeLinecap="round"
          />
        );
      })}

      {/* Pathway legend with square swatches and a section title */}
      {hasGroup && (
        <text x={legX} y={legY} fontSize={14} fontWeight={600} fill={t.ink} dominantBaseline="central">
          {PATHWAY}
        </text>
      )}
      {pathways.map((pw, idx) => {
        const py = legY + 22 + idx * 22;
        return (
          <g key={`pw-leg-${pw}`}>
            <rect x={legX} y={py - 6} width={12} height={12} rx={2} fill={pathwayColorMap.get(pw)} />
            <text x={legX + 18} y={py} fontSize={14} fill={t.inkSoft} dominantBaseline="central">
              {pw}
            </text>
          </g>
        );
      })}

      {/* Diverging colorbar */}
      <rect x={cbX} y={cbTop} width={cbW} height={cbH} fill="url(#clusteredHeatmapDivGrad)" rx={3} />
      {colorbarTicks.map((tick) => {
        const ty = cbTop + cbH * (1 - (tick + colorDomain) / (2 * colorDomain));
        return (
          <g key={tick}>
            <line x1={cbX + cbW} y1={ty} x2={cbX + cbW + 6} y2={ty} stroke={t.inkSoft} strokeWidth={1} />
            <text
              x={cbX + cbW + 10}
              y={ty}
              fontSize={14}
              fill={t.inkSoft}
              dominantBaseline="central"
            >
              {tick}
            </text>
          </g>
        );
      })}
      <text
        x={cbX + cbW + 64}
        y={cbTop + cbH / 2}
        fontSize={14}
        fill={t.inkSoft}
        textAnchor="middle"
        transform={`rotate(-90, ${cbX + cbW + 64}, ${cbTop + cbH / 2})`}
      >
        {EXPR}
      </text>
      {tip && (
        <g pointerEvents="none">
          <rect x={tipX} y={tipY} width={tipW} height={tipLines.length * (TIP_FONT + 6) + 12} rx={4} fill={t.elevatedBg} stroke={t.inkSoft} strokeWidth={1} />
          {tipLines.map((line, k) => (
            <text key={k} x={tipX + 10} y={tipY + 12 + (k + 0.5) * (TIP_FONT + 6)} fontSize={TIP_FONT} fill={t.ink} dominantBaseline="central">
              {line}
            </text>
          ))}
        </g>
      )}
    </g>
  );
}

export default function Chart() {
  const subtitle = `Ward hierarchical clustering of ${orderedGeneLabels.length} genes × ${orderedSampleLabels.length} samples; 0 is a gene's mean over all samples`;

  return (
    <ChartsContainer
      width={SIZE.width}
      height={SIZE.height}
      series={[]}
      margin={MARGIN}
      skipAnimation
      xAxis={[
        {
          scaleType: "band",
          data: orderedSampleLabels,
          height: X_AXIS_HEIGHT,
          categoryGapRatio: 0.1,
          disableLine: true,
          disableTicks: true,
          tickLabelStyle: { fontSize: 14, fill: t.inkSoft, angle: -45, textAnchor: "end" },
        },
      ]}
      yAxis={[
        {
          scaleType: "band",
          position: "right",
          data: orderedGeneLabels,
          width: Y_AXIS_WIDTH,
          categoryGapRatio: 0.1,
          disableLine: true,
          disableTicks: true,
          tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
        },
      ]}
    >
      <ClusteredOverlay />
      <ChartsXAxis />
      <ChartsYAxis />
      <text
        x={SIZE.width / 2}
        y={34}
        fontSize={22}
        fontWeight={600}
        fill={t.ink}
        textAnchor="middle"
      >
        {TITLE}
      </text>
      <text
        x={SIZE.width / 2}
        y={60}
        fontSize={15}
        fill={t.inkSoft}
        textAnchor="middle"
      >
        {subtitle}
      </text>
    </ChartsContainer>
  );
}
