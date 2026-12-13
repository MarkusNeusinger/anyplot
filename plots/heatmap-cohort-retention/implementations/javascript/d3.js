// anyplot.ai
// heatmap-cohort-retention: Cohort Retention Heatmap
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const COHORT = "Signup cohort";  // role: cohort
const PERIOD = "Months since signup";  // role: period
const RETENTION = "Retention (%)";  // role: retention_rate
const COHORT_SIZE = "Cohort size (users)";  // role: cohort_size

// Data: SaaS product analytics, monthly signup cohorts with monthly retention; replace with your own records, one object per cohort and period
const data = [
  { [COHORT]: "Jan 2024", [PERIOD]: 0, [RETENTION]: 100, [COHORT_SIZE]: 2450 },
  { [COHORT]: "Jan 2024", [PERIOD]: 1, [RETENTION]: 62, [COHORT_SIZE]: 2450 },
  { [COHORT]: "Jan 2024", [PERIOD]: 2, [RETENTION]: 45, [COHORT_SIZE]: 2450 },
  { [COHORT]: "Jan 2024", [PERIOD]: 3, [RETENTION]: 36, [COHORT_SIZE]: 2450 },
  { [COHORT]: "Jan 2024", [PERIOD]: 4, [RETENTION]: 29, [COHORT_SIZE]: 2450 },
  { [COHORT]: "Jan 2024", [PERIOD]: 5, [RETENTION]: 24, [COHORT_SIZE]: 2450 },
  { [COHORT]: "Jan 2024", [PERIOD]: 6, [RETENTION]: 21, [COHORT_SIZE]: 2450 },
  { [COHORT]: "Jan 2024", [PERIOD]: 7, [RETENTION]: 18, [COHORT_SIZE]: 2450 },
  { [COHORT]: "Jan 2024", [PERIOD]: 8, [RETENTION]: 16, [COHORT_SIZE]: 2450 },
  { [COHORT]: "Jan 2024", [PERIOD]: 9, [RETENTION]: 14, [COHORT_SIZE]: 2450 },
  { [COHORT]: "Feb 2024", [PERIOD]: 0, [RETENTION]: 100, [COHORT_SIZE]: 2810 },
  { [COHORT]: "Feb 2024", [PERIOD]: 1, [RETENTION]: 59, [COHORT_SIZE]: 2810 },
  { [COHORT]: "Feb 2024", [PERIOD]: 2, [RETENTION]: 43, [COHORT_SIZE]: 2810 },
  { [COHORT]: "Feb 2024", [PERIOD]: 3, [RETENTION]: 34, [COHORT_SIZE]: 2810 },
  { [COHORT]: "Feb 2024", [PERIOD]: 4, [RETENTION]: 27, [COHORT_SIZE]: 2810 },
  { [COHORT]: "Feb 2024", [PERIOD]: 5, [RETENTION]: 23, [COHORT_SIZE]: 2810 },
  { [COHORT]: "Feb 2024", [PERIOD]: 6, [RETENTION]: 19, [COHORT_SIZE]: 2810 },
  { [COHORT]: "Feb 2024", [PERIOD]: 7, [RETENTION]: 17, [COHORT_SIZE]: 2810 },
  { [COHORT]: "Feb 2024", [PERIOD]: 8, [RETENTION]: 15, [COHORT_SIZE]: 2810 },
  { [COHORT]: "Mar 2024", [PERIOD]: 0, [RETENTION]: 100, [COHORT_SIZE]: 3105 },
  { [COHORT]: "Mar 2024", [PERIOD]: 1, [RETENTION]: 65, [COHORT_SIZE]: 3105 },
  { [COHORT]: "Mar 2024", [PERIOD]: 2, [RETENTION]: 47, [COHORT_SIZE]: 3105 },
  { [COHORT]: "Mar 2024", [PERIOD]: 3, [RETENTION]: 38, [COHORT_SIZE]: 3105 },
  { [COHORT]: "Mar 2024", [PERIOD]: 4, [RETENTION]: 31, [COHORT_SIZE]: 3105 },
  { [COHORT]: "Mar 2024", [PERIOD]: 5, [RETENTION]: 26, [COHORT_SIZE]: 3105 },
  { [COHORT]: "Mar 2024", [PERIOD]: 6, [RETENTION]: 22, [COHORT_SIZE]: 3105 },
  { [COHORT]: "Mar 2024", [PERIOD]: 7, [RETENTION]: 19, [COHORT_SIZE]: 3105 },
  { [COHORT]: "Apr 2024", [PERIOD]: 0, [RETENTION]: 100, [COHORT_SIZE]: 2960 },
  { [COHORT]: "Apr 2024", [PERIOD]: 1, [RETENTION]: 61, [COHORT_SIZE]: 2960 },
  { [COHORT]: "Apr 2024", [PERIOD]: 2, [RETENTION]: 44, [COHORT_SIZE]: 2960 },
  { [COHORT]: "Apr 2024", [PERIOD]: 3, [RETENTION]: 35, [COHORT_SIZE]: 2960 },
  { [COHORT]: "Apr 2024", [PERIOD]: 4, [RETENTION]: 28, [COHORT_SIZE]: 2960 },
  { [COHORT]: "Apr 2024", [PERIOD]: 5, [RETENTION]: 23, [COHORT_SIZE]: 2960 },
  { [COHORT]: "Apr 2024", [PERIOD]: 6, [RETENTION]: 18, [COHORT_SIZE]: 2960 },
  { [COHORT]: "May 2024", [PERIOD]: 0, [RETENTION]: 100, [COHORT_SIZE]: 3290 },
  { [COHORT]: "May 2024", [PERIOD]: 1, [RETENTION]: 67, [COHORT_SIZE]: 3290 },
  { [COHORT]: "May 2024", [PERIOD]: 2, [RETENTION]: 49, [COHORT_SIZE]: 3290 },
  { [COHORT]: "May 2024", [PERIOD]: 3, [RETENTION]: 40, [COHORT_SIZE]: 3290 },
  { [COHORT]: "May 2024", [PERIOD]: 4, [RETENTION]: 33, [COHORT_SIZE]: 3290 },
  { [COHORT]: "May 2024", [PERIOD]: 5, [RETENTION]: 27, [COHORT_SIZE]: 3290 },
  { [COHORT]: "Jun 2024", [PERIOD]: 0, [RETENTION]: 100, [COHORT_SIZE]: 2730 },
  { [COHORT]: "Jun 2024", [PERIOD]: 1, [RETENTION]: 58, [COHORT_SIZE]: 2730 },
  { [COHORT]: "Jun 2024", [PERIOD]: 2, [RETENTION]: 42, [COHORT_SIZE]: 2730 },
  { [COHORT]: "Jun 2024", [PERIOD]: 3, [RETENTION]: 33, [COHORT_SIZE]: 2730 },
  { [COHORT]: "Jun 2024", [PERIOD]: 4, [RETENTION]: 26, [COHORT_SIZE]: 2730 },
  { [COHORT]: "Jul 2024", [PERIOD]: 0, [RETENTION]: 100, [COHORT_SIZE]: 3480 },
  { [COHORT]: "Jul 2024", [PERIOD]: 1, [RETENTION]: 68, [COHORT_SIZE]: 3480 },
  { [COHORT]: "Jul 2024", [PERIOD]: 2, [RETENTION]: 50, [COHORT_SIZE]: 3480 },
  { [COHORT]: "Jul 2024", [PERIOD]: 3, [RETENTION]: 41, [COHORT_SIZE]: 3480 },
  { [COHORT]: "Aug 2024", [PERIOD]: 0, [RETENTION]: 100, [COHORT_SIZE]: 2890 },
  { [COHORT]: "Aug 2024", [PERIOD]: 1, [RETENTION]: 63, [COHORT_SIZE]: 2890 },
  { [COHORT]: "Aug 2024", [PERIOD]: 2, [RETENTION]: 46, [COHORT_SIZE]: 2890 },
  { [COHORT]: "Sep 2024", [PERIOD]: 0, [RETENTION]: 100, [COHORT_SIZE]: 3210 },
  { [COHORT]: "Sep 2024", [PERIOD]: 1, [RETENTION]: 60, [COHORT_SIZE]: 3210 },
  { [COHORT]: "Oct 2024", [PERIOD]: 0, [RETENTION]: 100, [COHORT_SIZE]: 2640 },
];

