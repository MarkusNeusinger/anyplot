// anyplot.ai
// scatter-text: Scatter Plot with Text Labels Instead of Points
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 50, bottom: 70, left: 70 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const X = "Component 1"; // role: x
const Y = "Component 2"; // role: y
const LABEL = "Language"; // role: label
const PARADIGM = "Paradigm"; // role: extra
const PROMINENCE = "Prominence"; // role: extra

// Data: replace this block with your own records, one object per row
// Programming languages positioned as if by dimensionality reduction over a
// paradigm/use-case embedding: four loosely separated islands, like word
// embeddings after t-SNE/UMAP. Prominence (1-3) says how well known a language is.
let seed = 42;
const rand = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
};
const ISLANDS = [
  { name: "Systems", cx: 25, cy: 75 },
  { name: "Web", cx: 75, cy: 75 },
  { name: "Data Science", cx: 25, cy: 25 },
  { name: "Functional", cx: 75, cy: 25 },
];
const LANGUAGES = {
  Systems: [["C", 3], ["C++", 3], ["Rust", 3], ["Go", 3], ["Fortran", 2], ["Zig", 1], ["Ada", 1], ["Assembly", 1], ["D", 1], ["Nim", 1]],
  Web: [["JavaScript", 3], ["TypeScript", 3], ["PHP", 2], ["Ruby", 2], ["HTML", 2], ["CSS", 2], ["Perl", 1], ["Dart", 1], ["Elm", 1], ["CoffeeScript", 1]],
  "Data Science": [["Python", 3], ["R", 3], ["SQL", 2], ["Julia", 2], ["MATLAB", 2], ["Scala", 2], ["SAS", 1], ["Stata", 1], ["Mathematica", 1], ["SPSS", 1]],
  Functional: [["Haskell", 2], ["Elixir", 2], ["Lisp", 1], ["Clojure", 1], ["Erlang", 1], ["F#", 1], ["OCaml", 1], ["Scheme", 1], ["Prolog", 1], ["Racket", 1]],
};
const data = ISLANDS.flatMap((island) =>
  LANGUAGES[island.name].map(([name, prominence]) => ({
    [X]: island.cx + (rand() - 0.5) * 32,
    [Y]: island.cy + (rand() - 0.5) * 32,
    [LABEL]: name,
    [PARADIGM]: island.name,
    [PROMINENCE]: prominence,
  })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[X] != null && d[Y] != null && d[LABEL] != null);
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: the domains pad the data extent so edge labels stay whole
const padded = (values) => {
  const [lo, hi] = d3.extent(values);
  const pad = (hi - lo) * 0.07 || 1;
  return [lo - pad, hi + pad];
};
const x = d3.scaleLinear().domain(padded(rows.map((d) => d[X]))).range([0, iw]);
const y = d3.scaleLinear().domain(padded(rows.map((d) => d[Y]))).range([ih, 0]);
const groups = Array.from(new Set(rows.map((d) => d[PARADIGM])));
const color = d3.scaleOrdinal().domain(groups).range(t.palette);
const [pMin, pMax] = d3.extent(rows, (d) => d[PROMINENCE]);
const fontSize = d3.scaleLinear().domain([pMin, pMax]).range([16, 20]);
// Translucent text dims against the dark page, so the floor is higher there
const opacityFloor = window.ANYPLOT_THEME === "dark" ? 0.95 : 0.8;
const opacity = d3.scaleLinear().domain([pMin, pMax]).range([opacityFloor, 1]);

// Labels as markers: each word is centered on its exact (x, y) value; where
// words crowd together, smaller size and translucency keep each one readable.
g.selectAll("text.point")
  .data(rows)
  .join("text")
  .attr("class", "point")
  .attr("x", (d) => x(d[X]))
  .attr("y", (d) => y(d[Y]))
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .style("font-size", (d) => `${fontSize(d[PROMINENCE])}px`)
  .style("font-weight", (d) => (d[PROMINENCE] === pMax && pMax > pMin ? 600 : 400))
  .style("opacity", (d) => opacity(d[PROMINENCE]))
  .attr("fill", (d) => color(d[PARADIGM]))
  .text((d) => d[LABEL]);

// --- Legend (category color key, horizontally centered via getBBox) --------
const legend = svg.append("g").attr("class", "legend");
const items = legend.selectAll("g.item").data(groups).join("g").attr("class", "item");

items.append("circle").attr("r", 7).attr("fill", (d) => color(d));
items
  .append("text")
  .attr("x", 16)
  .attr("y", 5)
  .style("font-size", "15px")
  .attr("fill", t.inkSoft)
  .text((d) => d);

const gaps = [];
items.each(function () {
  gaps.push(this.getBBox().width + 36);
});
const totalWidth = d3.sum(gaps) - 36;
let cursor = (width - totalWidth) / 2;
items.each(function (d, i) {
  d3.select(this).attr("transform", `translate(${cursor},78)`);
  cursor += gaps[i];
});

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("scatter-text · javascript · d3 · anyplot.ai");

// --- Minimal dimension labels (this is an embedding plot: axes are latent
// components, not measured units, so ticks would be misleading — just orient
// the viewer with the two axis names) ---------------------------------------
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .style("letter-spacing", "0.04em")
  .text(X);

svg
  .append("text")
  .attr("transform", `translate(${22},${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .style("letter-spacing", "0.04em")
  .text(Y);
