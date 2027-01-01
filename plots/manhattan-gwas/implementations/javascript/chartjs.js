// anyplot.ai
// manhattan-gwas: Manhattan Plot for GWAS
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const GENOME_WIDE_P = 5e-8; // conventional genome-wide significance threshold
const SUGGESTIVE_P = 1e-5; // conventional suggestive threshold

// Columns: set these to your data's column names
const CHROMOSOME = "Chromosome"; // role: chromosome
const POSITION = "Position (Mb)"; // role: position
const P_VALUE = "p-value"; // role: p_value

// Data: replace this block with your own records, one object per row
// Simulated GWAS summary statistics: a representative subsample of variants per
// chromosome plus a few injected association peaks.
let seed = 42;
const rand = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const randNormal = () => {
  const u1 = Math.max(rand(), 1e-12);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
// Approximate human chromosome lengths (Mb), 1-22 + X
const CHROM_LENGTHS_MB = [
  248, 242, 198, 190, 181, 170, 159, 145, 138, 133, 135, 133, 114, 107, 101, 90, 83, 80, 58, 64, 46, 50, 155,
];
const CHROM_LABELS = [...Array(22).keys()].map((i) => String(i + 1)).concat("X");
// Lead variant of each association peak (chromosome, -log10 p)
const PEAKS = [
  { chrom: "2", lead: 14.6 },
  { chrom: "6", lead: 12.8 },
  { chrom: "11", lead: 11.4 },
  { chrom: "17", lead: 16.5 },
];
const NEIGHBORS = 90; // variants in linkage disequilibrium with each lead
const WINDOW_MB = 1.5; // neighbors sit within this distance of the lead
const sample = [];
CHROM_LABELS.forEach((label, i) => {
  for (let j = 0; j < 200; j++) {
    const position = rand() * CHROM_LENGTHS_MB[i];
    const p = Math.max(rand(), 1e-12);
    sample.push({ [CHROMOSOME]: label, [POSITION]: position, [P_VALUE]: p });
  }
});
PEAKS.forEach(({ chrom, lead }) => {
  const length = CHROM_LENGTHS_MB[CHROM_LABELS.indexOf(chrom)];
  const center = WINDOW_MB + rand() * (length - 2 * WINDOW_MB);
  sample.push({ [CHROMOSOME]: chrom, [POSITION]: center, [P_VALUE]: Math.pow(10, -lead) });
  for (let k = 0; k < NEIGHBORS; k++) {
    const offset = Math.max(-WINDOW_MB, Math.min(WINDOW_MB, randNormal() * 0.55));
    // significance falls off with distance from the lead, from about 2 up to just below the lead
    const negLog10p = 2 + (lead - 2) * Math.exp(-Math.abs(offset) / 0.45) * (0.2 + 0.7 * rand());
    sample.push({ [CHROMOSOME]: chrom, [POSITION]: center + offset, [P_VALUE]: Math.pow(10, -negLog10p) });
  }
});
const data = sample;

// Plot: reads only data and the constants above
const GENOME_WIDE = -Math.log10(GENOME_WIDE_P);
const SUGGESTIVE = -Math.log10(SUGGESTIVE_P);

// Chromosomes in order of appearance, laid end to end along x
const rows = data.filter((d) => d[POSITION] != null && d[P_VALUE] != null && d[P_VALUE] > 0);
const chromLabels = [...new Set(rows.map((d) => d[CHROMOSOME]))];
const chromRanges = [];
let genomeLength = 0;
chromLabels.forEach((label) => {
  const length = Math.max(...rows.filter((d) => d[CHROMOSOME] === label).map((d) => d[POSITION]));
  chromRanges.push({ label, start: genomeLength, mid: genomeLength + length / 2 });
  genomeLength += length;
});

const points = rows.map((d) => {
  const chromIndex = chromLabels.indexOf(d[CHROMOSOME]);
  return {
    x: chromRanges[chromIndex].start + d[POSITION],
    y: -Math.log10(d[P_VALUE]),
    chromIndex,
    chrom: d[CHROMOSOME],
    position: d[POSITION],
  };
});

// Split by chromosome parity (alternating colors) and significance
const evenChromPoints = points.filter((p) => p.y < GENOME_WIDE && p.chromIndex % 2 === 0);
const oddChromPoints = points.filter((p) => p.y < GENOME_WIDE && p.chromIndex % 2 === 1);
const significantPoints = points.filter((p) => p.y >= GENOME_WIDE);

// The single strongest association becomes a labeled focal point
const topHit = significantPoints.length ? significantPoints.reduce((best, p) => (p.y > best.y ? p : best)) : null;
const topHitLabel = topHit ? chromLabels[topHit.chromIndex] : "";
const restSignificant = significantPoints.filter((p) => p !== topHit);

const hexToRgba = (hex, alpha) => {
  const n = parseInt(hex.replace("#", ""), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Draws a text callout next to the top-hit marker, clamped inside the plot area
const topHitLabelPlugin = {
  id: "topHitLabel",
  afterDatasetsDraw(chart) {
    if (!topHit) return;
    const { ctx, chartArea, scales } = chart;
    const text = `Top hit — Chr ${topHitLabel}`;
    ctx.save();
    ctx.font = "bold 13px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const halfWidth = ctx.measureText(text).width / 2 + 4;
    const rawX = scales.x.getPixelForValue(topHit.x);
    const px = Math.min(Math.max(rawX, chartArea.left + halfWidth), chartArea.right - halfWidth);
    const py = scales.y.getPixelForValue(topHit.y);
    const labelY = py - 18 >= chartArea.top + 10 ? py - 18 : py + 22;
    ctx.fillText(text, px, labelY);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: `Chromosomes ${chromLabels.filter((_, i) => i % 2 === 0).slice(0, 3).join(", ")} …`,
        data: evenChromPoints,
        backgroundColor: hexToRgba(t.palette[0], 0.65),
        pointRadius: 2.5,
        pointHoverRadius: 2.5,
      },
      {
        label: `Chromosomes ${chromLabels.filter((_, i) => i % 2 === 1).slice(0, 3).join(", ")} …`,
        data: oddChromPoints,
        backgroundColor: hexToRgba(t.palette[1], 0.65),
        pointRadius: 2.5,
        pointHoverRadius: 2.5,
      },
      {
        label: "Genome-wide significant",
        data: restSignificant,
        backgroundColor: t.palette[4],
        pointRadius: 3.5,
        pointHoverRadius: 3.5,
      },
      {
        type: "line",
        label: `Genome-wide (p < ${GENOME_WIDE_P.toExponential(0)})`,
        data: [
          { x: 0, y: GENOME_WIDE },
          { x: genomeLength, y: GENOME_WIDE },
        ],
        borderColor: t.palette[4],
        borderWidth: 2,
        borderDash: [8, 6],
        pointRadius: 0,
        fill: false,
      },
      {
        type: "line",
        label: `Suggestive (p < ${SUGGESTIVE_P.toExponential(0)})`,
        data: [
          { x: 0, y: SUGGESTIVE },
          { x: genomeLength, y: SUGGESTIVE },
        ],
        borderColor: t.inkSoft,
        borderWidth: 1.5,
        borderDash: [4, 4],
        pointRadius: 0,
        fill: false,
      },
      ...(topHit
        ? [
            {
              label: `Top hit (Chr ${topHitLabel})`,
              data: [topHit],
              backgroundColor: t.amber,
              borderColor: t.ink,
              borderWidth: 1.5,
              pointRadius: 8,
              pointHoverRadius: 8,
              pointStyle: "rectRot",
            },
          ]
        : []),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "manhattan-gwas · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      tooltip: {
        filter: (item) => item.raw.chrom !== undefined,
        callbacks: {
          title: () => "",
          label: (item) =>
            `Chromosome ${item.raw.chrom}, ${item.raw.position.toFixed(1)} Mb, -log10(p) ${item.raw.y.toFixed(2)}`,
        },
      },
      legend: {
        display: true,
        position: "bottom",
        labels: { color: t.inkSoft, font: { size: 16 }, boxWidth: 18, padding: 16 },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: genomeLength,
        afterBuildTicks: (axis) => {
          axis.ticks = chromRanges.map((r) => ({ value: r.mid }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => {
            const range = chromRanges.find((r) => r.mid === value);
            return range ? range.label : "";
          },
        },
        grid: { display: false },
        title: { display: true, text: CHROMOSOME, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: 0,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: `-log10(${P_VALUE})`, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [topHitLabelPlugin],
});