// Plot: reads only data and the constants above
const periods = Array.from(new Set(data.map((d) => d[PERIOD]))).sort((a, b) => a - b);
const periodIndex = new Map(periods.map((p, i) => [p, i]));
const cohorts = Array.from(d3.group(data, (d) => d[COHORT]), ([name, rows]) => ({
  name,
  size: rows[0][COHORT_SIZE],
  extent: d3.max(rows, (d) => periodIndex.get(d[PERIOD])) + 1,
  week1: rows.find((d) => d[PERIOD] === periods[1] && d[RETENTION] != null),
}));
const maxPeriods = periods.length;
const maxRate = d3.max(data, (d) => d[RETENTION]);
const cells = data.filter((d) => d[RETENTION] != null);
const cohortIndex = new Map(cohorts.map((c, i) => [c.name, i]));

// Layout
const margin = { top: 90, right: 158, bottom: 76, left: 200 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const cellW = iw / maxPeriods;
const cellH = ih / cohorts.length;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Imprint sequential ramp for filled cells (theme stops from the tokens), low retention light, high dark
const colorScale = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => p * maxRate))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// Shade the empty triangle beyond each cohort's last observed week
const emptyFill = window.ANYPLOT_THEME === "dark" ? "rgba(240,239,232,0.06)" : "rgba(26,26,23,0.05)";
g.selectAll(".empty")
  .data(cohorts.filter((c) => c.extent < maxPeriods))
  .join("rect")
  .attr("class", "empty")
  .attr("x", (c) => c.extent * cellW)
  .attr("y", (c) => cohortIndex.get(c.name) * cellH)
  .attr("width", (c) => (maxPeriods - c.extent) * cellW)
  .attr("height", cellH)
  .attr("fill", emptyFill);

