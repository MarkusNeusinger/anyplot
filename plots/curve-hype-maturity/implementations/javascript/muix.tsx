// anyplot.ai
// curve-hype-maturity: Technology Hype Curve with Maturity Phases
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-25
//# anyplot-orientation: landscape
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { ChartsLegend } from "@mui/x-charts/ChartsLegend";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";
const FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

// Constants
// The hype curve: a narrow bell for the peak added to a slow logistic rise to the plateau
const hype = (x: number) =>
  0.06 + 0.86 * Math.exp(-(((x - 0.22) / 0.085) ** 2)) + 0.4 / (1 + Math.exp(-(x - 0.62) / 0.062));
const PHASE_LIMITS = [0.13, 0.33, 0.5, 0.78];
const PHASES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"];
const YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"];
const SHAPES = ["circle", "square", "diamond", "triangle", "star", "cross"];
const NOTE = "Positions are illustrative assessments";
// SVG path of a marker shape of radius r, centred on 0, 0
const shapePath = (shape: string, r: number) => {
  if (shape === "square") return `M${-r * 0.86},${-r * 0.86}H${r * 0.86}V${r * 0.86}H${-r * 0.86}Z`;
  if (shape === "diamond") return `M0,${-r * 1.2}L${r * 1.2},0L0,${r * 1.2}L${-r * 1.2},0Z`;
  if (shape === "triangle") return `M0,${-r * 1.2}L${r * 1.1},${r * 0.75}L${-r * 1.1},${r * 0.75}Z`;
  if (shape === "star") {
    const pts = Array.from({ length: 10 }, (_, i) => {
      const a = (Math.PI / 5) * i - Math.PI / 2;
      const rr = i % 2 === 0 ? r * 1.25 : r * 0.55;
      return `${rr * Math.cos(a)},${rr * Math.sin(a)}`;
    });
    return `M${pts.join("L")}Z`;
  }
  if (shape === "cross") {
    const a = r * 0.38;
    return `M${-a},${-r}H${a}V${-a}H${r}V${a}H${a}V${r}H${-a}V${a}H${-r}V${-a}H${-a}Z`;
  }
  return `M${-r},0A${r},${r} 0 1,0 ${r},0A${r},${r} 0 1,0 ${-r},0Z`;
};
// Linear blend of [position, hex] stops at share v (0..1)
const rampAt = (stops: [number, string][], v: number) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Columns: set these to your data's column names
const TECHNOLOGY = "Technology"; // role: technology
const POSITION = "Position along the curve (0–1)"; // role: position
const YEARS = "Years to plateau"; // role: years_to_plateau

// Data: replace this block with your own records, one object per row
const data = [
  { [TECHNOLOGY]: "Programmable matter", [POSITION]: 0.04, [YEARS]: "Over 10 years" },
  { [TECHNOLOGY]: "Self-healing coatings", [POSITION]: 0.09, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Humanoid factory robots", [POSITION]: 0.17, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Industrial metaverse", [POSITION]: 0.21, [YEARS]: "Over 10 years" },
  { [TECHNOLOGY]: "Generative design", [POSITION]: 0.25, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Lights-out factories", [POSITION]: 0.29, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Powered exoskeletons", [POSITION]: 0.37, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Private 5G shop floors", [POSITION]: 0.42, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Metal additive manufacturing", [POSITION]: 0.47, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Digital twins", [POSITION]: 0.56, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Predictive maintenance", [POSITION]: 0.64, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Collaborative robots", [POSITION]: 0.72, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Machine-vision inspection", [POSITION]: 0.85, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Industrial IoT sensors", [POSITION]: 0.93, [YEARS]: "Under 2 years" },
];

// Plot: reads only data and the constants above
const points = data.filter((d) => d[POSITION] != null && d[TECHNOLOGY] != null && d[YEARS] != null);
const extraClasses = [...new Set(points.map((d) => String(d[YEARS])))].filter((c) => !YEAR_CLASSES.includes(c));
const classes = [...YEAR_CLASSES, ...extraClasses];
const classColor = (i: number) => rampAt(t.seqMarks, classes.length > 1 ? i / (classes.length - 1) : 0);
const positions = points.map((d) => d[POSITION]);
const xMin = Math.min(0, ...positions);
const xMax = Math.max(1, ...positions);
const curveX = Array.from({ length: 401 }, (_, i) => xMin + ((xMax - xMin) * i) / 400);
const curveY = curveX.map(hype);
const yMax = Math.max(...curveY) * 1.14;
const phaseEdges = [xMin, ...PHASE_LIMITS, xMax];
const MARKER_R = 11;

const measure = (() => {
  const ctx = document.createElement("canvas").getContext("2d");
  return (text: string, size: number) => {
    ctx.font = `500 ${size}px ${FONT}`;
    return ctx.measureText(text).width;
  };
})();

function ShapeMarker(props: any) {
  const { x, y, size, color, seriesId, isFaded, isHighlighted, dataIndex, ...other } = props;
  const shape = SHAPES[classes.indexOf(seriesId) % SHAPES.length];
  const r = (isHighlighted ? 1.2 : 1) * size;
  return (
    <path
      d={shapePath(shape, r)}
      transform={`translate(${x}, ${y})`}
      fill={color}
      stroke={t.pageBg}
      strokeWidth={2}
      {...other}
    />
  );
}

const legendMark = (shape: string) => (props: { color?: string }) => (
  <svg width={20} height={20} viewBox="-11 -11 22 22">
    <path d={shapePath(shape, 8)} fill={props.color} />
  </svg>
);

const segmentsCross = (a: number[], b: number[], c: number[], d: number[]) => {
  const o = (p: number[], q: number[], r: number[]) => Math.sign((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]));
  return o(a, b, c) * o(a, b, d) < 0 && o(c, d, a) * o(c, d, b) < 0;
};

