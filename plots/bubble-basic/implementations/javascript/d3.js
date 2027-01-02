// anyplot.ai
// bubble-basic: Basic Bubble Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 60, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const FUNDING = "Funding Raised ($M)"; // role: x
const GROWTH = "Revenue Growth Rate (%)"; // role: y
const TEAM = "Team Size (employees)"; // role: size

// Data: replace this block with your own records, one object per row
// Startup funding rounds: funding raised vs. revenue growth rate, bubble size
// encodes team size — growth slows as rounds grow, team size varies independently.
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  return Array.from({ length: 120 }, () => {
    const funding = 2 + rand() * 148;
    const growth = 55 - funding * 0.25 + (rand() - 0.5) * 45;
    const team = 10 + Math.pow(rand(), 1.3) * 90;
    return {
      [FUNDING]: Math.round(funding * 10) / 10,
      [GROWTH]: Math.round(growth * 10) / 10,
      [TEAM]: Math.round(team),
    };
  });
})();

// Plot: reads only data and the constants above
// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---------------------------------------------------------------
const x = d3.scaleLinear().domain([0, d3.max(data, (d) => d[FUNDING])]).nice().range([0, iw]);
const y = d3.scaleLinear().domain(d3.extent(data, (d) => d[GROWTH])).nice().range([ih, 0]);
const teamMax = d3.max(data, (d) => d[TEAM]);
// Area is proportional to team size counted from zero: the domain starts at 0
// and the range starts at a radius of 0, so doubling the team doubles the area.
const r = d3.scaleSqrt().domain([0, teamMax]).range([0, 24]);
const OUTLINE = 1.5;

// --- Gridlines --------------------------------------------------------------
const gridX = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickSize(-ih).tickFormat(""));
const gridY = g.append("g").call(d3.axisLeft(y).tickSize(-iw).tickFormat(""));
for (const grid of [gridX, gridY]) {
  grid.select(".domain").remove();
  grid.selectAll("line").attr("stroke", t.grid).attr("stroke-opacity", 0.5);
}

// --- Axes ---------------------------------------------------------------------
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x));
const yAxis = g.append("g").call(d3.axisLeft(y));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  // Domain lines stay theme-adaptive but softened (opacity, not inkSoft at
  // full strength) so the L-shaped frame reads as a subtle anchor rather
  // than a bold outline, matching the gridlines' restraint.
  ax.select(".domain").attr("stroke", t.inkSoft).attr("stroke-opacity", 0.55);
}

// --- Axis labels --------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(FUNDING);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(GROWTH);

// --- Bubbles --------------------------------------------------------------
// Every bubble sits at its true (funding, growth) coordinate — overlap in the
// densest funding cluster is handled through fill-opacity and a thin
// page-colored outline, not by displacing marks from their data values.
// Larger bubbles are drawn first so smaller ones lie on top of them.
const drawOrder = [...data].sort((a, b) => b[TEAM] - a[TEAM]);
g.selectAll("circle.bubble").data(drawOrder).join("circle")
  .attr("class", "bubble")
  .attr("cx", (d) => x(d[FUNDING]))
  .attr("cy", (d) => y(d[GROWTH]))
  .attr("r", (d) => r(d[TEAM]))
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.58)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", OUTLINE)
  .append("title")
  .text((d) => `${FUNDING}: ${d[FUNDING]}\n${GROWTH}: ${d[GROWTH]}\n${TEAM}: ${d[TEAM]}`);

// --- Size legend ------------------------------------------------------------
const legendValues = [10, 50, 100];
const legendBoxW = 260;
const legendBoxH = 140;
const legend = svg.append("g")
  .attr("transform", `translate(${margin.left + iw - legendBoxW + 10},${margin.top - 20})`);

legend.append("rect")
  .attr("width", legendBoxW)
  .attr("height", legendBoxH)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("rx", 8);

legend.append("text")
  .attr("x", legendBoxW / 2)
  .attr("y", 28)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(TEAM);

// Legend circles echo the real bubble treatment (brand-green tint at the
// same 0.58 fill-opacity as the real marks, with the same background-colored
// cutout stroke) and the same radius rule as the real bubbles, so the
// reference set matches the data in fill, outline and size alike.
const baselineY = 112;
const legendX = [55, 135, 205];
const legendItems = legendValues.map((v, i) => ({ v, x: legendX[i] }));
legend.selectAll("circle").data(legendItems).join("circle")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => baselineY - r(d.v))
  .attr("r", (d) => r(d.v))
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.58)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", OUTLINE);
legend.selectAll("text.value").data(legendItems).join("text")
  .attr("class", "value")
  .attr("x", (d) => d.x)
  .attr("y", baselineY + 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((d) => d.v);

// --- Title ------------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("bubble-basic · javascript · d3 · anyplot.ai");
