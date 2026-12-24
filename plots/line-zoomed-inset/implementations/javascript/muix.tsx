// anyplot.ai
// line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
import { LineChart } from "@mui/x-charts/LineChart";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;
// Imprint "muted" anchor: frame, connectors and inset border share it, no data line has it
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
const WINDOW_SHARE = 0.1; // the magnified window spans this share of the x range, centred on the loudest moment
const ROOM_SHARE = 0.95; // extra room below the data, as a share of its y span, that holds the inset

// Columns: set these to your data's column names
const TIME = "Time (s)"; // role: x
const LOUDNESS = "Momentary loudness (LUFS)"; // role: y
const MASTER = "Mastering chain"; // role: series

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 7;
  const rand = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
  // song envelope as [time s, level LUFS] knots: intro, verse, chorus, verse, chorus, bridge, final chorus, outro
  const knots = [[0, -22], [12, -21], [16, -15], [44, -14.5], [48, -10], [76, -10.2], [80, -14.5], [102, -14], [106, -9.4],
    [134, -9.6], [138, -16], [158, -15.5], [162, -8.2], [210, -8], [214, -12], [226, -19], [240, -24]];
  const chains = [["Analog chain", -0.36], ["Hybrid chain", 0.02], ["Digital chain", 0.3]];
  const rows = [];
  let wiggle = 0;
  for (let i = 0; i <= 600; i++) {
    const s = +(i * 0.4).toFixed(1);
    const k = Math.max(1, knots.findIndex(([at]) => at >= s));
    const [[s0, l0], [s1, l1]] = [knots[k - 1], knots[k]];
    const level = l0 + ((l1 - l0) * (s - s0)) / (s1 - s0);
    wiggle = 0.8 * wiggle + 0.45 * (rand() - 0.5); // the same mix underlies all three masters
    const shared = wiggle + 0.35 * Math.sin(s * 2.1) + 0.2 * Math.sin(s * 5.3);
    const push = Math.max(0, level + 14) / 6; // the chains differ only where the limiter works
    for (const [name, gain] of chains) {
      rows.push({ [TIME]: s, [LOUDNESS]: +(level + shared + gain * push + 0.04 * (rand() - 0.5)).toFixed(2), [MASTER]: name });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[TIME] != null && d[LOUDNESS] != null);
const groups = [...new Set(data.map((d) => d[MASTER]))];
const xs = [...new Set(valid.map((d) => d[TIME]))].sort((a, b) => a - b);
const xMin = xs[0];
const xMax = xs[xs.length - 1];
const ys = valid.map((d) => d[LOUDNESS]);
const yMin = Math.min(...ys);
const yMax = Math.max(...ys);
const ySpan = yMax - yMin || 1;

// the window: centred on the loudest row, kept inside the data, y limits from the rows inside it
const peak = valid.reduce((a, b) => (b[LOUDNESS] > a[LOUDNESS] ? b : a));
const winWidth = (xMax - xMin) * WINDOW_SHARE;
const winX0 = Math.min(Math.max(peak[TIME] - winWidth / 2, xMin), xMax - winWidth);
const winX1 = winX0 + winWidth;
const inWindow = valid.filter((d) => d[TIME] >= winX0 && d[TIME] <= winX1).map((d) => d[LOUDNESS]);
const winPad = (Math.max(...inWindow) - Math.min(...inWindow)) * 0.08 || ySpan * 0.02;
const winY0 = Math.min(...inWindow) - winPad;
const winY1 = Math.max(...inWindow) + winPad;

// the main axes leave a margin where the window reaches the end of the data, so all four frame sides show
const xPad = (xMax - xMin) * 0.012;
const mainX0 = winX0 <= xMin ? xMin - xPad : xMin;
const mainX1 = winX1 >= xMax ? xMax + xPad : xMax;
const mainY0 = yMin - ySpan * ROOM_SHARE;
const mainY1 = yMax + ySpan * 0.06;

const series = groups.map((g, i) => {
  const byX = new Map(data.filter((d) => d[MASTER] === g).map((d) => [d[TIME], d[LOUDNESS]]));
  return { id: `s${i}`, label: g, data: xs.map((x) => byX.get(x) ?? null), showMark: false, curve: "linear" as const };
});
const decimals = (span: number) => Math.max(0, Math.ceil(-Math.log10(span / 5)));

const TITLE = "Loudness of Three Masters · line-zoomed-inset · javascript · muix · anyplot.ai";
const TITLE_PX = Math.round(22 * Math.min(1, 67 / TITLE.length));
const TITLE_BAND = 48;
const LEGEND_BAND = groups.length > 1 ? 44 : 0;
const INSET_Y_BAND = 62;
const INSET_X_BAND = 32;
const lineSx = { "& .MuiLineChart-line": { strokeWidth: 3 } };

// a layer of the main chart: the frame, the two connectors and the inset, placed with the chart's own scales
function ZoomInset() {
  const xScale = useXScale();
  const yScale = useYScale();
  const area = useDrawingArea();
  const fx0 = xScale(winX0);
  const fx1 = xScale(winX1);
  const fy0 = yScale(winY1);
  const fy1 = yScale(winY0);
  // inset plot box: half the plot width, centred, in the room below the lowest data value
  const boxTop = yScale(yMin) + 34;
  const boxH = area.top + area.height - 14 - INSET_X_BAND - boxTop;
  const boxW = area.width * 0.5;
  const boxX = area.left + (area.width - boxW) / 2;
  // matching corners: frame upper left to inset upper left, frame lower right to inset lower right
  const corners = [[fx0, fy0, boxX, boxTop], [fx1, fy1, boxX + boxW, boxTop + boxH]];
  return (
    <g>
      <rect x={fx0} y={fy0} width={fx1 - fx0} height={fy1 - fy0} fill="none" stroke={MUTED} strokeWidth={1.6} />
      <foreignObject x={boxX - INSET_Y_BAND} y={boxTop - 10} width={boxW + INSET_Y_BAND + 10} height={boxH + INSET_X_BAND + 10}>
        <div style={{ background: t.elevatedBg, width: "100%", height: "100%" }}>
          <LineChart
            width={boxW + INSET_Y_BAND + 10}
            height={boxH + INSET_X_BAND + 10}
            margin={{ top: 10, right: 10, bottom: 0, left: 0 }}
            colors={t.palette}
            skipAnimation
            hideLegend
            sx={lineSx}
            series={series}
            xAxis={[{ data: xs, min: winX0, max: winX1, height: INSET_X_BAND, tickNumber: 6, tickLabelStyle: { fontSize: 14 }, valueFormatter: (v: number) => v.toFixed(decimals(winX1 - winX0)) }]}
            yAxis={[{ min: winY0, max: winY1, width: INSET_Y_BAND, tickNumber: 5, tickLabelStyle: { fontSize: 14 }, valueFormatter: (v: number) => v.toFixed(decimals(winY1 - winY0)) }]}
          />
        </div>
      </foreignObject>
      {/* drawn after the panel so each connector ends on its inset corner */}
      {corners.map(([x1, y1, x2, y2], i) => (
        <line key={i} x1={x1} y1={y1} x2={x2} y2={y2} stroke={MUTED} strokeWidth={1.3} />
      ))}
      <rect x={boxX} y={boxTop} width={boxW} height={boxH} fill="none" stroke={MUTED} strokeWidth={1.6} />
    </g>
  );
}

export default function Chart() {
  return (
    <div style={{ width: W, height: H }}>
      <div style={{ height: TITLE_BAND, display: "flex", alignItems: "center", justifyContent: "center", color: t.ink, fontSize: TITLE_PX, fontWeight: 600 }}>
        {TITLE}
      </div>
      <LineChart
        width={W}
        height={H - TITLE_BAND - LEGEND_BAND}
        margin={{ top: 12, right: 36, bottom: 8, left: 16 }}
        colors={t.palette}
        skipAnimation
        hideLegend={groups.length < 2}
        slotProps={{ legend: { direction: "horizontal", position: { vertical: "top", horizontal: "center" }, sx: { fontSize: 16 } } }}
        sx={lineSx}
        grid={{ horizontal: true }}
        series={series}
        xAxis={[{ data: xs, min: mainX0, max: mainX1, label: TIME, height: 64, tickNumber: 12, labelStyle: { fontSize: 17 }, tickLabelStyle: { fontSize: 15 } }]}
        yAxis={[{ min: mainY0, max: mainY1, label: LOUDNESS, width: 86, tickNumber: 8, labelStyle: { fontSize: 17 }, tickLabelStyle: { fontSize: 15 }, valueFormatter: (v: number) => v.toFixed(decimals(mainY1 - mainY0)) }]}
      >
        <ZoomInset />
      </LineChart>
    </div>
  );
}
