// anyplot.ai
// pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F"; // Imprint muted anchor, for the connector lines
const DARK_INK = "#1A1A17";
const LIGHT_INK = "#F0EFE8";

// Constants
const BAR_COUNT = 4; // how many of the smallest categories move into the bar
const OTHER_LABEL = "Other";

// Columns: set these to your data's column names
const SOURCE = "Funding source"; // role: category
const AMOUNT = "Funding (million EUR)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [SOURCE]: "Research council grants", [AMOUNT]: 18.4 },
  { [SOURCE]: "University core funding", [AMOUNT]: 11.2 },
  { [SOURCE]: "Industry contracts", [AMOUNT]: 7.1 },
  { [SOURCE]: "EU framework grants", [AMOUNT]: 2.6 },
  { [SOURCE]: "Private foundations", [AMOUNT]: 1.9 },
  { [SOURCE]: "Licensing royalties", [AMOUNT]: 1.1 },
  { [SOURCE]: "Alumni donations", [AMOUNT]: 0.7 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[AMOUNT] != null && d[AMOUNT] > 0).sort((a, b) => b[AMOUNT] - a[AMOUNT]);
const total = d3.sum(rows, (d) => d[AMOUNT]);
const share = (v) => `${((100 * v) / total).toFixed(1)}%`;

// The smallest BAR_COUNT rows go to the bar, plus any row tied with the last one moved; the pie keeps at least one
const moveCount = Math.min(BAR_COUNT, rows.length - 1);
const cutValue = moveCount > 0 ? rows[rows.length - moveCount][AMOUNT] : -Infinity;
const pieRows = rows.filter((d) => d[AMOUNT] > cutValue);
const barRows = rows.filter((d) => d[AMOUNT] <= cutValue);
const otherValue = d3.sum(barRows, (d) => d[AMOUNT]);
const otherAngle = (2 * Math.PI * otherValue) / total;

// Pie slices: the merged slice first, centred on the direction to the bar (d3 angle π/2 = right), then clockwise largest first
const slices = [
  ...(barRows.length ? [{ name: OTHER_LABEL, value: otherValue, other: true, color: t.palette[pieRows.length] }] : []),
  ...pieRows.map((d, i) => ({ name: d[SOURCE], value: d[AMOUNT], other: false, color: t.palette[i] })),
];
const startAngle = Math.PI / 2 - otherAngle / 2;
const arcs = d3.pie().sort(null).value((d) => d.value).startAngle(startAngle).endAngle(startAngle + 2 * Math.PI)(slices);

// Label ink: whichever of the two theme inks contrasts more with the fill
const luminance = (c) => {
  const { r, g, b } = d3.rgb(c);
  const lin = (v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
};
const contrast = (a, b) => (Math.max(luminance(a), luminance(b)) + 0.05) / (Math.min(luminance(a), luminance(b)) + 0.05);
const inkOn = (fill) => (contrast(fill, DARK_INK) >= contrast(fill, LIGHT_INK) ? DARK_INK : LIGHT_INK);

// Geometry
const radius = 300;
const cx = 600;
const cy = 500;
const explode = barRows.length ? 22 : 0;
const ox = cx + explode; // the merged slice moves straight right, towards the bar
const barW = 150;
const barH = radius * 2 * 0.9;
const barX = 1050;
const barTop = cy - barH / 2;
const polar = (x0, y0, r, a) => [x0 + r * Math.sin(a), y0 - r * Math.cos(a)];

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Title and subtitle
svg.append("text").attr("x", width / 2).attr("y", 50).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("pie-breakout-bar · javascript · d3 · anyplot.ai");
svg.append("text").attr("x", width / 2).attr("y", 84).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "17px")
  .text(`${SOURCE} of a university research institute · ${d3.format(",.1f")(total)} ${AMOUNT.match(/\((.*)\)/)?.[1] ?? ""} in total`);

