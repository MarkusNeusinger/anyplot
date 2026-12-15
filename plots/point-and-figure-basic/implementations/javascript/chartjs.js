// anyplot.ai
// point-and-figure-basic: Point and Figure Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const boxSize = 2; // $2 per box
const reversalBoxes = 3; // classic 3-box reversal method

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const HIGH = "High ($)"; // role: high
const LOW = "Low ($)"; // role: low
const CLOSE = "Price ($)"; // role: close

// Data: replace this block with your own records, one object per row
const makeLcg = (seed) => {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
};
const rand = makeLcg(42);
const rangeRand = makeLcg(7);
const numDays = 300; // ~14 trading months of a fictitious stock
const dailyCloses = [118];
for (let day = 1; day < numDays; day++) {
  const macroTrend = Math.sin((day / numDays) * Math.PI * 22) * 3.2;
  dailyCloses.push(Math.max(70, dailyCloses[day - 1] + macroTrend + (rand() - 0.5) * 5.0));
}
const data = dailyCloses.map((close, day) => ({
  [DATE]: new Date(Date.UTC(2024, 0, 1 + day)).toISOString().slice(0, 10),
  [HIGH]: close + rangeRand() * 1.5,
  [LOW]: close - rangeRand() * 1.5,
  [CLOSE]: close,
}));

// Plot: Point and Figure construction (close-based), reads only data and the constants above
const closes = data.map((d) => d[CLOSE]).filter((v) => v != null && Number.isFinite(v));
const boxIndexOf = (value) => Math.floor(value / boxSize);

let direction = 0; // 0 = undetermined, 1 = X column, -1 = O column
let colTop = boxIndexOf(closes[0]);
let colBottom = colTop;
const columns = [];

for (let i = 1; i < closes.length; i++) {
  const idx = boxIndexOf(closes[i]);

  if (direction === 0) {
    if (idx > colTop) {
      direction = 1;
      colTop = idx;
    } else if (idx < colBottom) {
      direction = -1;
      colBottom = idx;
    }
    continue;
  }

  if (direction === 1) {
    if (idx > colTop) {
      colTop = idx;
    } else if (idx <= colTop - reversalBoxes) {
      columns.push({ dir: 1, top: colTop, bottom: colBottom });
      direction = -1;
      colBottom = idx;
      colTop = colTop - 1;
    }
  } else {
    if (idx < colBottom) {
      colBottom = idx;
    } else if (idx >= colBottom + reversalBoxes) {
      columns.push({ dir: -1, top: colTop, bottom: colBottom });
      direction = 1;
      colTop = idx;
      colBottom = colBottom + 1;
    }
  }
}
columns.push({ dir: direction || 1, top: colTop, bottom: colBottom });

// Flatten columns into per-box scatter points
const risingBoxes = [];
const fallingBoxes = [];
columns.forEach((col, colIndex) => {
  for (let box = col.bottom; box <= col.top; box++) {
    const point = { x: colIndex + 1, y: box * boxSize };
    if (col.dir === 1) risingBoxes.push(point);
    else fallingBoxes.push(point);
  }
});

// Support / resistance 45-degree trend lines: a line starts at the box low (high)
// of the first rising (falling) column reached and advances exactly one box per
// column until a later column breaks through it; the next matching column starts
// a fresh segment. Segments are joined by NaN points so spanGaps: false breaks the line.
const trendDefs = [
  { label: "Support (45°)", colDir: 1, slope: 1, edge: (col) => col.bottom, dash: [10, 5] },
  { label: "Resistance (45°)", colDir: -1, slope: -1, edge: (col) => col.top, dash: [3, 5] },
];
const trendDatasets = trendDefs
  .map(({ label, colDir, slope, edge, dash }) => {
    const segments = [];
    let seg = null;
    columns.forEach((col, i) => {
      const x = i + 1;
      if (!seg) {
        if (col.dir === colDir) seg = [{ x, y: edge(col) * boxSize, v: edge(col) }];
        return;
      }
      const projected = seg[0].v + slope * (x - seg[0].x);
      const broken = slope > 0 ? edge(col) < projected : edge(col) > projected;
      if (broken) {
        segments.push(seg);
        seg = col.dir === colDir ? [{ x, y: edge(col) * boxSize, v: edge(col) }] : null;
      } else {
        seg.push({ x, y: projected * boxSize });
      }
    });
    if (seg) segments.push(seg);
    // Segments are joined by NaN points so spanGaps: false breaks the line between them
    const points = segments
      .filter((s) => s.length > 1)
      .flatMap((s, k) => [...(k ? [{ x: s[0].x, y: NaN }] : []), ...s.map(({ x, y }) => ({ x, y }))]);
    return { label, dash, points };
  })
  .filter((d) => d.points.length)
  .map(({ label, dash, points }) => ({
    label,
    data: points,
    showLine: true,
    spanGaps: false,
    fill: false,
    borderColor: t.inkSoft,
    borderWidth: 2,
    borderDash: dash,
    pointRadius: 0,
    pointStyle: "line",
  }));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "X — rising",
        data: risingBoxes,
        pointStyle: "crossRot",
        pointRadius: 8,
        pointBorderWidth: 2.5,
        pointBorderColor: t.palette[0],
        pointBackgroundColor: t.palette[0],
        showLine: false,
      },
      {
        label: "O — falling",
        data: fallingBoxes,
        pointStyle: "circle",
        pointRadius: 8,
        pointBorderWidth: 2.5,
        pointBorderColor: t.palette[4],
        pointBackgroundColor: "transparent",
        showLine: false,
      },
      ...trendDatasets,
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "point-and-figure-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
      },
      legend: {
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: columns.length + 1,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: {
          display: true,
          text: "Column (price reversal sequence)",
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        ticks: {
          stepSize: 10,
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `$${value}`,
        },
        grid: { color: t.grid },
        title: { display: true, text: CLOSE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
