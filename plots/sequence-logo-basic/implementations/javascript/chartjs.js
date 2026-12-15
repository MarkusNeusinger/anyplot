// anyplot.ai
// sequence-logo-basic: Sequence Logo for Motif Visualization
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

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

const letterColor = (letter) => LETTER_COLORS[letter] ?? t.palette[Object.keys(LETTER_COLORS).length];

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

// Custom element: a bar whose draw() paints its letter stretched
// (non-uniform scale) to fill the bar's rectangle. Chart.js computes the
// stacked geometry and calls draw() for every data point.
class GlyphElement extends Chart.BarElement {
  draw(ctx) {
    const { x, y, base, width, options } = this;
    const rectWidth = width * 0.88;
    const rectTop = y + 0.5;
    const rectBottom = base - 0.5;
    const rectHeight = rectBottom - rectTop;
    if (rectHeight <= 0) return;
    ctx.save();
    ctx.font = '800 100px "Arial", "Helvetica Neue", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "alphabetic";
    const metrics = ctx.measureText(options.letter);
    // Shadow (unlike stroke) isn't stretched by the non-uniform scale below,
    // so it gives a crisp, undistorted separation edge.
    ctx.shadowColor = t.pageBg;
    ctx.shadowBlur = 3;
    ctx.translate(x, rectBottom);
    ctx.scale(rectWidth / metrics.width, rectHeight / (metrics.actualBoundingBoxAscent || 72));
    ctx.fillStyle = options.backgroundColor;
    ctx.fillText(options.letter, 0, 0);
    ctx.restore();
  }
}
GlyphElement.id = "glyph";
GlyphElement.defaults = { ...Chart.BarElement.defaults, letter: "" };

class LogoController extends Chart.BarController {}
LogoController.id = "logo";
LogoController.defaults = { ...Chart.BarController.defaults, dataElementType: "glyph" };
LogoController.overrides = Chart.BarController.overrides;
Chart.register(GlyphElement, LogoController);

// One dataset per stack rank; each point's value is that rank's letter
// frequency scaled by the position's information content, and its letter and
// color are resolved per point.
const datasets = letters.map((_, rank) => ({
  type: "logo",
  data: positions.map((_, i) => rankedLetters[i][rank].freq * infoContent[i]),
  stack: "logo",
  letter: (c) => rankedLetters[c.dataIndex][rank].letter,
  backgroundColor: (c) => letterColor(rankedLetters[c.dataIndex][rank].letter),
  borderWidth: 0,
  categoryPercentage: 1.0,
  barPercentage: 0.86,
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "logo",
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
