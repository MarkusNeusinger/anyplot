// anyplot.ai
// bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const THEME = window.ANYPLOT_THEME;

// Semantic zone colors — conventional fitness-zone hues mapped to Imprint palette
const muted = THEME === "light" ? "#6B6A63" : "#A8A79F";
const zoneColors = [
  muted,      // Z1 Recovery  — grey  (Imprint muted anchor)
  "#4467A3",  // Z2 Endurance — blue  (Imprint pos 3)
  "#009E73",  // Z3 Aerobic   — green (Imprint pos 1 / brand)
  "#BD8233",  // Z4 Threshold — ochre (Imprint pos 4)
  "#AE3030",  // Z5 Maximum   — matte red (Imprint pos 5)
];

// Columns: set these to your data's column names
const ZONE = "Zone";  // role: zone
const NAME = "Zone name";
const MINUTES = "Time (minutes)";  // role: minutes
const HR_RANGE = "Heart rate range";  // role: hr_low

// Data: 60-minute tempo run
const data = [
  { [ZONE]: "Z1", [NAME]: "Recovery",  [MINUTES]: 8,  [HR_RANGE]: "50–60% max HR" },
  { [ZONE]: "Z2", [NAME]: "Endurance", [MINUTES]: 22, [HR_RANGE]: "60–70% max HR" },
  { [ZONE]: "Z3", [NAME]: "Aerobic",   [MINUTES]: 15, [HR_RANGE]: "70–80% max HR" },
  { [ZONE]: "Z4", [NAME]: "Threshold", [MINUTES]: 12, [HR_RANGE]: "80–90% max HR" },
  { [ZONE]: "Z5", [NAME]: "Maximum",   [MINUTES]: 3,  [HR_RANGE]: "90–100% max HR" },
];

// Plot
const margin = { top: 90, right: 60, bottom: 130, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleBand()
  .domain(data.map(d => d[ZONE]))
  .range([0, iw])
  .padding(0.32);

const yMax = Math.ceil(d3.max(data, d => d[MINUTES]) * 1.35 / 5) * 5;
const yTicks = d3.ticks(0, yMax, 6);
const y = d3.scaleLinear()
  .domain([0, yMax])
  .range([ih, 0]);

// Horizontal gridlines (y-axis only)
g.append("g")
  .call(d3.axisLeft(y).tickValues(yTicks.filter(v => v > 0)).tickSize(-iw).tickFormat(""))
  .call(ag => ag.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Y axis with labels
g.append("g")
  .call(
    d3.axisLeft(y)
      .tickValues(yTicks)
      .tickFormat(d => d === 0 ? "" : `${d} min`)
  )
  .call(ag => {
    ag.select(".domain").attr("stroke", t.inkSoft);
    ag.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "14px");
    ag.selectAll(".tick line").remove();
  });

// X axis baseline
g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickSize(0).tickFormat(""))
  .call(ag => ag.select(".domain").attr("stroke", t.inkSoft));

// Bars (a zone without a time value draws no bar)
const timed = data.filter(d => d[MINUTES] != null);
g.selectAll(".bar")
  .data(timed)
  .join("rect")
  .attr("x", d => x(d[ZONE]))
  .attr("y", d => y(d[MINUTES]))
  .attr("width", x.bandwidth())
  .attr("height", d => ih - y(d[MINUTES]))
  .attr("fill", (d, i) => zoneColors[i])
  .attr("rx", 4);

// Duration labels above each bar
g.selectAll(".dur-label")
  .data(timed)
  .join("text")
  .attr("x", d => x(d[ZONE]) + x.bandwidth() / 2)
  .attr("y", d => y(d[MINUTES]) - 12)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .style("font-weight", "700")
  .text(d => {
    const m = Math.floor(d[MINUTES]);
    const s = Math.round((d[MINUTES] - m) * 60);
    return `${m}:${String(s).padStart(2, "0")}`;
  });

// X-axis zone label groups: ID + name + HR range
const xLabels = g.selectAll(".zone-label")
  .data(data)
  .join("g")
  .attr("transform", d => `translate(${x(d[ZONE]) + x.bandwidth() / 2},${ih})`);

xLabels.append("text")
  .attr("y", 30)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .style("font-weight", "700")
  .text(d => d[ZONE]);

xLabels.append("text")
  .attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(d => d[NAME]);

xLabels.append("text")
  .attr("y", 76)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(d => d[HR_RANGE]);

// Y-axis label (rotated)
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(ih / 2))
  .attr("y", -72)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(MINUTES);

// Title
const titleText = "60-min Tempo Run · bar-heart-rate-zones · javascript · d3 · anyplot.ai";
const titleSize = Math.max(16, Math.round(22 * Math.min(1, 67 / titleText.length)));

svg.append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleSize}px`)
  .style("font-weight", "600")
  .text(titleText);
