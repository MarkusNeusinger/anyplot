// anyplot.ai
// manhattan-gwas: Manhattan Plot for GWAS
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const SIG_P = 5e-8; // genome-wide significance
const SUGGESTIVE_P = 1e-5; // suggestive association
const BP_PER_MB = 1e6;
// GRCh38 chromosome lengths in Mb: each region is drawn as wide as its real chromosome.
const LENGTHS_MB = {
  1: 248.96, 2: 242.19, 3: 198.3, 4: 190.21, 5: 181.54, 6: 170.81, 7: 159.35, 8: 145.14, 9: 138.39, 10: 133.8,
  11: 135.09, 12: 133.28, 13: 114.36, 14: 107.04, 15: 101.99, 16: 90.34, 17: 83.26, 18: 80.37, 19: 58.62, 20: 64.44,
  21: 46.71, 22: 50.82, X: 156.04, Y: 57.23,
};

// Columns: set these to your data's column names
const CHROMOSOME = "Chromosome"; // role: chromosome
const POSITION = "Position (bp)"; // role: position
const P_VALUE = "p-value"; // role: p_value

// Data: replace this block with your own records, one object per row
// (for example one per variant loaded from a GWAS results table).
// Simulated GWAS: p-values uniform under the null, plus a few Gaussian
// association peaks (LD blocks). A tiny LCG keeps the browser-side sample
// reproducible.
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const names = Object.keys(LENGTHS_MB);
  const lengthsMb = Object.values(LENGTHS_MB);
  const peakChroms = new Set([1, 5, 10, 14, 18]);
  const snpsPerMb = 40;
  const rows = [];
  lengthsMb.forEach((length, c) => {
    const hasPeak = peakChroms.has(c);
    const peakPos = hasPeak ? rand() * length : null;
    const peakHeight = hasPeak ? 9 + rand() * 5 : 0;
    const peakWidth = 2.5 + rand() * 2;
    const snpCount = Math.round(length * snpsPerMb);
    for (let i = 0; i < snpCount; i++) {
      const pos = rand() * length;
      let negLogP = -Math.log10(1 - rand());
      if (hasPeak) {
        const dist = pos - peakPos;
        negLogP += peakHeight * Math.exp(-(dist * dist) / (2 * peakWidth * peakWidth)) * (0.7 + rand() * 0.3);
      }
      rows.push({ [CHROMOSOME]: names[c], [POSITION]: Math.round(pos * BP_PER_MB), [P_VALUE]: Math.pow(10, -negLogP) });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
// Chromosomes in order of appearance, each as wide as its real length
// (the last variant's position when the length is unknown).
const chromNames = [...new Set(data.map((d) => d[CHROMOSOME]))];
const chromLengths = chromNames.map((name) => LENGTHS_MB[name] ?? 0);
for (const d of data) {
  const c = chromNames.indexOf(d[CHROMOSOME]);
  chromLengths[c] = Math.max(chromLengths[c], d[POSITION] / BP_PER_MB);
}
const offsets = [];
let cumulative = 0;
for (const length of chromLengths) {
  offsets.push(cumulative);
  cumulative += length;
}
const genomeLength = cumulative;
const tickPositions = chromLengths.map((length, i) => offsets[i] + length / 2);

const sigThreshold = -Math.log10(SIG_P); // ≈ 7.30
const suggestiveThreshold = -Math.log10(SUGGESTIVE_P); // 5

const oddPoints = [];
const evenPoints = [];
const sigPoints = [];
for (const d of data) {
  const c = chromNames.indexOf(d[CHROMOSOME]);
  const point = [offsets[c] + d[POSITION] / BP_PER_MB, -Math.log10(d[P_VALUE])];
  if (d[P_VALUE] <= SIG_P) sigPoints.push(point);
  else (c % 2 === 0 ? oddPoints : evenPoints).push(point);
}

// Subtle alternating background band per chromosome region.
const chromBands = chromLengths.map((length, i) => ({
  from: offsets[i],
  to: offsets[i] + length,
  color: i % 2 === 0 ? "transparent" : Highcharts.color(t.ink).setOpacity(0.035).get(),
}));

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "manhattan-gwas · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: CHROMOSOME, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    // 5% of blank headroom past MT reserves a data-free strip for the
    // right-anchored threshold-line labels below, so they never collide with
    // a randomly placed peak (a fixed pixel offset can't guarantee that).
    max: genomeLength * 1.05,
    tickPositions,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    plotBands: chromBands,
    labels: {
      style: { color: t.inkSoft, fontSize: "13px" },
      formatter() {
        return chromNames[tickPositions.indexOf(this.value)];
      },
    },
  },
  yAxis: {
    title: { text: "−log₁₀(p-value)", style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: sigThreshold,
        color: t.palette[4],
        dashStyle: "Dash",
        width: 2,
        zIndex: 4,
        label: {
          text: "Genome-wide significance (5×10⁻⁸)",
          align: "right",
          x: -10,
          y: -6,
          style: { color: t.palette[4], fontSize: "13px" },
        },
      },
      {
        value: suggestiveThreshold,
        color: t.inkSoft,
        dashStyle: "Dot",
        width: 2,
        zIndex: 4,
        label: {
          text: "Suggestive (1×10⁻⁵)",
          align: "right",
          x: -10,
          y: -6,
          style: { color: t.inkSoft, fontSize: "13px" },
        },
      },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolHeight: 12,
    symbolWidth: 12,
    symbolRadius: 6,
  },
  tooltip: {
    formatter() {
      // Hover text names the chromosome and the position within it, not the cumulative x.
      let c = offsets.length - 1;
      while (offsets[c] > this.x) c--;
      return `Chromosome ${chromNames[c]}, ${(this.x - offsets[c]).toFixed(1)} Mb<br/>−log₁₀(p): <b>${this.y.toFixed(2)}</b>`;
    },
  },
  plotOptions: {
    series: { animation: false, turboThreshold: 0 },
    scatter: {
      marker: { radius: 1.8, symbol: "circle", states: { hover: { radiusPlus: 2.5 } } },
    },
  },
  series: [
    {
      name: "Odd chromosomes",
      data: oddPoints,
      color: Highcharts.color(t.palette[0]).setOpacity(0.6).get(),
      legendSymbol: "rectangle",
      legendSymbolColor: t.palette[0],
    },
    {
      name: "Even chromosomes",
      data: evenPoints,
      color: Highcharts.color(t.palette[2]).setOpacity(0.6).get(),
      legendSymbol: "rectangle",
      legendSymbolColor: t.palette[2],
    },
    {
      name: "Genome-wide significant",
      data: sigPoints,
      color: t.palette[4],
      marker: { radius: 3.6 },
      legendSymbol: "rectangle",
      legendSymbolColor: t.palette[4],
      zIndex: 5,
    },
  ],
});
