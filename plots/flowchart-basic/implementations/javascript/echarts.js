// anyplot.ai
// flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Constants
const SHAPES = { start: "stadium", process: "rect", decision: "diamond", end: "stadium" };
const TYPE_ORDER = Object.keys(SHAPES);
const START_TYPE = "start";
const DEFAULT_TYPE = "process";
const FONT_SIZE = 17;
const LINE_HEIGHT = Math.round(FONT_SIZE * 1.3);
const ARROW_SIZE = 13;

// Columns: set these to your data's column names
const STEP_ID = "Step ID"; // role: step_id
const LABEL = "Label"; // role: label
const STEP_TYPE = "Step type"; // role: step_type
const NEXT_STEP = "Next step"; // role: next_step
const EXIT_LABEL = "Exit label"; // role: exit_label
const ROW = "Row"; // role: row
const COLUMN = "Column"; // role: column

// Data: replace this block with your own records, one object per arrow and one per end
const data = [
  { [STEP_ID]: "S1", [LABEL]: "New find arrives", [STEP_TYPE]: "start", [NEXT_STEP]: "S2", [EXIT_LABEL]: null, [ROW]: 0, [COLUMN]: 1 },
  { [STEP_ID]: "S2", [LABEL]: "Register in the catalogue", [STEP_TYPE]: "process", [NEXT_STEP]: "S3", [EXIT_LABEL]: null, [ROW]: 1, [COLUMN]: 1 },
  { [STEP_ID]: "S3", [LABEL]: "Find spot recorded?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S4", [EXIT_LABEL]: "yes", [ROW]: 2, [COLUMN]: 1 },
  { [STEP_ID]: "S3", [LABEL]: "Find spot recorded?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S9", [EXIT_LABEL]: "no", [ROW]: 2, [COLUMN]: 1 },
  { [STEP_ID]: "S4", [LABEL]: "Assess the condition", [STEP_TYPE]: "process", [NEXT_STEP]: "S5", [EXIT_LABEL]: null, [ROW]: 3, [COLUMN]: 1 },
  { [STEP_ID]: "S5", [LABEL]: "Condition stable?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S6", [EXIT_LABEL]: "yes", [ROW]: 4, [COLUMN]: 1 },
  { [STEP_ID]: "S5", [LABEL]: "Condition stable?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S10", [EXIT_LABEL]: "no", [ROW]: 4, [COLUMN]: 1 },
  { [STEP_ID]: "S6", [LABEL]: "Photograph and describe", [STEP_TYPE]: "process", [NEXT_STEP]: "S7", [EXIT_LABEL]: null, [ROW]: 5, [COLUMN]: 1 },
  { [STEP_ID]: "S7", [LABEL]: "Suitable for display?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S8", [EXIT_LABEL]: "yes", [ROW]: 6, [COLUMN]: 1 },
  { [STEP_ID]: "S7", [LABEL]: "Suitable for display?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S11", [EXIT_LABEL]: "no", [ROW]: 6, [COLUMN]: 1 },
  { [STEP_ID]: "S8", [LABEL]: "Shown in the gallery", [STEP_TYPE]: "end", [NEXT_STEP]: null, [EXIT_LABEL]: null, [ROW]: 7, [COLUMN]: 1 },
  { [STEP_ID]: "S9", [LABEL]: "Search the excavation archive", [STEP_TYPE]: "process", [NEXT_STEP]: "S4", [EXIT_LABEL]: null, [ROW]: 2, [COLUMN]: 0 },
  { [STEP_ID]: "S10", [LABEL]: "Treat in the conservation lab", [STEP_TYPE]: "process", [NEXT_STEP]: "S4", [EXIT_LABEL]: null, [ROW]: 4, [COLUMN]: 2 },
  { [STEP_ID]: "S11", [LABEL]: "Placed in study storage", [STEP_TYPE]: "end", [NEXT_STEP]: null, [EXIT_LABEL]: null, [ROW]: 6, [COLUMN]: 0 },
];

// Plot: reads only data and the constants above
// Steps: one per step ID, arrows: one per row whose next step exists
const steps = new Map();
data
  .filter((d) => d[STEP_ID] != null)
  .forEach((d) => {
    if (steps.has(d[STEP_ID])) return;
    const type = String(d[STEP_TYPE] ?? DEFAULT_TYPE).toLowerCase();
    steps.set(d[STEP_ID], {
      id: d[STEP_ID],
      label: String(d[LABEL] ?? d[STEP_ID]),
      type: SHAPES[type] ? type : DEFAULT_TYPE,
      row: d[ROW],
      col: d[COLUMN],
    });
  });
