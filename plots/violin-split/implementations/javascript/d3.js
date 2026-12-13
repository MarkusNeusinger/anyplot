// anyplot.ai
// violin-split: Split Violin Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const SCORE_MIN = 0; // exam scores are percentages, so the density is reflected at both bounds
const SCORE_MAX = 100;
const GRID = d3.range(SCORE_MIN, SCORE_MAX + 0.001, (SCORE_MAX - SCORE_MIN) / 140);

// Gaussian KDE with Silverman bandwidth, boundary-corrected via the reflection
// method: samples are mirrored across the bounds so the estimate does not taper
// artificially near the edges.
function kde(sample) {
  if (sample.length < 2) return [];
  const bw = 1.06 * d3.deviation(sample) * Math.pow(sample.length, -0.2);
  const gauss = (u) => Math.exp(-0.5 * u * u) / Math.sqrt(2 * Math.PI);
  return GRID.map((x) => {
    let sum = 0;
    for (const v of sample) {
      sum += gauss((x - v) / bw) + gauss((x + v - 2 * SCORE_MIN) / bw) + gauss((x + v - 2 * SCORE_MAX) / bw);
    }
    return { x, density: sum / (sample.length * bw) };
  });
}

// Columns: set these to your data's column names
const COURSE = "Course"; // role: category
const SCORE = "Exam Score (%)"; // role: value
const EXAM = "Exam"; // role: split_group

// Data: replace this block with your own records, one object per row
const data = (() => {
  const records = [];
  // Deterministic LCG + Box-Muller normal sampler
  let state = 42;
  const rng = () => {
    state = (1103515245 * state + 12345) >>> 0;
    return state / 4294967296;
  };
  const randNormal = (mean, std) => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
  };
  const courses = [
    { name: "Algebra", midterm: [68, 12], final: [76, 10] },
    { name: "Biology", midterm: [74, 9], final: [79, 8] },
    { name: "Chemistry", midterm: [63, 14], final: [70, 13] },
    { name: "Physics", midterm: [58, 15], final: [67, 14] },
    { name: "Statistics", midterm: [71, 10], final: [75, 9] },
  ];
  for (const c of courses) {
    for (const [exam, [mean, std]] of [["Midterm", c.midterm], ["Final", c.final]]) {
      for (let i = 0; i < 220; i++) {
        records.push({ [COURSE]: c.name, [EXAM]: exam, [SCORE]: Math.max(0, Math.min(100, randNormal(mean, std))) });
      }
    }
  }
  return records;
})();

// Plot: reads only data and the constants above
const margin = { top: 100, right: 220, bottom: 90, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const rows = data.filter((d) => d[SCORE] != null);
const courseNames = Array.from(new Set(rows.map((d) => d[COURSE])));
const exams = Array.from(new Set(rows.map((d) => d[EXAM]))).slice(0, 2); // first = left half, second = right half
const courses = courseNames.map((name) => ({
  name,
  halves: exams.map((exam, k) => {
    const sample = rows.filter((d) => d[COURSE] === name && d[EXAM] === exam).map((d) => d[SCORE]);
    const sorted = [...sample].sort(d3.ascending);
    return {
      exam,
      sign: k === 0 ? -1 : 1,
      color: t.palette[k],
      kde: kde(sample),
      q1: d3.quantileSorted(sorted, 0.25),
      median: d3.quantileSorted(sorted, 0.5),
      q3: d3.quantileSorted(sorted, 0.75),
    };
  }),
}));
const maxDensity = d3.max(courses, (c) => d3.max(c.halves, (h) => d3.max(h.kde, (d) => d.density)));

// Scales
const x = d3.scaleBand().domain(courseNames).range([0, iw]).padding(0.38);
const y = d3.scaleLinear().domain([SCORE_MIN, SCORE_MAX]).nice().range([ih, 0]);
const halfWidth = (x.bandwidth() / 2) * 0.88;
const widthScale = d3.scaleLinear().domain([0, maxDensity]).range([0, halfWidth]);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Y gridlines (drawn first, below the violins)
g.append("g")
  .selectAll("line")
  .data(y.ticks(6))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll(".tick line").remove();
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Split violin halves: one density area per exam, each on its own side of the center line
const violin = g
  .selectAll(".violin")
  .data(courses)
  .join("g")
  .attr("class", "violin")
  .attr("transform", (d) => `translate(${x(d.name) + x.bandwidth() / 2},0)`);

const half = violin
  .selectAll(".half")
  .data((d) => d.halves.filter((h) => h.kde.length > 0))
  .join("g")
  .attr("class", "half");

half
  .append("path")
  .attr("d", (h) =>
    d3
      .area()
      .curve(d3.curveBasis)
      .y((p) => y(p.x))
      .x0(0)
      .x1((p) => h.sign * widthScale(p.density))(h.kde)
  )
  .attr("fill", (h) => h.color)
  .attr("fill-opacity", 0.85)
  .attr("stroke", (h) => h.color)
  .attr("stroke-width", 1.5);

// Center seam where the two halves meet
violin
  .append("line")
  .attr("x1", 0)
  .attr("x2", 0)
  .attr("y1", d3.min(y.range()))
  .attr("y2", d3.max(y.range()))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// Inner quartile markers per half: IQR ticks at Q1 and Q3, a longer thicker tick at the median
const ticks = (h) => [
  { v: h.q1, len: 0.42, w: 2 },
  { v: h.q3, len: 0.42, w: 2 },
  { v: h.median, len: 0.6, w: 3 },
];
half
  .selectAll(".q")
  .data((h) => ticks(h).map((tk) => ({ ...tk, sign: h.sign })))
  .join("line")
  .attr("x1", 0)
  .attr("x2", (tk) => tk.sign * halfWidth * tk.len)
  .attr("y1", (tk) => y(tk.v))
  .attr("y2", (tk) => y(tk.v))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", (tk) => tk.w);

// Storytelling callout: the course with the largest first-to-second exam median gain
const gains = courses.map((c) => ({ course: c, gain: c.halves[1].median - c.halves[0].median }));
const best = d3.greatest(gains, (d) => d.gain);
if (exams.length === 2 && best && best.gain > 0) {
  const calloutX = x(best.course.name) + x.bandwidth() / 2;
  const calloutTopY = Math.max(20, y(d3.max(best.course.halves, (h) => h.q3)) - 34);
  const callout = g.append("g").attr("class", "callout");
  callout
    .append("line")
    .attr("x1", calloutX)
    .attr("x2", calloutX)
    .attr("y1", calloutTopY + 18)
    .attr("y2", calloutTopY + 32)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5)
    .attr("stroke-dasharray", "2,2");
  callout
    .append("text")
    .attr("x", calloutX)
    .attr("y", calloutTopY)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "14px")
    .style("font-weight", "600")
    .text(`Largest gain: ${best.course.name} +${best.gain.toFixed(1)} pts`);
}

// Legend
const legend = svg.append("g").attr("transform", `translate(${margin.left + iw + 40}, ${margin.top + 10})`);
const legendRows = legend
  .selectAll("g")
  .data(exams)
  .join("g")
  .attr("transform", (d, i) => `translate(0, ${i * 34})`);
legendRows.append("rect").attr("width", 20).attr("height", 20).attr("rx", 3).attr("fill", (d, i) => t.palette[i]);
legendRows
  .append("text")
  .attr("x", 28)
  .attr("y", 15)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text((d) => d);

// Axis labels
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 24)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(COURSE);

svg
  .append("text")
  .attr("transform", `translate(28, ${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(SCORE);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("violin-split · javascript · d3 · anyplot.ai");
