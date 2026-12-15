// anyplot.ai
// sequence-logo-basic: Sequence Logo for Motif Visualization
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Standard nucleotide color convention (A=green, C=blue, G=orange/yellow,
// T=red) on the closest Imprint hues: the semantic exception of the style
// guide allows it because the association is a shared domain convention.
// Letters outside the map (protein residues) fall back to their palette position.
const LETTER_COLORS = {
  A: t.palette[0], // green
  C: t.palette[2], // blue
  G: t.palette[3], // ochre (stands in for orange/yellow)
  T: t.palette[4], // red
};

// Columns: set these to your data's column names
const POSITION = "Position"; // role: position
const LETTER = "Letter"; // role: letter
const FREQUENCY = "Frequency"; // role: frequency

// Data: replace this block with your own records, one object per row.
// A 12-bp transcription-factor binding site: a highly conserved E-box core
// (CACGTG, the canonical bHLH recognition motif) flanked by weakly preferred
// positions. Each row of the matrix lists the frequencies of A, C, G, T.
const nucleotides = ["A", "C", "G", "T"];
const frequencyMatrix = [
  [0.45, 0.2, 0.15, 0.2],
  [0.18, 0.19, 0.45, 0.18],
  [0.18, 0.46, 0.18, 0.18],
  [0.15, 0.55, 0.1, 0.2],
  [0.05, 0.85, 0.05, 0.05],
  [0.82, 0.06, 0.06, 0.06],
  [0.05, 0.83, 0.06, 0.06],
  [0.05, 0.06, 0.84, 0.05],
  [0.05, 0.05, 0.06, 0.84],
  [0.06, 0.05, 0.83, 0.06],
  [0.16, 0.18, 0.46, 0.2],
  [0.46, 0.16, 0.18, 0.2],
];
const data = frequencyMatrix.flatMap((freqs, i) =>
  nucleotides.map((letter, j) => ({ [POSITION]: i + 1, [LETTER]: letter, [FREQUENCY]: freqs[j] })),
);

// Plot: reads only data and the constants above
const positions = [...new Set(data.map((d) => d[POSITION]))];
const letters = [...new Set(data.map((d) => d[LETTER]))];
const maxBits = Math.log2(Math.max(letters.length, 2)); // information content of a uniform column's complement

// Relative frequency of each letter at each position; a missing row counts as 0.
const frequencies = positions.map((pos) => {
  const raw = letters.map((letter) => {
    const row = data.find((d) => d[POSITION] === pos && d[LETTER] === letter);
    return row && Number.isFinite(row[FREQUENCY]) ? row[FREQUENCY] : 0;
  });
  const total = raw.reduce((a, b) => a + b, 0);
  return raw.map((v) => (total > 0 ? v / total : 0));
});

// Shannon information content per position, R(i) = max_bits - entropy(i).
const infoContent = frequencies.map((freqs) => {
  const entropy = freqs.reduce((sum, p) => (p > 0 ? sum - p * Math.log2(p) : sum), 0);
  return maxBits - entropy;
});

// Stack order per position, ascending by frequency, so the most frequent
// letter is drawn last (on top of the stack).
const rankedLetters = frequencies.map((freqs) =>
  letters.map((letter, idx) => ({ letter, freq: freqs[idx] })).sort((a, b) => a.freq - b.freq),
);

// One Chart.js dataset per stack rank; each bar segment's height is that
// rank's letter frequency scaled by the position's information content.
// Segments are transparent: Chart.js supplies the stacked layout, the glyphs
// are drawn by the plugin below.
const datasets = letters.map((_, rank) => ({
  data: positions.map((_, i) => rankedLetters[i][rank].freq * infoContent[i]),
  stack: "logo",
  backgroundColor: "transparent",
  borderWidth: 0,
  categoryPercentage: 1.0,
  barPercentage: 0.86,
}));

// Draws each letter as a glyph stretched (non-uniform scale) to exactly fill
// its stack segment's rectangle, using the pixel geometry Chart.js computed.
const sequenceLogoGlyphs = {
  id: "sequenceLogoGlyphs",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "alphabetic";
    ctx.font = '800 100px "Arial", "Helvetica Neue", sans-serif';
    for (let rank = 0; rank < letters.length; rank++) {
      const meta = chart.getDatasetMeta(rank);
      for (let i = 0; i < positions.length; i++) {
        const value = chart.data.datasets[rank].data[i];
        if (!value) continue;
        const el = meta.data[i];
        if (!el) continue;

        const rectWidth = el.width * 0.88;
        const rectTop = el.y + 0.5;
        const rectBottom = el.base - 0.5;
        const rectHeight = rectBottom - rectTop;
        if (rectHeight <= 0) continue;

        const letter = rankedLetters[i][rank].letter;
        const metrics = ctx.measureText(letter);
        const naturalWidth = metrics.width;
        const naturalHeight = metrics.actualBoundingBoxAscent || 72;

        // Shadow (unlike stroke) isn't stretched by the non-uniform glyph
        // scale below, so it gives a crisp, undistorted separation edge.
        ctx.save();
        ctx.shadowColor = t.pageBg;
        ctx.shadowBlur = 3;
        ctx.translate(el.x, rectBottom);
        ctx.scale(rectWidth / naturalWidth, rectHeight / naturalHeight);
        ctx.fillStyle = LETTER_COLORS[letter] ?? t.palette[letters.indexOf(letter)];
        ctx.fillText(letter, 0, 0);
        ctx.restore();
      }
    }
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  plugins: [sequenceLogoGlyphs],
  data: {
    labels: positions.map(String),
    datasets,
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "sequence-logo-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        stacked: true,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: POSITION, color: t.ink, font: { size: 16 } },
      },
      y: {
        stacked: true,
        min: 0,
        max: maxBits,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: "Information content (bits)", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