const arrows = data
  .filter((d) => d[STEP_ID] != null && d[NEXT_STEP] != null && steps.has(d[NEXT_STEP]))
  .map((d) => ({ from: d[STEP_ID], to: d[NEXT_STEP], answer: d[EXIT_LABEL] ?? "" }));

// Layout: the given rows and columns, or the main path down the middle with side steps beside their source
const stepList = [...steps.values()];
if (stepList.some((s) => !Number.isFinite(s.row) || !Number.isFinite(s.col))) {
  const placed = new Set();
  let row = 0;
  let id = (stepList.find((s) => s.type === START_TYPE) ?? stepList[0]).id;
  while (id != null && !placed.has(id)) {
    placed.add(id);
    Object.assign(steps.get(id), { row: row++, col: 1 });
    id = arrows.find((a) => a.from === id && !placed.has(a.to))?.to;
  }
  stepList
    .filter((s) => !placed.has(s.id))
    .forEach((s, k) => {
      const source = arrows.find((a) => a.to === s.id && placed.has(a.from));
      Object.assign(s, { row: source ? steps.get(source.from).row : row++, col: k % 2 === 0 ? 2 : 0 });
      placed.add(s.id);
    });
}
const rowRank = [...new Set(stepList.map((s) => s.row))].sort((a, b) => a - b);
const colRank = [...new Set(stepList.map((s) => s.col))].sort((a, b) => a - b);

// Text: wrapped to two lines where a step type's line limit asks for it
const measure = document.createElement("canvas").getContext("2d");
measure.font = `${FONT_SIZE}px sans-serif`;
const textWidth = (s) => measure.measureText(s).width;
const wrap = (text, maxWidth) => {
  const words = text.split(" ");
  if (textWidth(text) <= maxWidth || words.length < 2) return [text];
  const splits = words.slice(1).map((_, i) => [words.slice(0, i + 1).join(" "), words.slice(i + 1).join(" ")]);
  return splits.reduce((best, s) => (Math.max(...s.map(textWidth)) < Math.max(...best.map(textWidth)) ? s : best));
};
stepList.forEach((s) => {
  s.lines = wrap(s.label, SHAPES[s.type] === "diamond" ? 8 * FONT_SIZE : 11.5 * FONT_SIZE);
});

// Shape sizes: one size per step type, large enough for its longest text
const typeSize = {};
TYPE_ORDER.forEach((type) => {
  const members = stepList.filter((s) => s.type === type);
  if (!members.length) return;
  const tw = Math.max(...members.flatMap((s) => s.lines.map(textWidth)));
  const th = Math.max(...members.map((s) => s.lines.length)) * LINE_HEIGHT;
  if (SHAPES[type] === "diamond") typeSize[type] = [2 * tw + 36, 2 * th + 28];
  else if (SHAPES[type] === "stadium") typeSize[type] = [tw + th + 50, th + 26];
  else typeSize[type] = [tw + 40, th + 26];
});

// Positions in container pixels: the hidden axes map one data unit to one CSS pixel
const margin = { left: 40, right: 110, top: 75, bottom: 30 };
const colPitch = (SIZE.width - margin.left - margin.right) / colRank.length;
const tallest = Math.max(...Object.values(typeSize).map(([, h]) => h));
const rowPitch = (SIZE.height - margin.top - margin.bottom - tallest) / Math.max(1, rowRank.length - 1);
stepList.forEach((s) => {
  const [w, h] = typeSize[s.type];
  s.c = colRank.indexOf(s.col);
  s.r = rowRank.indexOf(s.row);
  s.x = margin.left + colPitch * (s.c + 0.5);
  s.y = margin.top + tallest / 2 + rowPitch * s.r;
  Object.assign(s, {
    top: [s.x, s.y - h / 2],
    bottom: [s.x, s.y + h / 2],
    left: [s.x - w / 2, s.y],
    right: [s.x + w / 2, s.y],
  });
});

// Arrows: horizontal and vertical pieces from border to border; loops climb on tracks outside all shapes
const outerRight = Math.max(...stepList.map((s) => s.right[0]));
const outerLeft = Math.min(...stepList.map((s) => s.left[0]));
const tracks = { right: 0, left: 0 };
const routes = arrows.map((a) => {
  const s = steps.get(a.from);
  const g = steps.get(a.to);
  const toRight = g.c > s.c;
  if (g.c === s.c && g.r > s.r) return { ...a, exit: "bottom", pts: [s.bottom, g.top] };
  if (g.r === s.r && g.c !== s.c) {
    return { ...a, exit: toRight ? "right" : "left", pts: [toRight ? s.right : s.left, toRight ? g.left : g.right] };
  }
  if (g.r > s.r && SHAPES[s.type] === "diamond") {
    const p0 = toRight ? s.right : s.left;
    return { ...a, exit: toRight ? "right" : "left", pts: [p0, [g.x, p0[1]], g.top] };
  }
  if (g.r > s.r) {
    const end = toRight ? g.left : g.right;
    return { ...a, exit: "bottom", pts: [s.bottom, [s.x, end[1]], end] };
  }
  const side = s.c >= g.c ? "right" : "left";
  tracks[side] += 1;
  const trackX = side === "right" ? outerRight + 30 * tracks[side] : outerLeft - 30 * tracks[side];
  const p0 = s[side];
  const end = g[side];
  return { ...a, exit: side, pts: [p0, [trackX, p0[1]], [trackX, end[1]], end] };
});

