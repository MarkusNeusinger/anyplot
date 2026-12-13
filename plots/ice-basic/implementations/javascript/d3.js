// anyplot.ai
// ice-basic: Individual Conditional Expectation (ICE) Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 96, bottom: 110, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const DOSE = "Drug Dosage (mg)"; // role: feature_value
const EFFECT = "Symptom Reduction (%)"; // role: prediction
const PATIENT = "Patient"; // role: observation_id
const SENSITIVITY = "Sensitivity"; // role: extra
const OBSERVED_DOSE = "Prescribed dose (mg)"; // role: extra

// Data: replace this block with your own records, one object per patient and grid value
// Synthetic Emax dose-response model: a black-box model's predicted symptom
// reduction as the dosage varies, one patient's profile held fixed per curve.
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const grid = d3.range(60).map((i) => (i / 59) * 400);
  return d3.range(90).flatMap((id) => {
    const sensitivity = 0.4 + rand() * 1.2; // response rate
    const maxEffect = 45 + rand() * 40; // ceiling symptom reduction (%)
    const noise = rand() * 5; // per-patient baseline jitter
    const observedDose = 20 + rand() * 360; // this patient's actual dose
    return grid.map((dose) => ({
      [PATIENT]: id,
      [DOSE]: dose,
      [EFFECT]: maxEffect * (1 - Math.exp((-sensitivity * dose) / 130)) + noise,
      [SENSITIVITY]: sensitivity,
      [OBSERVED_DOSE]: observedDose,
    }));
  });
})();

// Plot: reads only data and the constants above
const patients = d3.group(
  data.filter((d) => d[EFFECT] != null),
  (d) => d[PATIENT],
);
const pdpCurve = Array.from(
  d3.rollup(
    data.filter((d) => Number.isFinite(d[DOSE])),
    (rows) => d3.mean(rows, (d) => d[EFFECT]),
    (d) => d[DOSE],
  ),
  ([dose, effect]) => ({ [DOSE]: dose, [EFFECT]: effect }),
).sort((a, b) => a[DOSE] - b[DOSE]);

// --- Scales ------------------------------------------------------------
const x = d3
  .scaleLinear()
  .domain(d3.extent(data, (d) => d[DOSE]))
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain(d3.extent(data, (d) => d[EFFECT]))
  .nice()
  .range([ih, 0]);

// Continuous color encoding: line hue reveals sensitivity as a second
// feature; the stops are the Imprint marks ramp (lines on the page).
const sensitivityExtent = d3.extent(data, (d) => d[SENSITIVITY]);
const seqColor = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => sensitivityExtent[0] + p * (sensitivityExtent[1] - sensitivityExtent[0])))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// --- SVG mount -----------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Y gridlines (line charts use y-axis grid only) ------------------------
g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((axisGroup) => axisGroup.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Axes ------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .ticks(8)
      .tickFormat((d) => `${d}`),
  );
const yAxis = g.append("g").call(
  d3
    .axisLeft(y)
    .ticks(6)
    .tickFormat((d) => `${d}%`),
);
for (const axis of [xAxis, yAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.inkSoft);
  axis.select(".domain").attr("stroke", t.inkSoft);
}

// --- Individual ICE curves — low alpha to reveal density and divergence ----
const lineGen = d3
  .line()
  .defined((d) => Number.isFinite(d[EFFECT]) && Number.isFinite(d[DOSE]))
  .x((d) => x(d[DOSE]))
  .y((d) => y(d[EFFECT]));
g.selectAll(".ice-line")
  .data(Array.from(patients.values()))
  .join("path")
  .attr("class", "ice-line")
  .attr("fill", "none")
  .attr("stroke", (rows) => seqColor(rows[0][SENSITIVITY]))
  .attr("stroke-width", 1.2)
  .attr("stroke-opacity", 0.4)
  .attr("d", (rows) => lineGen(rows));

// --- PDP average overlay — bold, opaque -------------------------------------
g.append("path")
  .datum(pdpCurve)
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 4)
  .attr("d", lineGen);

// --- Rug plot: distribution of observed dosages along the x-axis -----------
g.selectAll(".rug")
  .data(Array.from(patients.values(), (rows) => rows[0][OBSERVED_DOSE]))
  .join("line")
  .attr("class", "rug")
  .attr("x1", (v) => x(v))
  .attr("x2", (v) => x(v))
  .attr("y1", ih)
  .attr("y2", ih - 12)
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.5)
  .attr("stroke-width", 1);

// --- Legend — placed in the empty low-dose/high-effect corner ---------------
const gradientId = "ice-sensitivity-gradient";
svg
  .append("defs")
  .append("linearGradient")
  .attr("id", gradientId)
  .attr("gradientUnits", "userSpaceOnUse")
  .attr("x1", 0)
  .attr("x2", 30)
  .selectAll("stop")
  .data(t.seqMarks)
  .join("stop")
  .attr("offset", ([p]) => `${p * 100}%`)
  .attr("stop-color", ([, c]) => c);

const legend = g.append("g").attr("transform", "translate(16, 14)");
const legendItems = [
  {
    label: `Individual patients, ${SENSITIVITY.toLowerCase()} low ${d3.format(".1f")(sensitivityExtent[0])} → high ${d3.format(".1f")(sensitivityExtent[1])}`,
    color: `url(#${gradientId})`,
    opacity: 0.8,
    width: 3,
  },
  {
    label: "Population average (PDP)",
    color: t.palette[1],
    opacity: 1,
    width: 4,
  },
];
legendItems.forEach((item, i) => {
  const row = legend.append("g").attr("transform", `translate(0, ${i * 32})`);
  row
    .append("line")
    .attr("x1", 0)
    .attr("x2", 30)
    .attr("y1", 0)
    .attr("y2", 0)
    .attr("stroke", item.color)
    .attr("stroke-width", item.width)
    .attr("stroke-opacity", item.opacity);
  row
    .append("text")
    .attr("x", 40)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(item.label);
});

// --- Axis labels -------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(DOSE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -90)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(EFFECT);

// --- Title -------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("ice-basic · javascript · d3 · anyplot.ai");
