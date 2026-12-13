// anyplot.ai
// funnel-basic: Basic Funnel Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const STAGE = "Stage"; // role: stage
const COUNT = "Candidates"; // role: value

// Data: software engineering hiring pipeline, applications through hire
const data = [
  { [STAGE]: "Applications", [COUNT]: 1200 },
  { [STAGE]: "Resume Screened", [COUNT]: 480 },
  { [STAGE]: "Phone Interview", [COUNT]: 210 },
  { [STAGE]: "Onsite Interview", [COUNT]: 95 },
  { [STAGE]: "Offer Extended", [COUNT]: 52 },
  { [STAGE]: "Hired", [COUNT]: 34 },
];

// Plot: funnel on the left, stage labels on the right, centered as one block
const margin = { top: 130, right: 60, bottom: 50, left: 60 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Stages without a value are left out, never drawn as zero
const rows = data.filter((d) => d[COUNT] != null);

const bandGap = 24;
const bandHeight = (ih - bandGap * (rows.length - 1)) / rows.length;

const funnelMaxWidth = iw * 0.46;
const gapToLabel = 70;
const labelBlockWidth = 260;
const contentWidth = funnelMaxWidth + gapToLabel + labelBlockWidth;
const startX = margin.left + (iw - contentWidth) / 2;
const cx = startX + funnelMaxWidth / 2;
const labelX = startX + funnelMaxWidth + gapToLabel;

const first = rows[0][COUNT];
const widthScale = d3.scaleLinear().domain([0, d3.max(rows, (d) => d[COUNT])]).range([0, funnelMaxWidth]);
const color = d3.scaleOrdinal().domain(rows.map((d) => d[STAGE])).range(t.palette);
const fmtCount = d3.format(",");
const fmtPct = d3.format(".0%");

const bands = rows.map((d, i) => {
  const topW = widthScale(d[COUNT]);
  const bottomW = i < rows.length - 1 ? widthScale(rows[i + 1][COUNT]) : topW;
  const y0 = margin.top + i * (bandHeight + bandGap);
  return { stage: d[STAGE], count: d[COUNT], topW, bottomW, y0, y1: y0 + bandHeight };
});

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Funnel segments: one closed trapezoid per stage
const trapezoid = d3.line();
svg
  .selectAll("path.stage")
  .data(bands)
  .join("path")
  .attr("class", "stage")
  .attr(
    "d",
    (b) =>
      trapezoid([
        [cx - b.topW / 2, b.y0],
        [cx + b.topW / 2, b.y0],
        [cx + b.bottomW / 2, b.y1],
        [cx - b.bottomW / 2, b.y1],
      ]) + "Z"
  )
  .attr("fill", (b) => color(b.stage));

// Leader lines + stage labels
const labelGroup = svg.selectAll("g.label").data(bands).join("g").attr("class", "label");

labelGroup.each(function (b) {
  const g = d3.select(this);
  const midY = (b.y0 + b.y1) / 2;
  const edgeX = cx + (b.topW + b.bottomW) / 4;

  g.append("line")
    .attr("x1", edgeX)
    .attr("y1", midY)
    .attr("x2", labelX - 12)
    .attr("y2", midY)
    .attr("stroke", t.grid)
    .attr("stroke-width", 1.5);

  g.append("text")
    .attr("x", labelX)
    .attr("y", midY - 8)
    .style("font-size", "18px")
    .style("font-weight", "600")
    .attr("fill", t.ink)
    .text(b.stage);

  g.append("text")
    .attr("x", labelX)
    .attr("y", midY + 16)
    .style("font-size", "15px")
    .attr("fill", t.inkSoft)
    .text(`${fmtCount(b.count)} · ${fmtPct(b.count / first)}`);
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("funnel-basic · javascript · d3 · anyplot.ai");