// Labels move to free space beside their markers; markers stay at their positions
function TechnologyLabels() {
  const xScale = useXScale() as any;
  const yScale = useYScale() as any;
  const { left, top, width, height } = useDrawingArea();
  const fontSize = 15;
  const lineH = fontSize + 6;
  const curvePx = curveX.map((x, i) => [xScale(x), yScale(curveY[i])]);
  const marks = points.map((d) => [xScale(d[POSITION]), yScale(hype(d[POSITION]))]);
  const noteW = measure(NOTE, 14) + 16;
  const boxes: number[][] = [[left + width - noteW - 8, top + 4, left + width - 4, top + 30]];
  const leaders: number[][][] = [];
  const hitsBox = (b: number[], pad: number) =>
    curvePx.some(([px, py]) => px > b[0] - pad && px < b[2] + pad && py > b[1] - pad && py < b[3] + pad) ||
    marks.some(([mx, my]) => mx > b[0] - MARKER_R - pad && mx < b[2] + MARKER_R + pad && my > b[1] - MARKER_R - pad && my < b[3] + MARKER_R + pad) ||
    boxes.some((o) => b[0] < o[2] + 4 && b[2] > o[0] - 4 && b[1] < o[3] + 2 && b[3] > o[1] - 2) ||
    b[0] < left + 4 || b[2] > left + width - 4 || b[1] < top + 2 || b[3] > top + height - 4;
  const boxGap = (b: number[], px: number, py: number) =>
    Math.hypot(Math.max(b[0] - px, 0, px - b[2]), Math.max(b[1] - py, 0, py - b[3]));
  const order = points.map((_, i) => i).sort((a, b) => marks[a][1] - marks[b][1]);
  const placed = order.map((i) => {
    const [mx, my] = marks[i];
    const text = String(points[i][TECHNOLOGY]);
    const w = measure(text, fontSize);
    const slope = (hype(points[i][POSITION] + 0.004) - hype(points[i][POSITION] - 0.004)) / 0.008;
    const preferSide = slope > 1.5 ? -1 : slope < -1.5 ? 1 : 0;
    let best: any = null;
    for (const dist of [0, 26, 56, 96, 140, 190, 250]) {
      for (let k = 0; k < 16; k++) {
        const a = (Math.PI / 8) * k;
        const dx = Math.cos(a);
        const dy = -Math.sin(a);
        const gap = MARKER_R + 6 + dist;
        const ax = mx + dx * gap;
        const ay = my + dy * gap;
        const bx0 = Math.abs(dx) < 0.2 ? ax - w / 2 : dx > 0 ? ax : ax - w;
        const by0 = Math.abs(dy) < 0.2 ? ay - lineH / 2 : dy > 0 ? ay : ay - lineH;
        const box = [bx0, by0, bx0 + w, by0 + lineH];
        if (hitsBox(box, 3)) continue;
        // A label without a leader must stand clearly closer to its own marker than to any other
        const ownGap = boxGap(box, mx, my);
        if (dist === 0 && marks.some(([ox, oy], j) => j !== i && boxGap(box, ox, oy) < ownGap + 14)) continue;
        const near = [Math.min(Math.max(mx, box[0]), box[2]), Math.min(Math.max(my, box[1]), box[3])];
        const len = Math.hypot(near[0] - mx, near[1] - my);
        const start = [mx + ((near[0] - mx) / len) * (MARKER_R + 2), my + ((near[1] - my) / len) * (MARKER_R + 2)];
        const leader = dist > 0 ? [start, near] : null;
        if (leader) {
          const blocked =
            leaders.some((l) => segmentsCross(l[0], l[1], leader[0], leader[1])) ||
            marks.some(([ox, oy], j) => j !== i && Math.hypot(...([0, 1].map((q) => {
              const s = leader[0], e = leader[1];
              const L = Math.hypot(e[0] - s[0], e[1] - s[1]) || 1;
              const u = Math.max(0, Math.min(1, ((ox - s[0]) * (e[0] - s[0]) + (oy - s[1]) * (e[1] - s[1])) / (L * L)));
              return [ox, oy][q] - (s[q] + u * (e[q] - s[q]));
            }) as [number, number])) < MARKER_R + 4);
          if (blocked) continue;
        }
        const sidePenalty = preferSide !== 0 && Math.sign(dx) !== preferSide && Math.abs(dx) > 0.2 ? 60 : 0;
        const cost = dist + sidePenalty + (Math.abs(dy) > 0.9 ? 8 : 0);
        if (!best || cost < best.cost) best = { cost, box, leader };
      }
      if (best && best.cost <= dist + 30) break;
    }
    if (!best) {
      const bx = mx + MARKER_R + 6;
      best = { box: [bx, my - lineH / 2, bx + w, my + lineH / 2], leader: null };
    }
    boxes.push(best.box);
    if (best.leader) leaders.push(best.leader);
    return { text, ...best };
  });
  return (
    <g>
      {placed.map((p) =>
        p.leader ? (
          <line
            key={`l-${p.text}`}
            x1={p.leader[0][0]}
            y1={p.leader[0][1]}
            x2={p.leader[1][0]}
            y2={p.leader[1][1]}
            stroke={MUTED}
            strokeWidth={1.2}
          />
        ) : null,
      )}
      {placed.map((p) => (
        <text
          key={p.text}
          x={p.box[0]}
          y={p.box[1] + lineH / 2}
          dominantBaseline="central"
          fontSize={fontSize}
          fontWeight={500}
          fontFamily={FONT}
          fill={t.ink}
        >
          {p.text}
        </text>
      ))}
      <text
        x={left + width - 12}
        y={top + 17}
        textAnchor="end"
        dominantBaseline="central"
        fontSize={14}
        fontStyle="italic"
        fontFamily={FONT}
        fill={t.inkSoft}
      >
        {NOTE}
      </text>
    </g>
  );
}

