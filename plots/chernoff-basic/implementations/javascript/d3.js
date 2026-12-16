// anyplot.ai
// chernoff-basic: Chernoff Faces for Multivariate Data
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const COMPANY = "Company";  // role: observation_id
const INDUSTRY = "Industry";  // role: extra
const VARIABLES = [
  "Revenue growth (%)",
  "Profit margin (%)",
  "Liquidity ratio",
  "R&D spend (% of revenue)",
  "Debt ratio",
  "Market share (%)",
  "Customer satisfaction",
  "Operating efficiency",
];  // role: variable_

// Data: replace this block with your own records, one object per row
// Each row: company, industry, then the eight values in the order of VARIABLES
const table = [
  ["Nova Robotics", "Tech", 24, 15, 2.1, 19, 0.28, 9, 86, 78],
  ["PixelForge Software", "Tech", 31, 8, 1.6, 22, 0.35, 6, 79, 71],
  ["CloudSpring Systems", "Tech", 12, 22, 2.8, 14, 0.18, 13, 91, 88],
  ["ByteHarbor Data", "Tech", 6, 5, 1.1, 9, 0.52, 4, 63, 58],
  ["Trailhead Retail", "Retail", 9, 6, 1.4, 3, 0.41, 11, 74, 69],
  ["UrbanCart", "Retail", 15, 9, 1.7, 4, 0.33, 15, 81, 75],
  ["Meadow Market", "Retail", 3, 4, 0.9, 2, 0.61, 7, 58, 52],
  ["Northwind Goods", "Retail", 11, 12, 2.0, 5, 0.24, 19, 84, 80],
  ["Ironclad Manufacturing", "Manufacturing", 7, 14, 1.9, 8, 0.3, 22, 77, 83],
  ["Summit Steel Works", "Manufacturing", 4, 10, 1.5, 6, 0.44, 17, 70, 76],
  ["Cascade Motors", "Manufacturing", 13, 17, 2.3, 11, 0.2, 24, 89, 85],
  ["Anchor Industries", "Manufacturing", 1, 2, 0.8, 3, 0.58, 10, 55, 48],
];
const data = table.map(([company, industry, ...values]) => ({
  [COMPANY]: company,
  [INDUSTRY]: industry,
  ...Object.fromEntries(VARIABLES.map((name, i) => [name, values[i]])),
}));

// Plot: reads only data and the constants above
const industries = Array.from(new Set(data.map((d) => d[INDUSTRY])));
const industryColor = d3.scaleOrdinal().domain(industries).range(t.palette);

// Each variable drives one facial feature; its values are normalized to 0-1
// over the data, then mapped onto that feature's pixel range.
const featureDefs = [
  { feature: "Face width", range: [55, 85] },
  { feature: "Face height", range: [65, 95] },
  { feature: "Eye size", range: [5, 11] },
  { feature: "Eye spacing", range: [16, 30] },
  { feature: "Eyebrow slant", range: [-8, 24] },
  { feature: "Nose length", range: [10, 24] },
  { feature: "Mouth curvature", range: [-10, 22] },
  { feature: "Mouth width", range: [20, 40] },
].map((def, i) => ({ ...def, column: VARIABLES[i] }));
const scales = {};
for (const { feature, column, range } of featureDefs) {
  const [lo, hi] = d3.extent(data, (d) => d[column]);
  scales[feature] = (d) => {
    const norm = d[column] == null || hi === lo ? 0.5 : (d[column] - lo) / (hi - lo);
    return range[0] + norm * (range[1] - range[0]);
  };
}

// Grid layout
const margin = { top: 175, right: 40, bottom: 20, left: 40 };
const cols = 4;
const rows = Math.ceil(data.length / cols);
const cellW = (width - margin.left - margin.right) / cols;
const cellH = (height - margin.top - margin.bottom) / rows;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Subtle drop shadow under the face outlines
svg
  .append("defs")
  .append("filter")
  .attr("id", "face-shadow")
  .attr("x", "-50%")
  .attr("y", "-50%")
  .attr("width", "200%")
  .attr("height", "200%")
  .append("feDropShadow")
  .attr("dx", 0)
  .attr("dy", 3)
  .attr("stdDeviation", 3)
  .attr("flood-color", t.ink)
  .attr("flood-opacity", 0.18);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("chernoff-basic · javascript · d3 · anyplot.ai");

