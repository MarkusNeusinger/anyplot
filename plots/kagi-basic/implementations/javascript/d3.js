// anyplot.ai
// kagi-basic: Basic Kagi Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 90, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Seeded PRNG so the sample series is the same on every render
function mulberry32(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

// Kagi construction: reversal-threshold zigzag over a close series
function buildKagiPivots(prices, reversalPct) {
  const pivots = [prices[0]];
  let direction = 0; // 0 = undecided, 1 = up-tracking, -1 = down-tracking
  let extreme = prices[0];

  for (let i = 1; i < prices.length; i++) {
    const p = prices[i];
    if (direction === 0) {
      // Undecided: wait for the first breakout from the starting anchor.
      if (p >= prices[0] * (1 + reversalPct)) {
        direction = 1;
        extreme = p;
      } else if (p <= prices[0] * (1 - reversalPct)) {
        direction = -1;
        extreme = p;
      }
      continue;
    }
    if (direction === 1) {
      if (p > extreme) {
        extreme = p;
      } else if (p <= extreme * (1 - reversalPct)) {
        pivots.push(extreme);
        direction = -1;
        extreme = p;
      }
    } else {
      if (p < extreme) {
        extreme = p;
      } else if (p >= extreme * (1 + reversalPct)) {
        pivots.push(extreme);
        direction = 1;
        extreme = p;
      }
    }
  }
  pivots.push(extreme);
  return pivots;
}

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Closing Price ($)"; // role: close

// Constants
const REVERSAL_PCT = 0.032; // a Kagi line turns when price reverses by this share

// Data: replace this block with your own records, one object per trading day
const rand = mulberry32(20260108);
const numDays = 320;
const regimeDrift = [0.0012, -0.001, 0.002, -0.0016, 0.0008, -0.0013, 0.0018]; // rotating trend legs
const series = [84];
for (let i = 1; i < numDays; i++) {
  const regime = regimeDrift[Math.floor(i / 38) % regimeDrift.length];
  const shock = (rand() - 0.5) * 0.055;
  series.push(Math.max(20, series[i - 1] * (1 + regime + shock)));
}
const data = series.map((close, i) => ({
  [DATE]: new Date(Date.UTC(2025, 0, 2 + i)).toISOString().slice(0, 10),
  [CLOSE]: close,
}));

// Plot: reads only data and the constants above
const closes = data.filter((d) => d[CLOSE] != null).map((d) => d[CLOSE]);
const pivots = buildKagiPivots(closes, REVERSAL_PCT);
const numColumns = pivots.length - 1;

// Each pivot-to-pivot transition is one step-line segment: a vertical move
// to the new pivot, then (except for the final segment) a horizontal
// shoulder/waist carrying it to the next column.
// The line turns yang (thick) where it rises above the previous shoulder and
// yin (thin) where it falls below the previous waist, so a vertical move that
// crosses that level is split there and the state persists across reversals.
let yang = pivots[1] >= pivots[0];
const kagiSegments = d3.range(numColumns).flatMap((i) => {
  const rising = pivots[i + 1] >= pivots[i];
  const nextX = i < numColumns - 1 ? i + 1 : i;
  const prevLevel = i > 0 ? pivots[i - 1] : null;
  const crosses =
    prevLevel != null &&
    ((rising && !yang && pivots[i + 1] > prevLevel) ||
      (!rising && yang && pivots[i + 1] < prevLevel));
  if (!crosses) {
    return [
      {
        points: [
          { x: i, y: pivots[i] },
          { x: nextX, y: pivots[i + 1] },
        ],
        yang,
      },
    ];
  }
  const before = yang;
  yang = rising;
  return [
    {
      points: [
        { x: i, y: pivots[i] },
        { x: i, y: prevLevel },
      ],
      yang: before,
    },
    {
      points: [
        { x: i, y: prevLevel },
        { x: nextX, y: pivots[i + 1] },
      ],
      yang,
    },
  ];
});

// Scales
const x = d3
  .scaleLinear()
  .domain([0, numColumns - 1])
  .range([0, iw]);
const yExtent = d3.extent(pivots);
const y = d3
  .scaleLinear()
  .domain([yExtent[0] * 0.97, yExtent[1] * 1.03])
  .nice()
  .range([ih, 0]);

// SVG mount
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Kagi lines: thick/green for yang, thin/red for yin
// Semantic exception (default-style-guide.md): profit/up -> green, loss/down -> red.
const THICK = 6;
const THIN = 3.5;
const upColor = t.palette[0]; // Imprint position 1
const downColor = t.palette[4]; // Imprint matte red

const kagiLine = d3
  .line()
  .x((d) => x(d.x))
  .y((d) => y(d.y))
  .curve(d3.curveStepBefore);

g.selectAll(".kagi-segment")
  .data(kagiSegments)
  .join("path")
  .attr("class", "kagi-segment")
  .attr("fill", "none")
  .attr("d", (d) => kagiLine(d.points))
  .attr("stroke", (d) => (d.yang ? upColor : downColor))
  .attr("stroke-width", (d) => (d.yang ? THICK : THIN))
  .attr("stroke-linecap", "round")
  .attr("stroke-linejoin", "round");

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(10).tickFormat(d3.format("d")));
const yAxis = g
  .append("g")
  .call(d3.axisLeft(y).tickFormat((d) => `$${d3.format(",.0f")(d)}`));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(`Kagi Line Index (${d3.format(".1%")(REVERSAL_PCT)} Reversal Threshold)`);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -78)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(CLOSE);

// Legend (rounded color chips, no frame per style guide)
const legendItems = [
  { label: "Yang (thick)", color: upColor },
  { label: "Yin (thin)", color: downColor },
];
const legend = svg
  .append("g")
  .attr("transform", `translate(${width - margin.right - 130}, 24)`);
legendItems.forEach((item, i) => {
  const row = legend.append("g").attr("transform", `translate(0, ${i * 28})`);
  row
    .append("rect")
    .attr("x", 0)
    .attr("y", -8)
    .attr("width", 16)
    .attr("height", 16)
    .attr("rx", 4)
    .attr("fill", item.color);
  row
    .append("text")
    .attr("x", 26)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(item.label);
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("kagi-basic · javascript · d3 · anyplot.ai");
