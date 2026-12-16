// anyplot.ai
// bar-permutation-importance: Permutation Feature Importance Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 110, bottom: 100, left: 270 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const FEATURE = "feature"; // role: feature
const MEAN = "mean"; // role: importance_mean
const STD = "std"; // role: importance_std

// Data
// permutation importance for a churn-prediction model
// (mean decrease in ROC-AUC across n_repeats=10 shuffles, with its std dev)
const rows = [
  ["monthly_charges", 0.182, 0.014],
  ["tenure_months", 0.156, 0.012],
  ["contract_type", 0.124, 0.011],
  ["tech_support_calls", 0.089, 0.009],
  ["internet_service_fiber", 0.071, 0.008],
  ["total_charges", 0.058, 0.01],
  ["payment_method_echeck", 0.041, 0.007],
  ["paperless_billing", 0.026, 0.006],
  ["num_dependents", 0.018, 0.005],
  ["multiple_lines", 0.012, 0.005],
  ["streaming_tv", 0.007, 0.004],
  ["senior_citizen", 0.004, 0.004],
  ["phone_service", 0.001, 0.003],
  ["gender", -0.003, 0.003],
];
const data = rows
  .map(([f, m, s]) => ({ [FEATURE]: f, [MEAN]: m, [STD]: s }))
  .sort((a, b) => b[MEAN] - a[MEAN]); // highest importance at top

// Plot
const labelize = (s) =>
  String(s)
    .split("_")
    .map((w) => w[0].toUpperCase() + w.slice(1))
    .join(" ");

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Rows without a mean or std cannot be drawn as a bar with an error bar
const shown = data.filter((d) => d[MEAN] != null && d[STD] != null);

// --- Scales --------------------------------------------------------------------
const y = d3
  .scaleBand()
  .domain(shown.map((d) => d[FEATURE]))
  .range([0, ih])
  .padding(0.3);

const x = d3
  .scaleLinear()
  .domain([d3.min(shown, (d) => d[MEAN] - d[STD]), d3.max(data, (d) => d[MEAN] + d[STD])])
  .nice()
  .range([0, iw]);

const [mMin, mMax] = d3.extent(shown, (d) => d[MEAN]);
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => mMin + p * (mMax - mMin)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// --- Reference line at x = 0 ----------------------------------------------------
g.append("line")
  .attr("x1", x(0))
  .attr("x2", x(0))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "5,4");

// --- Bars ------------------------------------------------------------------------
const bars = g.selectAll(".bar").data(shown).join("g").attr("class", "bar");

bars
  .append("rect")
  .attr("x", (d) => Math.min(x(0), x(d[MEAN])))
  .attr("y", (d) => y(d[FEATURE]))
  .attr("width", (d) => Math.abs(x(d[MEAN]) - x(0)))
  .attr("height", y.bandwidth())
  .attr("fill", (d) => color(d[MEAN]));

// Focal outline around the top feature, offset outside the bar so it reads against the page
const top = shown[0];
g.append("rect")
  .attr("x", Math.min(x(0), x(top[MEAN])) - 5)
  .attr("y", y(top[FEATURE]) - 5)
  .attr("width", Math.abs(x(top[MEAN]) - x(0)) + 10)
  .attr("height", y.bandwidth() + 10)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2);

// --- Error bars (horizontal, showing shuffle variability) -----------------------
const capHalf = Math.min(10, y.bandwidth() * 0.35);
bars.each(function (d) {
  const cy = y(d[FEATURE]) + y.bandwidth() / 2;
  const errG = d3.select(this);
  const lo = d[MEAN] - d[STD];
  const hi = d[MEAN] + d[STD];
  const segs = [
    [lo, hi, cy, cy],
    [lo, lo, cy - capHalf, cy + capHalf],
    [hi, hi, cy - capHalf, cy + capHalf],
  ];
  // page-colored halo under the ink stroke keeps the whisker visible on any bar fill
  for (const [stroke, w] of [[t.pageBg, 6], [t.ink, 2.5]]) {
    for (const [a, b, ya, yb] of segs) {
      errG.append("line").attr("x1", x(a)).attr("x2", x(b)).attr("y1", ya).attr("y2", yb).attr("stroke", stroke).attr("stroke-width", w);
    }
  }
});

// --- Axes --------------------------------------------------------------------
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(6).tickFormat(d3.format(".2f")));
const yAxis = g.append("g").call(d3.axisLeft(y).tickFormat(labelize).tickSize(0));

xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px").attr("dx", "-4px");
yAxis.select(".domain").remove();

// Emphasize the top-ranked feature (the story: which feature matters most)
yAxis
  .selectAll("text")
  .filter((d, i) => i === 0)
  .attr("fill", t.ink)
  .style("font-weight", "700");

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Mean Decrease in ROC-AUC (Permutation Importance)");

// --- Title ---------------------------------------------------------------------
const title = "Customer Churn Model · bar-permutation-importance · javascript · d3 · anyplot.ai";
const titleSize = title.length > 67 ? Math.max(20, Math.round((22 * 67) / title.length)) : 22;
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleSize}px`)
  .style("font-weight", "600")
  .text(title);

// --- Color legend (sequential gradient with value ticks) -----------------------
const legendW = 340;
const legendX = width - margin.right - legendW;
const legendY = 84;
const gradient = svg.append("defs").append("linearGradient").attr("id", "importance-gradient").attr("x1", "0%").attr("x2", "100%");
for (const [p, c] of t.seqMarks) gradient.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);

svg
  .append("text")
  .attr("x", legendX)
  .attr("y", legendY - 10)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Mean importance");

svg.append("rect").attr("x", legendX).attr("y", legendY).attr("width", legendW).attr("height", 14).attr("fill", "url(#importance-gradient)");

const legendScale = d3.scaleLinear().domain([mMin, mMax]).range([0, legendW]);
const legendAxis = svg
  .append("g")
  .attr("transform", `translate(${legendX},${legendY + 14})`)
  .call(d3.axisBottom(legendScale).ticks(5).tickFormat(d3.format(".2f")).tickSize(5));
legendAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
legendAxis.selectAll("line").attr("stroke", t.inkSoft);
legendAxis.select(".domain").remove();
