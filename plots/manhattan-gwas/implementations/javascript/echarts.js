// anyplot.ai
// manhattan-gwas: Manhattan Plot for GWAS
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// --- Deterministic PRNG (32-bit LCG via Math.imul, never returns exactly 0) -
let seed = 42;
function rand() {
  seed = (Math.imul(seed, 1103515245) + 12345) | 0;
  return (seed >>> 0) / 4294967296 + 1e-9;
}

// --- Chromosome layout (approximate GRCh38 lengths, Mb) ---------------------
const CHROMOSOMES = [
  ["1", 249],
  ["2", 243],
  ["3", 198],
  ["4", 190],
  ["5", 182],
  ["6", 171],
  ["7", 159],
  ["8", 145],
  ["9", 138],
  ["10", 134],
  ["11", 135],
  ["12", 133],
  ["13", 114],
  ["14", 107],
  ["15", 102],
  ["16", 90],
  ["17", 83],
  ["18", 80],
  ["19", 59],
  ["20", 64],
  ["21", 47],
  ["22", 51],
  ["X", 156],
];

// --- Simulated GWAS association peaks (chromosome index, position fraction,
// peak height added to the null -log10(p), and width of the LD-decay window) -
const PEAKS = [
  { chrIdx: 1, frac: 0.62, height: 12.5, width: 1.2 }, // chr2 — genome-wide hit
  { chrIdx: 5, frac: 0.3, height: 9.8, width: 1.0 }, // chr6 — genome-wide hit
  { chrIdx: 8, frac: 0.75, height: 15.4, width: 1.4 }, // chr9 — strongest hit
  { chrIdx: 11, frac: 0.55, height: 6.4, width: 0.9 }, // chr12 — suggestive only
  { chrIdx: 14, frac: 0.45, height: 8.1, width: 0.8 }, // chr15 — genome-wide hit
  { chrIdx: 22, frac: 0.2, height: 10.6, width: 1.1 }, // chrX — genome-wide hit
];

// Constants: significance thresholds as -log10(p)
const GENOME_WIDE = 7.3; // p < 5e-8
const SUGGESTIVE = 5; // p < 1e-5

// Columns: set these to your data's column names
const CHROMOSOME = "Chromosome"; // role: chromosome
const POSITION = "Position (bp)"; // role: position
const P_VALUE = "P value"; // role: p_value

// Data: replace this block with your own records, one object per row
const data = CHROMOSOMES.flatMap(([name, lengthMb], idx) => {
  const peak = PEAKS.find((p) => p.chrIdx === idx);
  return Array.from({ length: Math.round(lengthMb * 30) }, () => {
    const posMb = rand() * lengthMb;
    const dist = peak ? posMb - peak.frac * lengthMb : 0;
    const boost = peak
      ? peak.height * Math.exp(-(dist * dist) / (2 * peak.width * peak.width))
      : 0;
    const negLogP = Math.min(-Math.log10(rand()) + boost, 20);
    return {
      [CHROMOSOME]: name,
      [POSITION]: Math.round(posMb * 1e6),
      [P_VALUE]: Math.pow(10, -negLogP),
    };
  });
});

// Plot: reads only data and the constants above
const chromosomes = [...new Set(data.map((d) => d[CHROMOSOME]))];
let offset = 0;
const primaryChr = []; // 1st, 3rd, ... chromosome in order — brand green
const secondaryChr = []; // 2nd, 4th, ... chromosome in order — second palette color
const significant = []; // genome-wide significant SNPs — matte red
const tickPositions = [];

chromosomes.forEach((name, idx) => {
  const rows = data.filter((d) => d[CHROMOSOME] === name);
  const lengthMb =
    Math.max(...rows.map((d) => d[POSITION])) / 1e6;
  rows.forEach((d) => {
    const negLogP = -Math.log10(d[P_VALUE]);
    const point = [offset + d[POSITION] / 1e6, negLogP];
    if (negLogP >= GENOME_WIDE) significant.push(point);
    else if (idx % 2 === 0) primaryChr.push(point);
    else secondaryChr.push(point);
  });
  tickPositions.push(offset + lengthMb / 2);
  offset += lengthMb;
});

const totalLength = offset;
const chrNameByTick = new Map(
  tickPositions.map((pos, idx) => [pos, chromosomes[idx]]),
);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: "manhattan-gwas · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 100, right: 60, top: 100, bottom: 90 },
  xAxis: {
    type: "value",
    min: 0,
    max: totalLength,
    name: CHROMOSOME,
    nameLocation: "center",
    nameGap: 44,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      customValues: tickPositions,
      formatter: (value) => chrNameByTick.get(value) ?? "",
    },
  },
  yAxis: {
    type: "value",
    name: "-log10(p)",
    nameLocation: "end",
    nameGap: 20,
    nameTextStyle: { color: t.inkSoft, fontSize: 16, align: "left" },
    min: 0,
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Odd chromosomes",
      type: "scatter",
      data: primaryChr,
      symbolSize: 6,
      progressive: 0,
      itemStyle: { color: t.palette[0], opacity: 0.75 },
      markLine: {
        symbol: "none",
        silent: true,
        animation: false,
        lineStyle: { type: "dashed", width: 2 },
        label: {
          show: true,
          position: "insideStartTop",
          align: "left",
          color: t.inkSoft,
          fontSize: 14,
          formatter: "{b}",
          padding: [4, 8],
        },
        data: [
          {
            yAxis: GENOME_WIDE,
            name: "Genome-wide (p<5×10⁻⁸)",
            lineStyle: { color: t.palette[4] },
          },
          {
            yAxis: SUGGESTIVE,
            name: "Suggestive (p<1×10⁻⁵)",
            lineStyle: { color: t.amber },
          },
        ],
      },
    },
    {
      name: "Even chromosomes",
      type: "scatter",
      data: secondaryChr,
      symbolSize: 6,
      progressive: 0,
      itemStyle: { color: t.palette[1], opacity: 0.75 },
    },
    {
      name: "Genome-wide significant",
      type: "scatter",
      data: significant,
      symbolSize: 8,
      progressive: 0,
      itemStyle: { color: t.palette[4], opacity: 0.95 },
    },
  ],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
