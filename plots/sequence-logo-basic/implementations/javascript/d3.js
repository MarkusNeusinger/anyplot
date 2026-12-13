// anyplot.ai
// sequence-logo-basic: Sequence Logo for Motif Visualization
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 60, bottom: 100, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Distinctive typeface pairing: serif display face for the title, workhorse
// sans-serif for chrome/glyphs.
const TITLE_FONT = "Georgia, 'Times New Roman', serif";
const CHROME_FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif";

// Constants
// Standard nucleotide color convention (A green / C blue / G ochre / T red),
// mapped onto the closest Imprint hues: a domain-convention semantic exception.
const LETTER_COLOR = { A: t.palette[0], C: t.palette[2], G: t.palette[3], T: t.palette[4] };

// Columns: set these to your data's column names
const POSITION = "Position"; // role: position
const LETTER = "Letter"; // role: letter
const FREQUENCY = "Relative frequency"; // role: frequency

// Data: relative letter frequencies at each aligned position of a synthetic
// transcription-factor binding-site motif (10 positions, DNA). Replace with your own records.
const data = [
  [0.7, 0.1, 0.1, 0.1],
  [0.05, 0.05, 0.8, 0.1],
  [0.05, 0.05, 0.05, 0.85],
  [0.3, 0.25, 0.25, 0.2],
  [0.1, 0.75, 0.1, 0.05],
  [0.9, 0.04, 0.03, 0.03],
  [0.4, 0.3, 0.2, 0.1],
  [0.2, 0.1, 0.65, 0.05],
  [0.1, 0.25, 0.1, 0.55],
  [0.28, 0.27, 0.24, 0.21],
].flatMap((freqs, i) =>
  ["A", "C", "G", "T"].map((letter, j) => ({ [POSITION]: i + 1, [LETTER]: letter, [FREQUENCY]: freqs[j] })),
);

// Plot
// Shannon-entropy information content; the ceiling is log2(alphabet size), 2 bits for DNA.
const maxBits = Math.log2(new Set(data.map((d) => d[LETTER])).size);
const stacks = Array.from(d3.group(data, (d) => d[POSITION]), ([position, rows]) => {
  const present = rows.filter((d) => d[FREQUENCY] != null && d[FREQUENCY] > 0);
  const infoBits = maxBits + d3.sum(present, (d) => d[FREQUENCY] * Math.log2(d[FREQUENCY]));
  const letters = present
    .slice()
    .sort((a, b) => a[FREQUENCY] - b[FREQUENCY]) // ascending: least-frequent letter drawn first (bottom), most-frequent lands on top
    .map((d) => ({ letter: d[LETTER], height: d[FREQUENCY] * infoBits }));
  return { position, infoBits, letters };
});

// Scales
const x = d3
  .scaleBand()
  .domain(stacks.map((s) => s.position))
  .range([0, iw])
  .padding(0.18);
const y = d3.scaleLinear().domain([0, maxBits]).range([ih, 0]);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Subtle y-axis gridlines only
g.append("g")
  .selectAll("line")
  .data(y.ticks(4))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Letter stacks: glyphs stretched to fill their allocated cell
const colWidth = x.bandwidth();
const measure = document.createElement("canvas").getContext("2d");
measure.font = `900 100px ${CHROME_FONT}`;
for (const stack of stacks) {
  let cumulative = 0;
  const colX = x(stack.position);
  for (const item of stack.letters) {
    const yTop = y(cumulative + item.height);
    const yBottom = y(cumulative);
    const pixelHeight = yBottom - yTop;
    cumulative += item.height;
    if (pixelHeight <= 0) continue;

    const glyph = g
      .append("text")
      .attr("x", 0)
      .attr("y", 0)
      .style("font-family", CHROME_FONT)
      .style("font-weight", "900")
      .style("font-size", "100px")
      .style("fill", LETTER_COLOR[item.letter] ?? t.palette[1])
      .text(item.letter);

    // Ink bounds of the glyph at the measuring size, relative to its baseline origin
    const ink = measure.measureText(item.letter);
    const inkWidth = ink.actualBoundingBoxLeft + ink.actualBoundingBoxRight;
    const inkHeight = ink.actualBoundingBoxAscent + ink.actualBoundingBoxDescent;
    const scaleX = colWidth / inkWidth;
    const scaleY = pixelHeight / inkHeight;
    const tx = colX + ink.actualBoundingBoxLeft * scaleX;
    const ty = yTop + ink.actualBoundingBoxAscent * scaleY;
    glyph.attr("transform", `translate(${tx},${ty}) scale(${scaleX},${scaleY})`);
  }
}

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickSize(0).tickPadding(12));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-family", CHROME_FONT).style("font-size", "16px");
xAxis.select(".domain").attr("stroke", t.inkSoft);

const yAxis = g.append("g").call(d3.axisLeft(y).ticks(4).tickSize(0).tickPadding(12));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-family", CHROME_FONT).style("font-size", "16px");
yAxis.select(".domain").attr("stroke", t.inkSoft);

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-family", CHROME_FONT)
  .style("font-size", "18px")
  .text(POSITION);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -85)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-family", CHROME_FONT)
  .style("font-size", "18px")
  .text("Information content (bits)");

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-family", TITLE_FONT)
  .style("font-size", "22px")
  .style("font-weight", "700")
  .text("sequence-logo-basic · javascript · d3 · anyplot.ai");