// Phase names sit in one row between the time axis and its title
function PhaseNames() {
  const xScale = useXScale() as any;
  const { top, height } = useDrawingArea();
  return (
    <g>
      {PHASES.map((name, i) => (
        <text
          key={name}
          x={(xScale(phaseEdges[i]) + xScale(phaseEdges[i + 1])) / 2}
          y={top + height + 24}
          textAnchor="middle"
          dominantBaseline="central"
          fontSize={16}
          fontWeight={600}
          fontFamily={FONT}
          fill={t.inkSoft}
        >
          {name}
        </text>
      ))}
    </g>
  );
}

const TITLE = "curve-hype-maturity · javascript · muix · anyplot.ai";
const HEADER_H = 64;
const LEGEND_H = 48;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  return (
    <div style={{ width, height, display: "flex", flexDirection: "column", fontFamily: FONT }}>
      <div style={{ height: HEADER_H, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "flex-end" }}>
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft, marginTop: 4 }}>Expected maturity of shop-floor technologies</div>
      </div>
      <ChartsDataProvider
        width={width}
        height={height - HEADER_H - LEGEND_H}
        skipAnimation
        margin={{ top: 16, right: 40, bottom: 8, left: 16 }}
        xAxis={[
          {
            id: "time",
            scaleType: "linear",
            data: curveX,
            min: xMin,
            max: xMax,
            label: "Time",
            height: 76,
            disableTicks: true,
            valueFormatter: () => "",
            labelStyle: { fontSize: 17, fontWeight: 600 },
          },
        ]}
        yAxis={[
          {
            id: "expect",
            min: 0,
            max: yMax,
            label: "Expectations",
            width: 44,
            disableTicks: true,
            valueFormatter: () => "",
            labelStyle: { fontSize: 17, fontWeight: 600 },
          },
        ]}
        series={[
          { type: "line", id: "curve", data: curveY, color: t.ink, showMark: false, curve: "linear" },
          ...classes.map((c, i) => ({
            type: "scatter" as const,
            id: c,
            label: c,
            color: classColor(i),
            markerSize: MARKER_R,
            labelMarkType: legendMark(SHAPES[i % SHAPES.length]),
            data: points
              .filter((d) => String(d[YEARS]) === c)
              .map((d, j) => ({ id: `${c}-${j}`, x: d[POSITION], y: hype(d[POSITION]) })),
          })),
        ]}
      >
        <div style={{ height: LEGEND_H, display: "flex", alignItems: "center", justifyContent: "center", gap: 14 }}>
          <span style={{ fontSize: 15, fontWeight: 600, color: t.ink }}>{YEARS}</span>
          <ChartsLegend direction="horizontal" sx={{ fontSize: 15, color: t.ink, gap: 3 }} />
        </div>
        <ChartsSurface
          sx={{
            "& .MuiLineChart-line": { strokeWidth: 3.5 },
            "& .MuiChartsAxis-line": { stroke: t.inkSoft },
            "& .MuiChartsAxis-label": { fill: t.ink },
          }}
        >
          {PHASE_LIMITS.filter((v) => v > xMin && v < xMax).map((v) => (
            <ChartsReferenceLine key={v} x={v} lineStyle={{ stroke: MUTED, strokeWidth: 1.4 }} />
          ))}
          <LinePlot />
          <TechnologyLabels />
          <ScatterPlot slots={{ marker: ShapeMarker }} />
          <ChartsXAxis />
          <ChartsYAxis />
          <PhaseNames />
        </ChartsSurface>
      </ChartsDataProvider>
    </div>
  );
}
