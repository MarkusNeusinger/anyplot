// anyplot.ai
// chessboard-basic: Chess Board Grid Visualization
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-01

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FILE = "File";  // role: columns
const RANK = "Rank";  // role: rows
const SHADE = "Shade";  // role: extra

// Data: replace this block with your own squares, one object per square
// Standard algebraic notation: files a-h (columns), ranks 1-8 (rows).
// A square is light when (file index + rank index) is odd: h1 light, a1 dark.
const data = [];
for (let file = 0; file < 8; file++) {
  for (let rank = 0; rank < 8; rank++) {
    data.push({
      [FILE]: "abcdefgh"[file],
      [RANK]: String(rank + 1),
      [SHADE]: (file + rank) % 2,  // 1 = light square, 0 = dark square
    });
  }
}

// Plot: reads only data and the constants above
const files = [...new Set(data.map((d) => d[FILE]))];
const ranks = [...new Set(data.map((d) => d[RANK]))];
const squares = data.map((d) => [files.indexOf(d[FILE]), ranks.indexOf(d[RANK]), d[SHADE]]);

// Wood-toned board: dark squares use the Imprint ochre hue (semantic
// exception, wood -> ochre); light squares use the amber semantic anchor, a
// fixed non-theme-adaptive gold tone, so the light/dark square pair keeps the
// same identity in both themes (data colors must not flip with the theme).
const DARK_SQUARE = t.palette[3];
const LIGHT_SQUARE = t.amber;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "chessboard-basic · javascript · echarts · anyplot.ai",
    subtext: "White's near-right square (h1) is light — standard orientation",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22 },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  grid: { left: 140, right: 140, top: 140, bottom: 140 },
  xAxis: {
    type: "category",
    data: files,
    position: "bottom",
    axisLabel: { color: t.inkSoft, fontSize: 20 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "category",
    data: ranks,
    position: "left",
    axisLabel: { color: t.inkSoft, fontSize: 20 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    {
      type: "custom",
      encode: { x: 0, y: 1 },
      data: squares,
      renderItem: (params, api) => {
        const [x, y] = api.coord([api.value(0), api.value(1)]);
        const [cellWidth, cellHeight] = api.size([1, 1]);
        return {
          type: "rect",
          shape: {
            x: x - cellWidth / 2,
            y: y - cellHeight / 2,
            width: cellWidth,
            height: cellHeight,
          },
          style: {
            fill: api.value(2) === 1 ? LIGHT_SQUARE : DARK_SQUARE,
            stroke: t.grid,
            lineWidth: 1,
          },
        };
      },
    },
  ],
});
