// anyplot.ai
// line-timeseries: Time Series Line Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 60, bottom: 70, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const DATE = "Date";  // role: date
const CLOSE = "Closing Price (USD)";  // role: value

// Data: replace this block with your own records, one object per row
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}
const random = lcg(42);
let price = 148;
// Trading days only: weekends are skipped, so the date axis shows uneven spacing.
const data = Array.from({ length: 366 }, (_, i) => new Date(Date.UTC(2024, 0, 1 + i)))
  .filter((day) => day.getUTCDay() % 6 !== 0)
  .map((day) => {
    price = Math.max(price + (random() - 0.485) * 3.4, 20);
    return {
      [DATE]: day.toISOString().slice(0, 10),
      [CLOSE]: Math.round(price * 100) / 100,
    };
  });

// Plot: reads only data and the constants above
const series = data.filter((d) => d[DATE] != null && d[CLOSE] != null).map((d) => ({ date: new Date(d[DATE]), close: d[CLOSE] }));

// --- Scales -------------------------------------------------------------
const x = d3.scaleUtc().domain(d3.extent(series, (d) => d.date)).range([0, iw]);
const y = d3.scaleLinear().domain(d3.extent(series, (d) => d.close)).nice().range([ih, 0]);

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Grid (drawn first, behind the line) ------------------------------------
const gridY = g.append("g").call(d3.axisLeft(y).tickSize(-iw).tickFormat(""));
gridY.selectAll("line").attr("stroke", t.grid);
gridY.select(".domain").remove();

const gridX = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(10).tickSize(-ih).tickFormat(""));
gridX.selectAll("line").attr("stroke", t.grid);
gridX.select(".domain").remove();

// --- Line: intelligent date axis handles the temporal formatting -----------
const line = d3
  .line()
  .x((d) => x(d.date))
  .y((d) => y(d.close));

g.append("path")
  .datum(series)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3)
  .attr("stroke-linejoin", "round")
  .attr("stroke-linecap", "round")
  .attr("d", line);

// --- Hover: nearest observation, marker and tooltip (interactive page only) -----
const bisectDate = d3.bisector((d) => d.date).center;
const fmtDate = d3.utcFormat("%b %-d, %Y");
const focus = g.append("circle").attr("r", 6).attr("fill", t.palette[0]).attr("stroke", t.ink).attr("stroke-width", 2).style("display", "none");
const tip = d3
  .select("#container")
  .append("div")
  .style("position", "absolute")
  .style("pointer-events", "none")
  .style("display", "none")
  .style("padding", "6px 10px")
  .style("border-radius", "4px")
  .style("font-size", "14px")
  .style("background", t.elevatedBg)
  .style("color", t.ink)
  .style("border", `1px solid ${t.grid}`);
g.append("rect")
  .attr("width", iw)
  .attr("height", ih)
  .attr("fill", "none")
  .style("pointer-events", "all")
  .on("mousemove", (event) => {
    const [mx] = d3.pointer(event);
    const d = series[bisectDate(series, x.invert(mx))];
    focus.style("display", null).attr("cx", x(d.date)).attr("cy", y(d.close));
    tip
      .style("display", null)
      .style("left", `${margin.left + x(d.date) + 14}px`)
      .style("top", `${margin.top + y(d.close) - 40}px`)
      .text(`${fmtDate(d.date)}: $${d.close.toFixed(2)}`);
  })
  .on("mouseleave", () => {
    focus.style("display", "none");
    tip.style("display", "none");
  });

// --- Axes -------------------------------------------------------------------
// d3's default UTC time-scale tick format is already "smart": it switches
// resolution (year / month / day / hour) to match the ticks it selects for
// the current domain, so no custom multi-format function is needed here.
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(10));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.inkSoft);
xAxis.select(".domain").attr("stroke", t.inkSoft);

const yAxis = g.append("g").call(d3.axisLeft(y).tickFormat((d) => `$${d}`));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.selectAll("line").attr("stroke", t.inkSoft);
yAxis.select(".domain").attr("stroke", t.inkSoft);

// --- Y-axis label -------------------------------------------------------
svg
  .append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 30)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(CLOSE);

// --- X-axis label ---------------------------------------------------------
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(DATE);

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 42)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("line-timeseries · javascript · d3 · anyplot.ai");
