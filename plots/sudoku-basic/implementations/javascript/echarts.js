// anyplot.ai
// sudoku-basic: Basic Sudoku Grid
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;

// Columns: set these to your data's column names
const GRID = "grid"; // role: grid

// Data: replace this block with your own 9×9 grid, one record per row (0 = empty cell)
const data = [
  [5, 3, 0, 0, 7, 0, 0, 0, 0],
  [6, 0, 0, 1, 9, 5, 0, 0, 0],
  [0, 9, 8, 0, 0, 0, 0, 6, 0],
  [8, 0, 0, 0, 6, 0, 0, 0, 3],
  [4, 0, 0, 8, 0, 3, 0, 0, 1],
  [7, 0, 0, 0, 2, 0, 0, 0, 6],
  [0, 6, 0, 0, 0, 0, 2, 8, 0],
  [0, 0, 0, 4, 1, 9, 0, 0, 5],
  [0, 0, 0, 0, 8, 0, 0, 7, 9],
].map((cells) => ({ [GRID]: cells }));

// Plot: reads only data and the tokens above
const INK = t.ink;
const BOX_TINT = THEME === "light" ? "rgba(26,26,23,0.04)" : "rgba(240,239,232,0.06)";
const THIN_LINE = THEME === "light" ? "rgba(26,26,23,0.30)" : "rgba(240,239,232,0.30)";

// Square plotting area: the grid is centred under the title
const TITLE_H = 90;
const PAD = 75;
const SIZE = Math.min(W - 2 * PAD, H - TITLE_H - PAD);
const LEFT = Math.round((W - SIZE) / 2);
const TOP = TITLE_H + Math.round((H - TITLE_H - PAD - SIZE) / 2);
const N = data.length;
const BOX_N = Math.sqrt(N);
const NUM_FONT = Math.round((SIZE / N) * 0.5);

// One record per box for the thick box borders
const boxes = [];
for (let br = 0; br < BOX_N; br++) {
  for (let bc = 0; bc < BOX_N; bc++) boxes.push([bc * BOX_N, br * BOX_N, (br + bc) % 2]);
}

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "sudoku-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: LEFT, top: TOP, width: SIZE, height: SIZE },
  xAxis: { type: "value", min: 0, max: N, show: false },
  yAxis: { type: "value", min: 0, max: N, inverse: true, show: false },
  series: [
    {
      // Cells: surface, thin outline, and the given digit (empty cells stay blank)
      type: "custom",
      silent: true,
      z: 2,
      data: data.flatMap((d, r) => d[GRID].map((v, c) => [c, r, v === 0 ? null : v])),
      renderItem: (params, api) => {
        const [x0, y0] = api.coord([api.value(0), api.value(1)]);
        const [x1, y1] = api.coord([api.value(0) + 1, api.value(1) + 1]);
        const digit = api.value(2);
        const children = [
          {
            type: "rect",
            shape: { x: x0, y: y0, width: x1 - x0, height: y1 - y0 },
            style: { fill: t.elevatedBg, stroke: THIN_LINE, lineWidth: 1 },
          },
        ];
        if (digit != null && !Number.isNaN(digit)) {
          children.push({
            type: "text",
            style: {
              text: String(digit),
              x: (x0 + x1) / 2,
              y: (y0 + y1) / 2,
              textAlign: "center",
              textVerticalAlign: "middle",
              fill: INK,
              fontSize: NUM_FONT,
              fontFamily: "'Helvetica Neue', Arial, sans-serif",
              fontWeight: "bold",
            },
          });
        }
        return { type: "group", children };
      },
    },
    {
      // Boxes: faint alternating tint and the thick box borders
      type: "custom",
      silent: true,
      z: 3,
      data: boxes,
      renderItem: (params, api) => {
        const [x0, y0] = api.coord([api.value(0), api.value(1)]);
        const [x1, y1] = api.coord([api.value(0) + BOX_N, api.value(1) + BOX_N]);
        return {
          type: "rect",
          shape: { x: x0, y: y0, width: x1 - x0, height: y1 - y0 },
          style: { fill: api.value(2) ? BOX_TINT : "none", stroke: INK, lineWidth: 3 },
        };
      },
    },
  ],
});