// Heatmap cells
const gap = 2;
g.selectAll(".cell")
  .data(cells)
  .join("rect")
  .attr("class", "cell")
  .attr("x", (d) => periodIndex.get(d[PERIOD]) * cellW + gap / 2)
  .attr("y", (d) => cohortIndex.get(d[COHORT]) * cellH + gap / 2)
  .attr("width", cellW - gap)
  .attr("height", cellH - gap)
  .attr("rx", 3)
  .attr("fill", (d) => colorScale(d[RETENTION]));

// Best and worst cohort by week-1 retention, outlined and annotated (needs at least two cohorts with a week 1)
const ranked = cohorts.filter((c) => c.week1);
const highlights =
  ranked.length > 1
    ? [
        { cohort: ranked[d3.maxIndex(ranked, (c) => c.week1[RETENTION])], color: t.palette[0], title: "↑ Best month-1" },
        { cohort: ranked[d3.minIndex(ranked, (c) => c.week1[RETENTION])], color: t.palette[4], title: "↓ Weakest month-1" },
      ]
    : [];
const ROW_INK = (d) => (d3.lab(colorScale(d[RETENTION])).l > 55 ? "#1A1A17" : "#FAF8F1");

g.selectAll(".highlight")
  .data(highlights)
  .join("rect")
  .attr("class", "highlight")
  .attr("x", -2)
  .attr("y", (h) => cohortIndex.get(h.cohort.name) * cellH - 2)
  .attr("width", (h) => h.cohort.extent * cellW + 4)
  .attr("height", cellH + 4)
  .attr("rx", 4)
  .attr("fill", "none")
  .attr("stroke", (h) => h.color)
  .attr("stroke-width", 2)
  .attr("opacity", 0.55);

// Retention % inside each cell, ink chosen from the cell's lightness
g.selectAll(".cell-label")
  .data(cells)
  .join("text")
  .attr("class", "cell-label")
  .attr("x", (d) => periodIndex.get(d[PERIOD]) * cellW + cellW / 2)
  .attr("y", (d) => cohortIndex.get(d[COHORT]) * cellH + cellH / 2)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .attr("fill", ROW_INK)
  .style("font-size", "13px")
  .style("font-weight", "600")
  .text((d) => `${Math.round(d[RETENTION])}%`);

// X axis: Month N labels
g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .selectAll("text")
  .data(periods)
  .join("text")
  .attr("x", (d, i) => i * cellW + cellW / 2)
  .attr("y", 28)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => `Month ${d}`);

// Y axis: cohort labels with cohort size
g.selectAll(".cohort-label")
  .data(cohorts)
  .join("text")
  .attr("class", "cohort-label")
  .attr("x", -12)
  .attr("y", (c, i) => i * cellH + cellH / 2)
  .attr("text-anchor", "end")
  .attr("dominant-baseline", "central")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((c) => `${c.name} (n=${d3.format(",")(c.size)})`);

// Annotations in the empty triangle beside the highlighted rows
const noteX = (h) => h.cohort.extent * cellW + 10;
const noteY = (h) => cohortIndex.get(h.cohort.name) * cellH + cellH / 2;
g.selectAll(".note-title")
  .data(highlights)
  .join("text")
  .attr("class", "note-title")
  .attr("x", noteX)
  .attr("y", (h) => noteY(h) - 8)
  .attr("dominant-baseline", "central")
  .attr("fill", (h) => h.color)
  .style("font-size", "13px")
  .style("font-weight", "700")
  .text((h) => h.title);
g.selectAll(".note-value")
  .data(highlights)
  .join("text")
  .attr("class", "note-value")
  .attr("x", noteX)
  .attr("y", (h) => noteY(h) + 9)
  .attr("dominant-baseline", "central")
  .attr("fill", t.inkSoft)
  .style("font-size", "12px")
  .text((h) => `${Math.round(h.cohort.week1[RETENTION])}% retention`);

// Axis titles
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 16)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(PERIOD);
svg
  .append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 16)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(COHORT);

// Color bar legend
const barW = 16;
const barH = ih * 0.65;
const barX = iw + 52;
const barY = (ih - barH) / 2;

const grad = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "retention-seq")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%");
t.seqFields.forEach(([p, c]) => grad.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c));

g.append("rect")
  .attr("x", barX)
  .attr("y", barY)
  .attr("width", barW)
  .attr("height", barH)
  .attr("rx", 3)
  .attr("fill", "url(#retention-seq)");

const legendScale = d3.scaleLinear().domain([0, maxRate]).range([barY + barH, barY]);
const legendG = g
  .append("g")
  .attr("transform", `translate(${barX + barW},0)`)
  .call(
    d3
      .axisRight(legendScale)
      .ticks(5)
      .tickFormat((v) => `${v}%`)
      .tickSize(5)
  );
legendG.select(".domain").attr("stroke", t.inkSoft);
legendG.selectAll(".tick line").attr("stroke", t.inkSoft);
legendG.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "13px");

g.append("text")
  .attr("x", barX + barW / 2)
  .attr("y", barY - 14)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("Retention");

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("heatmap-cohort-retention · javascript · d3 · anyplot.ai");