// The last piece of each arrow carries the arrowhead, whose tip ECharts puts on the piece's end
const plainPieces = [];
const headPieces = [];
routes.forEach((route) => {
  const pts = route.pts;
  pts.slice(0, -2).forEach((p, i) => plainPieces.push({ coords: [p, pts[i + 1]] }));
  headPieces.push({ coords: pts.slice(-2) });
});
const arrowLine = { color: t.inkSoft, width: 2.2, opacity: 1, cap: "round", join: "round" };

// Exit answers stand right beside the corner they leave
const answerAnchor = {
  bottom: { dx: 10, dy: 6, align: "left", verticalAlign: "top" },
  left: { dx: -8, dy: -6, align: "right", verticalAlign: "bottom" },
  right: { dx: 8, dy: -6, align: "left", verticalAlign: "bottom" },
};
const answers = routes
  .filter((r) => r.answer !== "")
  .map((r) => {
    const anchor = answerAnchor[r.exit];
    return {
      value: [r.pts[0][0] + anchor.dx, r.pts[0][1] + anchor.dy],
      answer: String(r.answer),
      label: { align: anchor.align, verticalAlign: anchor.verticalAlign },
    };
  });

const tint = (hex, alpha) => {
  const v = parseInt(hex.slice(1), 16);
  return `rgba(${(v >> 16) & 255}, ${(v >> 8) & 255}, ${v & 255}, ${alpha})`;
};

const title = "Accessioning a New Find · flowchart-basic · javascript · echarts · anyplot.ai";
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: title,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: Math.round(22 * Math.min(1, 67 / title.length)), fontWeight: 600 },
  },
  grid: { left: 0, right: 0, top: 0, bottom: 0 },
  xAxis: { type: "value", min: 0, max: SIZE.width, show: false },
  yAxis: { type: "value", min: 0, max: SIZE.height, inverse: true, show: false },
  series: [
    { type: "lines", coordinateSystem: "cartesian2d", z: 1, symbol: "none", lineStyle: arrowLine, data: plainPieces },
    {
      type: "lines",
      coordinateSystem: "cartesian2d",
      z: 1,
      symbol: ["none", "arrow"],
      symbolSize: ARROW_SIZE,
      lineStyle: arrowLine,
      data: headPieces,
    },
    // Shapes: one custom series per step type, so each border keeps one width (scaled symbols stretch it)
    ...TYPE_ORDER.filter((type) => typeSize[type]).map((type) => {
      const members = stepList.filter((s) => s.type === type);
      const color = t.palette[TYPE_ORDER.indexOf(type)];
      const [w, h] = typeSize[type];
      return {
        type: "custom",
        name: type,
        coordinateSystem: "cartesian2d",
        z: 3,
        data: members.map((s) => [s.x, s.y]),
        renderItem: (params, api) => {
          const [cx, cy] = api.coord([api.value(0), api.value(1)]);
          const outline =
            SHAPES[type] === "diamond"
              ? { type: "polygon", shape: { points: [[cx, cy - h / 2], [cx + w / 2, cy], [cx, cy + h / 2], [cx - w / 2, cy]] } }
              : { type: "rect", shape: { x: cx - w / 2, y: cy - h / 2, width: w, height: h, r: SHAPES[type] === "stadium" ? h / 2 : 0 } };
          return {
            ...outline,
            style: { fill: tint(color, 0.2), stroke: color, lineWidth: 2.5 },
            textContent: {
              style: {
                text: members[params.dataIndex].lines.join("\n"),
                fill: t.ink,
                fontSize: FONT_SIZE,
                lineHeight: LINE_HEIGHT,
                align: "center",
                verticalAlign: "middle",
              },
            },
            textConfig: { position: "inside" },
          };
        },
      };
    }),
    {
      type: "scatter",
      z: 4,
      symbolSize: 1,
      itemStyle: { color: "transparent" },
      label: {
        show: true,
        position: [0, 0],
        formatter: (p) => p.data.answer,
        color: t.ink,
        fontSize: FONT_SIZE,
        fontWeight: 600,
        opacity: 1,
      },
      data: answers,
    },
  ],
});
