// anyplot.ai
// chernoff-basic: Chernoff Faces for Multivariate Data
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const COMPANY = "Company";  // role: observation_id
const INDUSTRY = "Industry";  // role: group
const REVENUE_GROWTH = "Revenue growth (%)";  // role: variable_
const PROFIT_MARGIN = "Profit margin (%)";  // role: variable_
const LIQUIDITY = "Liquidity ratio";  // role: variable_
const RD_SPEND = "R&D spend (% of revenue)";  // role: variable_
const DEBT_RATIO = "Debt ratio";  // role: variable_
const MARKET_SHARE = "Market share (%)";  // role: variable_
const CUSTOMER_SAT = "Customer satisfaction";  // role: variable_
const OP_EFFICIENCY = "Operating efficiency";  // role: variable_

// Data: replace this block with your own records, one object per row
const data = [
  { [COMPANY]: "Nova Robotics", [INDUSTRY]: "Tech", [REVENUE_GROWTH]: 24, [PROFIT_MARGIN]: 15, [LIQUIDITY]: 2.1, [RD_SPEND]: 19, [DEBT_RATIO]: 0.28, [MARKET_SHARE]: 9, [CUSTOMER_SAT]: 86, [OP_EFFICIENCY]: 78 },
  { [COMPANY]: "PixelForge Software", [INDUSTRY]: "Tech", [REVENUE_GROWTH]: 31, [PROFIT_MARGIN]: 8, [LIQUIDITY]: 1.6, [RD_SPEND]: 22, [DEBT_RATIO]: 0.35, [MARKET_SHARE]: 6, [CUSTOMER_SAT]: 79, [OP_EFFICIENCY]: 71 },
  { [COMPANY]: "CloudSpring Systems", [INDUSTRY]: "Tech", [REVENUE_GROWTH]: 12, [PROFIT_MARGIN]: 22, [LIQUIDITY]: 2.8, [RD_SPEND]: 14, [DEBT_RATIO]: 0.18, [MARKET_SHARE]: 13, [CUSTOMER_SAT]: 91, [OP_EFFICIENCY]: 88 },
  { [COMPANY]: "ByteHarbor Data", [INDUSTRY]: "Tech", [REVENUE_GROWTH]: 6, [PROFIT_MARGIN]: 5, [LIQUIDITY]: 1.1, [RD_SPEND]: 9, [DEBT_RATIO]: 0.52, [MARKET_SHARE]: 4, [CUSTOMER_SAT]: 63, [OP_EFFICIENCY]: 58 },
  { [COMPANY]: "Trailhead Retail", [INDUSTRY]: "Retail", [REVENUE_GROWTH]: 9, [PROFIT_MARGIN]: 6, [LIQUIDITY]: 1.4, [RD_SPEND]: 3, [DEBT_RATIO]: 0.41, [MARKET_SHARE]: 11, [CUSTOMER_SAT]: 74, [OP_EFFICIENCY]: 69 },
  { [COMPANY]: "UrbanCart", [INDUSTRY]: "Retail", [REVENUE_GROWTH]: 15, [PROFIT_MARGIN]: 9, [LIQUIDITY]: 1.7, [RD_SPEND]: 4, [DEBT_RATIO]: 0.33, [MARKET_SHARE]: 15, [CUSTOMER_SAT]: 81, [OP_EFFICIENCY]: 75 },
  { [COMPANY]: "Meadow Market", [INDUSTRY]: "Retail", [REVENUE_GROWTH]: 3, [PROFIT_MARGIN]: 4, [LIQUIDITY]: 0.9, [RD_SPEND]: 2, [DEBT_RATIO]: 0.61, [MARKET_SHARE]: 7, [CUSTOMER_SAT]: 58, [OP_EFFICIENCY]: 52 },
  { [COMPANY]: "Northwind Goods", [INDUSTRY]: "Retail", [REVENUE_GROWTH]: 11, [PROFIT_MARGIN]: 12, [LIQUIDITY]: 2.0, [RD_SPEND]: 5, [DEBT_RATIO]: 0.24, [MARKET_SHARE]: 19, [CUSTOMER_SAT]: 84, [OP_EFFICIENCY]: 80 },
  { [COMPANY]: "Ironclad Manufacturing", [INDUSTRY]: "Manufacturing", [REVENUE_GROWTH]: 7, [PROFIT_MARGIN]: 14, [LIQUIDITY]: 1.9, [RD_SPEND]: 8, [DEBT_RATIO]: 0.3, [MARKET_SHARE]: 22, [CUSTOMER_SAT]: 77, [OP_EFFICIENCY]: 83 },
  { [COMPANY]: "Summit Steel Works", [INDUSTRY]: "Manufacturing", [REVENUE_GROWTH]: 4, [PROFIT_MARGIN]: 10, [LIQUIDITY]: 1.5, [RD_SPEND]: 6, [DEBT_RATIO]: 0.44, [MARKET_SHARE]: 17, [CUSTOMER_SAT]: 70, [OP_EFFICIENCY]: 76 },
  { [COMPANY]: "Cascade Motors", [INDUSTRY]: "Manufacturing", [REVENUE_GROWTH]: 13, [PROFIT_MARGIN]: 17, [LIQUIDITY]: 2.3, [RD_SPEND]: 11, [DEBT_RATIO]: 0.2, [MARKET_SHARE]: 24, [CUSTOMER_SAT]: 89, [OP_EFFICIENCY]: 85 },
  { [COMPANY]: "Anchor Industries", [INDUSTRY]: "Manufacturing", [REVENUE_GROWTH]: 1, [PROFIT_MARGIN]: 2, [LIQUIDITY]: 0.8, [RD_SPEND]: 3, [DEBT_RATIO]: 0.58, [MARKET_SHARE]: 10, [CUSTOMER_SAT]: 55, [OP_EFFICIENCY]: 48 },];

// Plot: reads only data and the constants above
const industries = Array.from(new Set(data.map((d) => d[INDUSTRY])));
const industryColor = d3.scaleOrdinal().domain(industries).range(t.palette);

// Each variable drives one facial feature; its values are normalized to 0-1
// over the data, then mapped onto that feature's pixel range.
const featureDefs = [
  { feature: "Face width", column: REVENUE_GROWTH, range: [55, 85] },
  { feature: "Face height", column: PROFIT_MARGIN, range: [65, 95] },
  { feature: "Eye size", column: LIQUIDITY, range: [5, 11] },
  { feature: "Eye spacing", column: RD_SPEND, range: [16, 30] },
  { feature: "Eyebrow slant", column: DEBT_RATIO, range: [-8, 24] },
  { feature: "Nose length", column: MARKET_SHARE, range: [10, 24] },
  { feature: "Mouth curvature", column: CUSTOMER_SAT, range: [-10, 22] },
  { feature: "Mouth width", column: OP_EFFICIENCY, range: [20, 40] },
];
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