// Pie
const arc = d3.arc().innerRadius(0).outerRadius(radius);
const pieG = svg.append("g");
pieG.selectAll("path").data(arcs).join("path")
  .attr("transform", (d) => `translate(${d.data.other ? ox : cx},${cy})`)
  .attr("d", arc)
  .attr("fill", (d) => d.data.color)
  .attr("stroke", t.pageBg).attr("stroke-width", 2.5);

const labelArc = d3.arc().innerRadius(radius * 0.6).outerRadius(radius * 0.6);
const pieLabels = pieG.selectAll("g.label").data(arcs).join("g")
  .attr("transform", (d) => {
    const [lx, ly] = labelArc.centroid(d);
    return `translate(${(d.data.other ? ox : cx) + lx},${cy + ly})`;
  })
  .attr("text-anchor", "middle")
  .attr("fill", (d) => inkOn(d.data.color));
pieLabels.append("text").attr("y", -6).style("font-size", "17px").text((d) => d.data.name);
pieLabels.append("text").attr("y", 18).style("font-size", "20px").style("font-weight", "700")
  .text((d) => share(d.data.value));

// Stacked bar: largest segment on top, heights proportional within the bar's own scale
if (barRows.length) {
  const base = d3.lab(t.palette[pieRows.length]);
  const shade = (i) => (barRows.length === 1 ? base.formatHex()
    : d3.lab(base.l - 16 + (32 * i) / (barRows.length - 1), base.a, base.b).formatHex());
  const y = d3.scaleLinear().domain([0, otherValue]).range([0, barH]);
  const ends = d3.cumsum(barRows, (d) => d[AMOUNT]); // running total at each segment's lower edge
  const stacked = barRows.map((d, i) => ({
    name: d[SOURCE], value: d[AMOUNT], top: barTop + y(ends[i] - d[AMOUNT]), h: y(d[AMOUNT]), fill: shade(i),
  }));
  const barG = svg.append("g");
  barG.selectAll("rect").data(stacked).join("rect")
    .attr("x", barX).attr("y", (d) => d.top).attr("width", barW).attr("height", (d) => d.h)
    .attr("fill", (d) => d.fill).attr("stroke", t.pageBg).attr("stroke-width", 2);

  // Name and share beside each segment at its height; pushed apart only where neighbours would collide, with a leader line back
  const gap = 26;
  const labelY = stacked.map((d) => d.top + d.h / 2);
  for (let i = 1; i < labelY.length; i++) labelY[i] = Math.max(labelY[i], labelY[i - 1] + gap);
  const overflow = labelY[labelY.length - 1] - (barTop + barH);
  if (overflow > 0) for (let i = labelY.length - 1; i >= 0; i--) labelY[i] = Math.min(labelY[i] - overflow, i < labelY.length - 1 ? labelY[i + 1] - gap : Infinity);
  const textX = barX + barW + 40;
  barG.selectAll("path.leader").data(stacked).join("path")
    .attr("d", (d, i) => `M${barX + barW + 4},${d.top + d.h / 2} L${barX + barW + 18},${d.top + d.h / 2} L${textX - 6},${labelY[i]}`)
    .attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 1.2);
  const side = barG.selectAll("text.side").data(stacked).join("text")
    .attr("x", textX).attr("y", (d, i) => labelY[i] + 6).style("font-size", "18px").attr("fill", t.ink);
  side.append("tspan").text((d) => `${d.name}  `);
  side.append("tspan").style("font-weight", "700").text((d) => share(d.value));

  // Connector lines from the merged slice's rim corners to the bar's near-side corners
  const [ux, uy] = polar(ox, cy, radius, startAngle);
  const [lx, ly] = polar(ox, cy, radius, startAngle + otherAngle);
  svg.append("g").selectAll("line").data([[ux, uy, barTop], [lx, ly, barTop + barH]]).join("line")
    .attr("x1", (d) => d[0]).attr("y1", (d) => d[1]).attr("x2", barX).attr("y2", (d) => d[2])
    .attr("stroke", MUTED).attr("stroke-width", 1.6);
}
