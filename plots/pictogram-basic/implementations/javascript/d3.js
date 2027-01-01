// anyplot.ai
// pictogram-basic: Pictogram Chart (Isotype Visualization)
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const FRUIT = "Fruit";  // role: category
const PRODUCTION = "Annual production (thousands of tonnes)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [FRUIT]: "Apples", [PRODUCTION]: 35 },
  { [FRUIT]: "Oranges", [PRODUCTION]: 22 },
  { [FRUIT]: "Bananas", [PRODUCTION]: 48 },
  { [FRUIT]: "Grapes", [PRODUCTION]: 16 },
  { [FRUIT]: "Strawberries", [PRODUCTION]: 28 },
];

// Plot: reads only data and the constants above
const UNIT = 5; // each icon represents 5,000 tonnes

const margin = { top: 90, right: 70, bottom: 110, left: 190 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

const defs = svg.append("defs");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Layout
const rowH = ih / data.length;
const maxIcons = Math.ceil(d3.max(data, (d) => d[PRODUCTION]) / UNIT);
const labelRoom = 110; // space right of the icon grid for the value labels
const iconSpacing = (iw - labelRoom) / maxIcons;
const iconR = Math.min(rowH * 0.32, iconSpacing * 0.4);

// Row separators (subtle)
for (let i = 1; i < data.length; i++) {
  g.append("line")
    .attr("x1", -margin.left * 0.1).attr("y1", i * rowH)
    .attr("x2", iw).attr("y2", i * rowH)
    .attr("stroke", t.grid).attr("stroke-width", 1);
}

// Draw each category row
data.forEach((d, i) => {
  const fullIcons = Math.floor(d[PRODUCTION] / UNIT);
  const frac = (d[PRODUCTION] % UNIT) / UNIT;
  const color = t.palette[0];
  const nIcons = Math.ceil(d[PRODUCTION] / UNIT);
  const cy = i * rowH + rowH / 2;

  // Category label
  g.append("text")
    .attr("x", -16)
    .attr("y", cy)
    .attr("text-anchor", "end")
    .attr("dominant-baseline", "middle")
    .attr("fill", t.ink)
    .style("font-size", "18px")
    .style("font-weight", "500")
    .text(d[FRUIT]);

  // Draw icons
  for (let j = 0; j < nIcons; j++) {
    const cx = j * iconSpacing + iconR;

    if (j < fullIcons) {
      // Full filled icon
      g.append("circle")
        .attr("cx", cx).attr("cy", cy).attr("r", iconR)
        .attr("fill", color)
        .append("title").text(`${d[FRUIT]}: 1 icon = ${UNIT},000 tonnes (total ${d[PRODUCTION]},000 tonnes)`);
    } else {
      // Partial icon using clipPath (coordinates in the translated group's space)
      const clipId = `clip-${i}-${j}`;
      defs.append("clipPath").attr("id", clipId)
        .append("rect")
        .attr("x", cx - iconR)
        .attr("y", cy - iconR)
        .attr("width", iconR * 2 * frac)
        .attr("height", iconR * 2);

      // Empty circle outline for the partial slot
      g.append("circle")
        .attr("cx", cx).attr("cy", cy).attr("r", iconR)
        .attr("fill", "none")
        .attr("stroke", color).attr("stroke-width", 1.5)
        .attr("opacity", 0.35);

      // Filled portion via clip
      g.append("circle")
        .attr("cx", cx).attr("cy", cy).attr("r", iconR)
        .attr("fill", color)
        .attr("clip-path", `url(#${clipId})`)
        .append("title").text(`${d[FRUIT]}: ${(frac * UNIT * 1000).toLocaleString("en-US")} tonnes in the last icon (total ${d[PRODUCTION]},000 tonnes)`);
    }
  }

  // Value label right beside the row's last icon
  const labelX = (nIcons - 1) * iconSpacing + iconR * 2 + 16;
  g.append("text")
    .attr("x", labelX)
    .attr("y", cy)
    .attr("dominant-baseline", "middle")
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .style("font-weight", "600")
    .text(`${d[PRODUCTION]}k t`);
});

// Legend at bottom
const legendY = ih + 68;
const legendR = iconR * 0.72;

g.append("circle")
  .attr("cx", 0).attr("cy", legendY)
  .attr("r", legendR)
  .attr("fill", t.palette[0]);

g.append("text")
  .attr("x", legendR + 10).attr("y", legendY)
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(`= ${UNIT},000 tonnes`);

// Subtitle
svg.append("text")
  .attr("x", width / 2).attr("y", margin.top - 14)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(`Annual Fruit Production (${PRODUCTION.slice(PRODUCTION.indexOf("(") + 1, -1)})`);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("pictogram-basic · javascript · d3 · anyplot.ai");
