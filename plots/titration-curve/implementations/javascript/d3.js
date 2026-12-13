// anyplot.ai
// titration-curve: Acid-Base Titration Curve
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-24
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 125, bottom: 85, left: 85 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const PH_MAX = 14; // the full pH scale the spec asks for

// Columns: set these to your data's column names
const VOLUME = "Volume of NaOH added (mL)"; // role: volume_ml
const PH = "pH"; // role: ph

// Data: 25 mL of 0.1 M HCl titrated with 0.1 M NaOH (strong acid / strong base), 0.0 to 50.0 mL
const data = Array.from({ length: 501 }, (_, i) => {
  const v = i * 0.1;
  const mHCl = 0.0025, mNaOH = 0.1 * v * 0.001, totalVol = (25 + v) * 0.001;
  const excess = mNaOH - mHCl;
  const ph = Math.abs(excess) < 1e-12 ? 7.0 : excess < 0 ? -Math.log10(-excess / totalVol) : 14 + Math.log10(excess / totalVol);
  return { [VOLUME]: v, [PH]: ph };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[VOLUME] != null && d[PH] != null);

// Central-difference numerical derivative dpH/dV (floor at 0 to suppress float noise at edges)
const derivData = rows.slice(1, -1).map((_, i) => ({
  v: rows[i + 1][VOLUME],
  dphdv: Math.max(0, (rows[i + 2][PH] - rows[i][PH]) / (rows[i + 2][VOLUME] - rows[i][VOLUME])),
}));

// Equivalence point: the maximum of the derivative
const eqVol = derivData.reduce((best, d) => (d.dphdv > best.dphdv ? d : best), derivData[0]).v;
const eqPh = rows.find((d) => d[VOLUME] === eqVol)[PH];

// SVG
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const [xMin, xMax] = d3.extent(rows, (d) => d[VOLUME]);
const xSc = d3.scaleLinear().domain([xMin, xMax]).range([0, iw]);
const ySc = d3.scaleLinear().domain([0, PH_MAX]).range([ih, 0]);
const maxD = d3.max(derivData, (d) => d.dphdv);
const dSc = d3.scaleLinear().domain([0, Math.ceil(maxD * 1.2)]).range([ih, 0]);

// Gridlines (pH axis)
g.selectAll(".ygrid")
  .data(ySc.ticks(7))
  .join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (d) => ySc(d)).attr("y2", (d) => ySc(d))
  .attr("stroke", t.grid).attr("stroke-width", 1);

// pH 7 reference line
g.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", ySc(7)).attr("y2", ySc(7))
  .attr("stroke", t.inkSoft).attr("stroke-width", 1)
  .attr("stroke-dasharray", "4,4").attr("opacity", 0.4);

// Steep transition zone highlight (equivalence region)
const shadeX = xSc(eqVol - 2), shadeW = xSc(eqVol + 2) - xSc(eqVol - 2);
g.append("rect")
  .attr("x", shadeX).attr("y", 0)
  .attr("width", shadeW).attr("height", ih)
  .attr("fill", t.palette[0]).attr("opacity", 0.07);
g.append("text")
  .attr("x", xSc(eqVol) + 10).attr("y", 20)
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft).style("font-size", "13px").attr("opacity", 0.8)
  .text("Steep transition zone");

// Derivative curve (dpH/dV) on secondary right axis
g.append("path")
  .datum(derivData)
  .attr("d", d3.line().x((d) => xSc(d.v)).y((d) => dSc(d.dphdv)).curve(d3.curveCatmullRom.alpha(0.5)))
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 2.5)
  .attr("stroke-dasharray", "8,4")
  .attr("stroke-linecap", "round");

// Titration curve (pH)
g.append("path")
  .datum(rows)
  .attr("d", d3.line().x((d) => xSc(d[VOLUME])).y((d) => ySc(d[PH])).curve(d3.curveMonotoneX))
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3.5)
  .attr("stroke-linecap", "round")
  .attr("stroke-linejoin", "round");

// Equivalence point: vertical dashed line
g.append("line")
  .attr("x1", xSc(eqVol)).attr("x2", xSc(eqVol))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.ink).attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "10,5").attr("opacity", 0.55);

// Equivalence point marker dot
g.append("circle")
  .attr("cx", xSc(eqVol)).attr("cy", ySc(eqPh))
  .attr("r", 7).attr("fill", t.palette[0])
  .attr("stroke", t.pageBg).attr("stroke-width", 2.5);

// Equivalence point annotation
const eqX = xSc(eqVol) + 14;
const eqY = ySc(eqPh) - 14;
g.append("rect")
  .attr("x", eqX - 5).attr("y", eqY - 17)
  .attr("width", 165).attr("height", 44)
  .attr("fill", t.elevatedBg).attr("rx", 5).attr("opacity", 0.93);
g.append("text")
  .attr("x", eqX + 2).attr("y", eqY).attr("fill", t.ink)
  .style("font-size", "13px").style("font-weight", "600")
  .text("Equivalence point");
g.append("text")
  .attr("x", eqX + 2).attr("y", eqY + 19).attr("fill", t.inkSoft)
  .style("font-size", "12px")
  .text(`V = ${eqVol.toFixed(1)} mL,  pH = ${eqPh.toFixed(1)}`);

// X axis
const xAx = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(xSc).ticks(10).tickSize(6));
xAx.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAx.selectAll("line").attr("stroke", t.inkSoft);
xAx.select(".domain").attr("stroke", "none");

// Left y-axis (pH)
const yAxL = g.append("g").call(d3.axisLeft(ySc).ticks(7).tickSize(6));
yAxL.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxL.selectAll("line").attr("stroke", t.inkSoft);
yAxL.select(".domain").attr("stroke", "none");

// Right y-axis (dpH/dV), styled in the derivative color
const yAxR = g.append("g")
  .attr("transform", `translate(${iw},0)`)
  .call(d3.axisRight(dSc).ticks(5).tickSize(6));
yAxR.selectAll("text").attr("fill", t.palette[1]).style("font-size", "13px");
yAxR.selectAll("line").attr("stroke", t.palette[1]).attr("opacity", 0.6);
yAxR.select(".domain").attr("stroke", t.palette[1]).attr("opacity", 0.6);

// Axis labels
svg.append("text")
  .attr("x", margin.left + iw / 2).attr("y", height - 16)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px")
  .text(VOLUME);

svg.append("text")
  .attr("transform", `translate(22,${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px")
  .text(PH);

svg.append("text")
  .attr("transform", `translate(${width - 20},${margin.top + ih / 2}) rotate(90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.palette[1]).style("font-size", "14px")
  .text(`d${PH}/dV (pH per mL)`);

// Legend
const lx = 30, ly = 20;
g.append("line")
  .attr("x1", lx).attr("x2", lx + 30).attr("y1", ly + 8).attr("y2", ly + 8)
  .attr("stroke", t.palette[0]).attr("stroke-width", 3.5);
g.append("text")
  .attr("x", lx + 38).attr("y", ly + 13).attr("fill", t.inkSoft).style("font-size", "13px")
  .text(`Titration curve (${PH})`);

g.append("line")
  .attr("x1", lx).attr("x2", lx + 30).attr("y1", ly + 34).attr("y2", ly + 34)
  .attr("stroke", t.palette[1]).attr("stroke-width", 2.5).attr("stroke-dasharray", "8,4");
g.append("text")
  .attr("x", lx + 38).attr("y", ly + 39).attr("fill", t.inkSoft).style("font-size", "13px")
  .text(`Derivative (d${PH}/dV)`);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 50).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("titration-curve · javascript · d3 · anyplot.ai");
