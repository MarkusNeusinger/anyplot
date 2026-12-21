// anyplot.ai
// dendrogram-radial: Radial Dendrogram
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-09-05
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your table's column names
const LANGUAGE = "Language"; // role: labels
const FEATURES = [
  "First release (year)",
  "Typical program size (KLOC)",
  "Compile-time checks (0-10)",
  "Speed (relative to C)",
  "Community (thousand developers)",
  "Terseness (tokens per line)",
]; // role: feature_
const LINEAGE = "Lineage"; // role: clusters

// Data: replace this block with your own table, one row per leaf
// (a language, its measurements and its lineage). The sample is a stylized
// programming-language collection: each language is a point in feature space
// near its sub-family, and each sub-family near its lineage, so the clustering
// below recovers the five lineages.
const data = (() => {
  const families = {
    "Systems & Low-Level": [
      ["C", "C++", "Objective-C", "D", "Cyclone"],
      ["Rust"], ["Ada"], ["Zig"], ["Swift"], ["Go"], ["Nim"], ["Forth"], ["Assembly"],
      ["Pascal"], ["Modula-2"], ["Vala"], ["Odin"], ["Crystal"], ["V"],
    ],
    "Enterprise OOP": [
      ["Java", "Kotlin", "Scala", "Groovy", "Xtend", "Ceylon"],
      ["C#"], ["VB.NET"], ["Eiffel"], ["Smalltalk"], ["Dart"], ["COBOL"], ["Object Pascal"], ["ABAP"], ["PL/I"],
    ],
    Functional: [
      ["Common Lisp", "Scheme", "Racket", "Clojure", "Hy"],
      ["OCaml", "F#", "Haskell", "Elm", "Standard ML", "ReasonML", "PureScript", "Idris"],
      ["Erlang", "Elixir", "Gleam"],
      ["Agda"], ["Lean"], ["Miranda"],
    ],
    "Dynamic Scripting": [
      ["JavaScript", "TypeScript", "CoffeeScript"],
      ["Python"], ["Ruby"], ["PHP"], ["Perl"], ["Lua"], ["Bash"], ["PowerShell"], ["Tcl"], ["Raku"],
      ["AWK"], ["Io"], ["Zsh"], ["Fish"],
    ],
    "Data & Scientific": [
      ["R"], ["Julia"], ["MATLAB"], ["Fortran"], ["SQL"], ["SAS"], ["APL"], ["Mathematica"], ["Octave"],
      ["Stata"], ["J"], ["K"], ["SPSS"], ["GAMS"], ["AMPL"], ["MiniZinc"], ["Prolog"],
    ],
  };
  // Typical value and spread of each feature, in its own unit and with its floor
  const units = [
    { mean: 1995, sd: 15, min: 1957, digits: 0 },
    { mean: 40, sd: 25, min: 1, digits: 0 },
    { mean: 5, sd: 2.5, min: 0, digits: 1 },
    { mean: 0.8, sd: 0.5, min: 0.05, digits: 2 },
    { mean: 300, sd: 250, min: 1, digits: 0 },
    { mean: 7, sd: 3, min: 1, digits: 1 },
  ];
  // Deterministic LCG, so the sample is reproducible without Math.random
  let seed = 42;
  const nextRandom = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const gauss = () => (nextRandom() + nextRandom() + nextRandom() + nextRandom() - 2) * Math.sqrt(3);
  const shift = (base, spread) => base.map((v) => v + gauss() * spread);

  const rows = [];
  for (const [lineage, groups] of Object.entries(families)) {
    const center = shift(units.map(() => 0), 2.2);
    for (const names of groups) {
      const groupCenter = shift(center, 0.9);
      for (const name of names) {
        const z = shift(groupCenter, 0.3);
        const row = { [LANGUAGE]: name, [LINEAGE]: lineage };
        FEATURES.forEach((f, k) => {
          const u = units[k];
          const v = Math.max(u.min, u.mean + u.sd * z[k]);
          row[f] = Number(v.toFixed(u.digits));
        });
        rows.push(row);
      }
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
// --- Hierarchical clustering (average linkage) on standardized features ------
// A leaf with a missing measurement is left out before the linkage.
const leavesData = data.filter((d) => FEATURES.every((f) => d[f] != null));
const zColumns = FEATURES.map((f) => {
  const mean = d3.mean(leavesData, (d) => d[f]);
  const sd = d3.deviation(leavesData, (d) => d[f]) || 1;
  return leavesData.map((d) => (d[f] - mean) / sd);
});
const points = leavesData.map((_, i) => zColumns.map((col) => col[i]));
const dist = points.map((a) => points.map((b) => Math.hypot(...a.map((v, k) => v - b[k]))));

// One slot per live cluster; merging i and j keeps the result in slot i.
const slots = leavesData.map((d, i) => ({ name: d[LANGUAGE], lineage: d[LINEAGE], size: 1, distance: 0, slot: i }));
let live = slots.map((_, i) => i);
while (live.length > 1) {
  let best = { d: Infinity, i: -1, j: -1 };
  for (const i of live) {
    for (const j of live) {
      if (i < j && dist[i][j] < best.d) best = { d: dist[i][j], i, j };
    }
  }
  const { i, j } = best;
  const a = slots[i];
  const b = slots[j];
  for (const k of live) {
    if (k !== i && k !== j) {
      dist[i][k] = dist[k][i] = (a.size * dist[i][k] + b.size * dist[j][k]) / (a.size + b.size);
    }
  }
  slots[i] = {
    children: [a, b],
    lineage: a.lineage === b.lineage ? a.lineage : null,
    size: a.size + b.size,
    distance: best.d,
    slot: i,
  };
  live = live.filter((k) => k !== j);
}
const tree = slots[live[0]];
const maxDistance = tree.distance;
const lineages = [...new Set(leavesData.map((d) => d[LINEAGE]))];
const colorOf = (lineage) => (lineage == null ? t.inkSoft : t.palette[lineages.indexOf(lineage)]);

// --- Layout ------------------------------------------------------------------
const titleSpace = 90;
const cx = width / 2;
const outerRadius = Math.min(width, height - titleSpace) / 2 - 160;

const root = d3.hierarchy(tree);
d3.cluster().size([2 * Math.PI, outerRadius])(root);
// Radius is the merge distance: the root at the center, leaves at distance 0 on the rim.
root.each((d) => {
  d.r = outerRadius * (1 - d.data.distance / maxDistance);
});

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
// The vertical translate is resolved after the content (including label
// extents) is drawn, so the visual bounding box — not just the layout
// radius — is centered in the space below the title.
const g = svg.append("g");

// --- Branches, colored by the lineage all their leaves share -------------------
g.append("g")
  .attr("fill", "none")
  .selectAll("path")
  .data(root.links())
  .join("path")
  .attr(
    "d",
    d3
      .linkRadial()
      .angle((d) => d.x)
      .radius((d) => d.r),
  )
  .attr("stroke", (d) => colorOf(d.target.data.lineage))
  .attr("stroke-width", (d) => (d.target.children ? 2.2 : 1.6))
  .attr("stroke-opacity", 0.85);

// --- Internal merge points ----------------------------------------------------
g.append("g")
  .selectAll("circle")
  .data(root.descendants().filter((d) => d.children))
  .join("circle")
  .attr("transform", (d) => `rotate(${(d.x * 180) / Math.PI - 90}) translate(${d.r},0)`)
  .attr("r", (d) => (d.depth === 0 ? 0 : 3))
  .attr("fill", t.pageBg)
  .attr("stroke", (d) => colorOf(d.data.lineage))
  .attr("stroke-width", 1.6);

// --- Leaf tips -----------------------------------------------------------------
g.append("g")
  .selectAll("circle")
  .data(root.leaves())
  .join("circle")
  .attr("transform", (d) => `rotate(${(d.x * 180) / Math.PI - 90}) translate(${d.r},0)`)
  .attr("r", 4)
  .attr("fill", (d) => colorOf(d.data.lineage));

// --- Leaf labels -----------------------------------------------------------------
g.append("g")
  .selectAll("text")
  .data(root.leaves())
  .join("text")
  .attr(
    "transform",
    (d) =>
      `rotate(${(d.x * 180) / Math.PI - 90}) translate(${d.r + 10},0) ${d.x >= Math.PI ? "rotate(180)" : ""}`,
  )
  .attr("text-anchor", (d) => (d.x < Math.PI ? "start" : "end"))
  .attr("dy", "0.32em")
  .attr("fill", (d) => colorOf(d.data.lineage))
  .style("font-size", "15px")
  .style("font-family", "sans-serif")
  .text((d) => d.data.name);

// Balance the visual bounding box (branches + markers + label extents)
// within the drawable band below the title, instead of only centering the
// bare layout radius.
const bbox = g.node().getBBox();
const cy = (height + titleSpace) / 2 - bbox.y - bbox.height / 2;
g.attr("transform", `translate(${cx},${cy})`);

// --- Legend --------------------------------------------------------------------
const legend = svg.append("g").attr("transform", `translate(40, ${titleSpace + 10})`);
legend
  .selectAll("g")
  .data(lineages)
  .join("g")
  .attr("transform", (_, i) => `translate(0, ${i * 30})`)
  .call((sel) => {
    sel
      .append("rect")
      .attr("width", 15)
      .attr("height", 15)
      .attr("y", -12)
      .attr("fill", (d) => colorOf(d));
    sel
      .append("text")
      .attr("x", 22)
      .attr("fill", t.inkSoft)
      .style("font-size", "16px")
      .style("font-family", "sans-serif")
      .text((d) => d);
  });

// --- Title -----------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .style("font-family", "sans-serif")
  .text("dendrogram-radial · javascript · d3 · anyplot.ai");
