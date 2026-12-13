// anyplot.ai
// timeline-basic: Event Timeline
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { left: 70, right: 70 };
const centerY = height / 2;
const iw = width - margin.left - margin.right;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const EVENT = "Event"; // role: event
const CATEGORY = "Category"; // role: category

// Data: product roadmap milestones (replace with your own records, one object per row)
const data = [
  { [DATE]: "2025-01-15", [EVENT]: "Platform Beta Launch", [CATEGORY]: "Platform" },
  { [DATE]: "2025-02-03", [EVENT]: "Design System v1", [CATEGORY]: "Platform" },
  { [DATE]: "2025-02-20", [EVENT]: "Mobile App v1.0", [CATEGORY]: "Mobile" },
  { [DATE]: "2025-03-10", [EVENT]: "Analytics Dashboard", [CATEGORY]: "Analytics" },
  { [DATE]: "2025-04-05", [EVENT]: "SOC 2 Certification", [CATEGORY]: "Security" },
  { [DATE]: "2025-05-18", [EVENT]: "API v2 Release", [CATEGORY]: "Platform" },
  { [DATE]: "2025-06-02", [EVENT]: "Webhook Support", [CATEGORY]: "Platform" },
  { [DATE]: "2025-06-30", [EVENT]: "Offline Mode", [CATEGORY]: "Mobile" },
  { [DATE]: "2025-08-12", [EVENT]: "Predictive Insights", [CATEGORY]: "Analytics" },
  { [DATE]: "2025-08-28", [EVENT]: "Custom Reports", [CATEGORY]: "Analytics" },
  { [DATE]: "2025-09-22", [EVENT]: "SSO Integration", [CATEGORY]: "Security" },
  { [DATE]: "2025-10-30", [EVENT]: "Platform GA Release", [CATEGORY]: "Platform" },
  { [DATE]: "2025-11-05", [EVENT]: "Cross-Platform Sync", [CATEGORY]: "Mobile" },
  { [DATE]: "2025-12-15", [EVENT]: "Zero-Trust Rollout", [CATEGORY]: "Security" },
];

// Plot: reads only data and the constants above
const events = data
  .filter((d) => d[DATE] != null)
  .map((d) => ({ ...d, date: new Date(d[DATE]) }));
const categories = [...new Set(events.map((d) => d[CATEGORY]))];
const color = d3.scaleOrdinal().domain(categories).range(t.palette);
const formatDate = d3.utcFormat("%b %Y");

// Scale
const [minDate, maxDate] = d3.extent(events, (d) => d.date);
const pad = (maxDate - minDate) * 0.08;
const x = d3
  .scaleUtc()
  .domain([new Date(+minDate - pad), new Date(+maxDate + pad)])
  .range([0, iw]);

// SVG mount
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},0)`);

// Timeline spine + month ticks
g.append("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", centerY)
  .attr("y2", centerY)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2);

g.selectAll(".month-tick")
  .data(x.ticks(d3.utcMonth.every(1)))
  .join("line")
  .attr("class", "month-tick")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", centerY - 6)
  .attr("y2", centerY + 6)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Layout: alternating sides; the stem length cycles through 3 fixed tiers per
// side, so neighbors on the same side never share a vertical level.
const baseStem = 130;
const tierStep = 60;
const tierCount = 3;
const sideIndex = { above: 0, below: 0 };

const laidOut = events.map((d, i) => {
  const side = i % 2 === 0 ? "above" : "below";
  const tier = sideIndex[side] % tierCount;
  sideIndex[side] += 1;
  return { ...d, cx: x(d.date), side, stemLen: baseStem + tier * tierStep };
});

// Event markers, stems and labels
const marker = d3.symbol().type(d3.symbolCircle).size(160);

const eventGroups = g
  .selectAll(".event")
  .data(laidOut)
  .join("g")
  .attr("class", "event");

eventGroups.each(function (d) {
  const eg = d3.select(this);
  const above = d.side === "above";
  const c = color(d[CATEGORY]);
  const tipY = above ? centerY - d.stemLen : centerY + d.stemLen;
  const nameY = above ? tipY - 18 : tipY + 22;
  const dateY = above ? nameY - 22 : nameY + 22;

  eg.append("line")
    .attr("x1", d.cx)
    .attr("x2", d.cx)
    .attr("y1", centerY)
    .attr("y2", tipY)
    .attr("stroke", c)
    .attr("stroke-width", 2);

  eg.append("path")
    .attr("d", marker())
    .attr("transform", `translate(${d.cx},${centerY})`)
    .attr("fill", c)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 2);

  eg.append("text")
    .attr("x", d.cx)
    .attr("y", nameY)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .style("font-weight", "600")
    .text(d[EVENT]);

  eg.append("text")
    .attr("x", d.cx)
    .attr("y", dateY)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "13px")
    .text(formatDate(d.date));
});

// Legend
const legendItemWidth = 200;
const legend = svg
  .append("g")
  .attr(
    "transform",
    `translate(${width / 2 - (categories.length * legendItemWidth) / 2}, ${height - 46})`,
  );

const legendItems = legend
  .selectAll(".legend-item")
  .data(categories)
  .join("g")
  .attr("class", "legend-item")
  .attr("transform", (_, i) => `translate(${i * legendItemWidth}, 0)`);

legendItems
  .append("circle")
  .attr("cx", 8)
  .attr("cy", 0)
  .attr("r", 8)
  .attr("fill", (d) => color(d));

legendItems
  .append("text")
  .attr("x", 24)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("Product Roadmap · timeline-basic · javascript · d3 · anyplot.ai");
