// anyplot.ai
// gauge-activity-rings: Activity Rings Progress Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const METRIC = "Metric";  // role: metric
const VALUE = "Value";  // role: value
const GOAL = "Goal";  // role: goal
const UNIT = "Unit";

// Data: daily fitness goals (3-ring canonical layout)
const data = [
  { [METRIC]: "Move",     [VALUE]: 420, [GOAL]: 600, [UNIT]: "kcal" },
  { [METRIC]: "Exercise", [VALUE]: 25,  [GOAL]: 30,  [UNIT]: "min"  },
  { [METRIC]: "Stand",    [VALUE]: 9,   [GOAL]: 12,  [UNIT]: "hr"   },
];

// Plot
const rings = data;
const colors = rings.map((_, i) => t.palette[i % t.palette.length]);

// --- Layout -----------------------------------------------------------------
const cx     = width / 2;
const cy     = Math.round(height * 0.47);
const outerR  = Math.round(width * 0.31);    // 372px outermost ring radius
const n       = rings.length;
// ring spacing shrinks only when many rings would reach the center
const step    = Math.min(Math.round(width * 0.0885), (outerR - width * 0.11) / Math.max(n - 1, 1)); // 106px center-to-center
const strokeW = Math.min(Math.round(width * 0.0625), step * 0.7);  // 75px track width at 1200 CSS px
const radii   = rings.map((_, i) => outerR - i * step);

const START = -Math.PI / 2; // 12 o'clock position

// --- SVG mount --------------------------------------------------------------
const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// SVG arc path for a stroke-based circular arc (supports stroke-linecap: round)
const arcPath = (r, fraction) => {
  const f = Math.min(fraction, 0.9999);
  const angle = f * 2 * Math.PI;
  const x1 = r * Math.cos(START);
  const y1 = r * Math.sin(START);
  const x2 = r * Math.cos(START + angle);
  const y2 = r * Math.sin(START + angle);
  return `M ${x1},${y1} A ${r},${r} 0 ${angle > Math.PI ? 1 : 0},1 ${x2},${y2}`;
};

// --- Draw rings (outer → inner) ---------------------------------------------
rings.forEach((d, i) => {
  const r = radii[i];
  const fraction = d[VALUE] / d[GOAL];
  const color = colors[i];

  // Full-circle background track
  g.append("circle")
    .attr("r", r)
    .attr("fill", "none")
    .attr("stroke", color)
    .attr("stroke-width", strokeW)
    .attr("opacity", 0.18);

  // Progress arc with rounded linecaps (iconic activity-ring look)
  g.append("path")
    .attr("d", arcPath(r, fraction))
    .attr("fill", "none")
    .attr("stroke", color)
    .attr("stroke-width", strokeW)
    .attr("stroke-linecap", "round");
});

// --- Center label: average completion ---------------------------------------
const avgPct  = Math.round(rings.reduce((s, d) => s + d[VALUE] / d[GOAL], 0) / rings.length * 100);
const pctSize = Math.round(width * 0.038);  // 46px
const subSize = Math.round(width * 0.014);  // 17px

g.append("text")
  .attr("text-anchor", "middle")
  .attr("y", Math.round(pctSize * 0.36))
  .attr("fill", t.ink)
  .style("font-size", `${pctSize}px`)
  .style("font-weight", "700")
  .text(`${avgPct}%`);

g.append("text")
  .attr("text-anchor", "middle")
  .attr("y", Math.round(pctSize * 0.36 + subSize + 9))
  .attr("fill", t.inkSoft)
  .style("font-size", `${subSize}px`)
  .text("complete");

// --- Legend below rings -----------------------------------------------------
const legendY  = Math.round(cy + outerR + strokeW / 2 + height * 0.04);
const colW     = Math.round(width / 3);
const nameSize = Math.round(width * 0.017);  // 20px
const valSize  = Math.round(width * 0.013);  // 16px
const dotR     = Math.round(width * 0.008);  // 10px

rings.forEach((d, i) => {
  const lx   = colW * i + colW / 2;
  const pct  = Math.round(d[VALUE] / d[GOAL] * 100);
  const color = colors[i];

  svg.append("circle")
    .attr("cx", lx - Math.round(nameSize * 4.5))
    .attr("cy", legendY)
    .attr("r", dotR)
    .attr("fill", color);

  svg.append("text")
    .attr("x", lx)
    .attr("y", legendY + 5)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", `${nameSize}px`)
    .style("font-weight", "600")
    .text(`${d[METRIC]}  ·  ${pct}%`);

  svg.append("text")
    .attr("x", lx)
    .attr("y", legendY + nameSize + 14)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", `${valSize}px`)
    .text(`${d[VALUE]} / ${d[GOAL]} ${d[UNIT]}`);
});

// --- Title ------------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("gauge-activity-rings · javascript · d3 · anyplot.ai");