// Industry legend (outline color)
const legendItemW = 190;
const legend = svg
  .append("g")
  .attr("transform", `translate(${width / 2 - ((industries.length - 1) * legendItemW) / 2}, 88)`);

const legendItems = legend
  .selectAll("g.legend-item")
  .data(industries)
  .join("g")
  .attr("class", "legend-item")
  .attr("transform", (d, i) => `translate(${i * legendItemW}, 0)`);

legendItems.append("circle").attr("r", 7).attr("fill", (d) => industryColor(d));
legendItems
  .append("text")
  .attr("x", 16)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((d) => d);

// Feature key: which variable drives which facial feature
const keyColW = (width - margin.left - margin.right) / 4;
const keyItems = svg
  .append("g")
  .attr("transform", `translate(${margin.left + 20}, 126)`)
  .selectAll("text")
  .data(featureDefs)
  .join("text")
  .attr("x", (d, i) => (i % 4) * keyColW)
  .attr("y", (d, i) => Math.floor(i / 4) * 26)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px");
keyItems.append("tspan").attr("fill", t.ink).style("font-weight", "600").text((d) => `${d.feature}: `);
keyItems.append("tspan").text((d) => d.column);

// Faces: one <g> per company, positioned by grid index
const faceG = svg
  .selectAll("g.face")
  .data(data)
  .join("g")
  .attr("class", "face")
  .attr("transform", (d, i) => {
    const col = i % cols;
    const row = Math.floor(i / cols);
    return `translate(${margin.left + col * cellW + cellW / 2},${margin.top + row * cellH + cellH * 0.4})`;
  });

faceG.each(function (d) {
  const g = d3.select(this);
  const color = industryColor(d[INDUSTRY]);

  const faceW = scales["Face width"](d);
  const faceH = scales["Face height"](d);
  const eyeSize = scales["Eye size"](d);
  const eyeSpacing = scales["Eye spacing"](d);
  const browSlant = scales["Eyebrow slant"](d);
  const noseLen = scales["Nose length"](d);
  const mouthCurve = scales["Mouth curvature"](d);
  const mouthWidth = scales["Mouth width"](d);

  const eyeY = -faceH * 0.12;
  const noseTopY = -faceH * 0.05;
  const mouthY = faceH * 0.42;

  // face outline — industry color carries the group encoding
  g.append("ellipse")
    .attr("rx", faceW)
    .attr("ry", faceH)
    .attr("fill", t.elevatedBg)
    .attr("stroke", color)
    .attr("stroke-width", 3.5)
    .attr("filter", "url(#face-shadow)");

  for (const side of [-1, 1]) {
    const ex = side * eyeSpacing;
    g.append("ellipse").attr("cx", ex).attr("cy", eyeY).attr("rx", eyeSize).attr("ry", eyeSize * 0.8).attr("fill", t.pageBg).attr("stroke", t.ink).attr("stroke-width", 1.5);
    g.append("circle").attr("cx", ex).attr("cy", eyeY).attr("r", eyeSize * 0.4).attr("fill", t.ink);

    // eyebrow, rotated by the slant (mirrored across the two sides)
    const browY = eyeY - eyeSize - 10;
    g.append("line")
      .attr("x1", ex - 13)
      .attr("x2", ex + 13)
      .attr("y1", browY)
      .attr("y2", browY)
      .attr("stroke", t.ink)
      .attr("stroke-width", 3)
      .attr("stroke-linecap", "round")
      .attr("transform", `rotate(${side * browSlant} ${ex} ${browY})`);
  }

  g.append("path")
    .attr("d", `M0,${noseTopY} L0,${noseTopY + noseLen} L5,${noseTopY + noseLen}`)
    .attr("fill", "none")
    .attr("stroke", t.ink)
    .attr("stroke-width", 2.5)
    .attr("stroke-linecap", "round");

  // mouth: control point below/above the corners gives a smile or a frown
  g.append("path")
    .attr("d", `M${-mouthWidth / 2},${mouthY} Q0,${mouthY + mouthCurve} ${mouthWidth / 2},${mouthY}`)
    .attr("fill", "none")
    .attr("stroke", t.ink)
    .attr("stroke-width", 3)
    .attr("stroke-linecap", "round");

  g.append("text")
    .attr("y", cellH * 0.5)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(d[COMPANY]);
});
