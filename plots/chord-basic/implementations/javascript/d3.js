// anyplot.ai
// chord-basic: Basic Chord Diagram
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SOURCE = "Sending department"; // role: source
const TARGET = "Receiving department"; // role: target
const VALUE = "Messages (thousands)"; // role: value

// Data: weekly cross-team messages between six departments, one row per
// directed flow (from SOURCE to TARGET)
const data = [
  { [SOURCE]: "Engineering", [TARGET]: "Product", [VALUE]: 18 },
  { [SOURCE]: "Engineering", [TARGET]: "Design", [VALUE]: 9 },
  { [SOURCE]: "Engineering", [TARGET]: "Sales", [VALUE]: 3 },
  { [SOURCE]: "Engineering", [TARGET]: "Marketing", [VALUE]: 2 },
  { [SOURCE]: "Engineering", [TARGET]: "Support", [VALUE]: 12 },
  { [SOURCE]: "Product", [TARGET]: "Engineering", [VALUE]: 16 },
  { [SOURCE]: "Product", [TARGET]: "Design", [VALUE]: 14 },
  { [SOURCE]: "Product", [TARGET]: "Sales", [VALUE]: 7 },
  { [SOURCE]: "Product", [TARGET]: "Marketing", [VALUE]: 6 },
  { [SOURCE]: "Product", [TARGET]: "Support", [VALUE]: 8 },
  { [SOURCE]: "Design", [TARGET]: "Engineering", [VALUE]: 8 },
  { [SOURCE]: "Design", [TARGET]: "Product", [VALUE]: 13 },
  { [SOURCE]: "Design", [TARGET]: "Sales", [VALUE]: 2 },
  { [SOURCE]: "Design", [TARGET]: "Marketing", [VALUE]: 9 },
  { [SOURCE]: "Design", [TARGET]: "Support", [VALUE]: 4 },
  { [SOURCE]: "Sales", [TARGET]: "Engineering", [VALUE]: 4 },
  { [SOURCE]: "Sales", [TARGET]: "Product", [VALUE]: 8 },
  { [SOURCE]: "Sales", [TARGET]: "Design", [VALUE]: 3 },
  { [SOURCE]: "Sales", [TARGET]: "Marketing", [VALUE]: 15 },
  { [SOURCE]: "Sales", [TARGET]: "Support", [VALUE]: 11 },
  { [SOURCE]: "Marketing", [TARGET]: "Engineering", [VALUE]: 3 },
  { [SOURCE]: "Marketing", [TARGET]: "Product", [VALUE]: 7 },
  { [SOURCE]: "Marketing", [TARGET]: "Design", [VALUE]: 10 },
  { [SOURCE]: "Marketing", [TARGET]: "Sales", [VALUE]: 14 },
  { [SOURCE]: "Marketing", [TARGET]: "Support", [VALUE]: 5 },
  { [SOURCE]: "Support", [TARGET]: "Engineering", [VALUE]: 11 },
  { [SOURCE]: "Support", [TARGET]: "Product", [VALUE]: 9 },
  { [SOURCE]: "Support", [TARGET]: "Design", [VALUE]: 5 },
  { [SOURCE]: "Support", [TARGET]: "Sales", [VALUE]: 10 },
  { [SOURCE]: "Support", [TARGET]: "Marketing", [VALUE]: 4 },
];

// Plot: reads only data and the constants above
const departments = Array.from(
  new Set([...data.map((d) => d[SOURCE]), ...data.map((d) => d[TARGET])]),
);
const index = new Map(departments.map((name, i) => [name, i]));
const matrix = departments.map(() => departments.map(() => 0));
for (const d of data) {
  if (d[VALUE] != null) matrix[index.get(d[SOURCE])][index.get(d[TARGET])] += d[VALUE];
}

// --- Geometry ---------------------------------------------------------------
const cx = width / 2;
const cy = height / 2 + 14; // nudge down to clear the title
const outerRadius = Math.min(width, height) * 0.5 - 165;
const innerRadius = outerRadius - 24;

// --- Imprint categorical colour per department (first = brand green) --------
const color = d3
  .scaleOrdinal()
  .domain(d3.range(departments.length))
  .range(t.palette);

// --- Chord layout -----------------------------------------------------------
const chord = d3
  .chord()
  .padAngle(0.04)
  .sortSubgroups(d3.descending)
  .sortChords(d3.descending);

const chords = chord(matrix);

const arc = d3.arc().innerRadius(innerRadius).outerRadius(outerRadius);
const ribbon = d3.ribbon().radius(innerRadius - 1);
const fmt = d3.format(",.0f");

// --- SVG mount --------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// --- Ribbons (flows), coloured by source department -------------------------
g.append("g")
  .attr("fill-opacity", 0.72)
  .selectAll("path")
  .data(chords)
  .join("path")
  .attr("d", ribbon)
  .attr("fill", (d) => color(d.source.index))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 0.75)
  .append("title")
  .text(
    (d) =>
      `${departments[d.source.index]} → ${departments[d.target.index]}: ${fmt(
        d.source.value,
      )}k\n${departments[d.target.index]} → ${departments[d.source.index]}: ${fmt(
        d.target.value,
      )}k`,
  );

// --- Outer arcs (departments) ----------------------------------------------
const group = g
  .append("g")
  .selectAll("g")
  .data(chords.groups)
  .join("g");

group
  .append("path")
  .attr("d", arc)
  .attr("fill", (d) => color(d.index))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .append("title")
  .text(
    (d) => `${departments[d.index]}: ${fmt(d.value)}k messages total`,
  );

// --- Department labels, rotated tangent to the arc --------------------------
group
  .append("text")
  .each((d) => {
    d.angle = (d.startAngle + d.endAngle) / 2;
  })
  .attr("dy", "0.35em")
  .attr("transform", (d) => {
    const rot = (d.angle * 180) / Math.PI - 90;
    const flip = d.angle > Math.PI ? "rotate(180)" : "";
    return `rotate(${rot}) translate(${outerRadius + 16},0) ${flip}`;
  })
  .attr("text-anchor", (d) => (d.angle > Math.PI ? "end" : "start"))
  .attr("fill", t.ink)
  .style("font-size", "19px")
  .style("font-weight", "600")
  .text((d) => departments[d.index]);

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "30px")
  .style("font-weight", "600")
  .text("Inter-Team Messages · chord-basic · javascript · d3 · anyplot.ai");

// --- Subtitle ---------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 88)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "17px")
  .text("Weekly message volume between departments (thousands)");
