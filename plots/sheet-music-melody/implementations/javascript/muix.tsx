// anyplot.ai
// sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2027-01-01
//# anyplot-orientation: landscape
import Box from "@mui/material/Box";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const INK = t.ink;
const INK_SOFT = t.inkSoft;
const PAGE_BG = t.pageBg;

// Constants: the key and the meter of the tune, and how the sheet is laid out
const TUNE = "Jingle Bells (refrain)";
const ORIGIN = "James Lord Pierpont, 1857";
const KEY_FIFTHS = 1; // sharps in the key signature (G major); negative for flats
const TIME_BEATS = 4; // quarter notes per measure: 2, 3 or 4
const MEASURES_PER_STAFF = 4;
const SHARP_ORDER = [8, 5, 9, 6, 3, 7, 4]; // F5 C5 G5 D5 A4 E5 B4, in steps above E4
const FLAT_ORDER = [4, 7, 3, 6, 2, 5, 1]; // B4 E5 A4 D5 G4 C5 F4
const LETTERS = "CDEFGAB";
const SHARP_LETTERS = "FCGDAEB";
const SHARP_MARKS = "#♯"; // how a pitch may write its sharp
const FLAT_MARKS = "b♭"; // and its flat
const EIGHTH = 0.5; // note value that is beamed in pairs

// Columns: set these to your data's column names
const MEASURE = "Measure"; // role: measure
const BEAT = "Beat"; // role: beat
const PITCH = "Pitch"; // role: pitch
const DURATION = "Duration (quarter notes)"; // role: duration

// Data: replace this block with your own records, one object per row (pitch null for a rest)
const data = [
  [1, 1, "B4", 1], [1, 2, "B4", 1], [1, 3, "B4", 2],
  [2, 1, "B4", 1], [2, 2, "B4", 1], [2, 3, "B4", 2],
  [3, 1, "B4", 1], [3, 2, "D5", 1], [3, 3, "G4", 1.5], [3, 4.5, "A4", 0.5],
  [4, 1, "B4", 4],
  [5, 1, "C5", 1], [5, 2, "C5", 1], [5, 3, "C5", 1.5], [5, 4.5, "C5", 0.5],
  [6, 1, "C5", 1], [6, 2, "B4", 1], [6, 3, "B4", 1], [6, 4, "B4", 0.5], [6, 4.5, "B4", 0.5],
  [7, 1, "B4", 1], [7, 2, "A4", 1], [7, 3, "A4", 1], [7, 4, "B4", 1],
  [8, 1, "A4", 2], [8, 3, "D5", 2],
  [9, 1, "B4", 1], [9, 2, "B4", 1], [9, 3, "B4", 2],
  [10, 1, "B4", 1], [10, 2, "B4", 1], [10, 3, "B4", 2],
  [11, 1, "B4", 1], [11, 2, "D5", 1], [11, 3, "G4", 1.5], [11, 4.5, "A4", 0.5],
  [12, 1, "B4", 4],
  [13, 1, "C5", 1], [13, 2, "C5", 1], [13, 3, "C5", 1.5], [13, 4.5, "C5", 0.5],
  [14, 1, "C5", 1], [14, 2, "B4", 1], [14, 3, "B4", 1], [14, 4, "B4", 0.5], [14, 4.5, "B4", 0.5],
  [15, 1, "D5", 1], [15, 2, "D5", 1], [15, 3, "C5", 1], [15, 4, "A4", 1],
  [16, 1, "G4", 4],
].map(([m, b, p, d]) => ({ [MEASURE]: m, [BEAT]: b, [PITCH]: p, [DURATION]: d }));

// Plot: reads only data and the constants above
// Vertical unit = one step of the scale (half a line distance); the x axis uses the same unit
const SIZE = window.ANYPLOT_SIZE;
const TITLE_BAND = 64;
const CHART_H = SIZE.height - TITLE_BAND;
const HEAD_RX = 1.35;
const STAFF_PITCH = 24;

const events = data
  .filter((d) => Number.isFinite(d[MEASURE]) && Number.isFinite(d[BEAT]) && Number.isFinite(d[DURATION]) && d[DURATION] > 0)
  .map((d, i) => {
    const match = typeof d[PITCH] === "string" ? d[PITCH].trim().match(/^([A-Ga-g])([#♯b♭n♮]?)(-?\d)$/) : null;
    const dur = d[DURATION];
    const dotted = Math.abs(Math.log2(dur / 1.5) - Math.round(Math.log2(dur / 1.5))) < 1e-9;
    const base = dotted ? dur / 1.5 : 2 ** Math.round(Math.log2(dur));
    const mark = match ? match[2] : "";
    const alter = mark && SHARP_MARKS.includes(mark) ? 1 : mark && FLAT_MARKS.includes(mark) ? -1 : 0;
    const letter = match ? match[1].toUpperCase() : null;
    return {
      row: i, measure: d[MEASURE], beat: d[BEAT], dur, dotted, base, letter, alter,
      octave: match ? Number(match[3]) : null,
      pos: match ? Number(match[3]) * 7 + LETTERS.indexOf(letter) - 30 : null,
      label: match ? letter + ["♭", "", "♯"][alter + 1] + match[3] : null,
    };
  })
  .sort((a, b) => a.measure - b.measure || a.beat - b.beat);

const keyAlter = (letter) => {
  const idx = KEY_FIFTHS >= 0 ? SHARP_LETTERS.indexOf(letter) : SHARP_LETTERS.length - 1 - SHARP_LETTERS.indexOf(letter);
  return idx < Math.abs(KEY_FIFTHS) ? Math.sign(KEY_FIFTHS) : 0;
};
const lengthName = (e) =>
  (e.dotted ? "dotted " : "") + ({ 4: "whole", 2: "half", 1: "quarter", 0.5: "eighth", 0.25: "sixteenth" }[e.base] ?? `${e.base}-beat`);

const measureNumbers = [...new Set(events.map((e) => e.measure))];
const staffCount = Math.max(1, Math.ceil(measureNumbers.length / MEASURES_PER_STAFF));
const yMax = 17;
const yMin = -(staffCount - 1) * STAFF_PITCH - 9;
const ppu = CHART_H / (yMax - yMin);
const xMax = SIZE.width / ppu;
const staffLeft = 4;
const staffRight = xMax - 4;
const keyWidth = Math.abs(KEY_FIFTHS) * 2.3;

// Accidentals per measure: a sign only where a note differs from the key or an earlier sign in its measure
measureNumbers.forEach((m) => {
  const current = new Map();
  events.filter((e) => e.measure === m && e.pos !== null).forEach((e) => {
    const name = e.letter + e.octave;
    const before = current.has(name) ? current.get(name) : keyAlter(e.letter);
    e.sign = e.alter === before ? null : ["♭", "♮", "♯"][e.alter + 1];
    current.set(name, e.alter);
  });
});

// Horizontal layout: each measure gets its natural width, then every staff is stretched to the same width
const measures = measureNumbers.map((m, i) => {
  const evs = events.filter((e) => e.measure === m);
  let cursor = 2.2;
  const offsets = evs.map((e) => {
    cursor += e.sign ? 2.4 : 0;
    const x = cursor + HEAD_RX;
    cursor = x + HEAD_RX + (e.dotted ? 1.6 : 0) + 2.2 + 3.0 * Math.sqrt(e.dur);
    return x;
  });
  return { m, i, staff: Math.floor(i / MEASURES_PER_STAFF), evs, offsets, natural: cursor + 0.6 };
});

const segments = []; // { kind, x1, y1, x2, y2 } drawn as line series
const heads = [];
const rests = [];
const signs = []; // clef, key and time signatures, accidentals, dots, flags, measure numbers

for (let s = 0; s < staffCount; s += 1) {
  const y0 = -s * STAFF_PITCH;
  for (let l = 0; l <= 8; l += 2) segments.push({ kind: "staff", x1: staffLeft, y1: y0 + l, x2: staffRight, y2: y0 + l });
  signs.push({ type: "clef", x: staffLeft + 1.0, y: y0 });
  const keySigns = (KEY_FIFTHS >= 0 ? SHARP_ORDER : FLAT_ORDER).slice(0, Math.abs(KEY_FIFTHS));
  keySigns.forEach((p, k) => signs.push({ type: "acc", glyph: KEY_FIFTHS > 0 ? "♯" : "♭", x: staffLeft + 8.6 + k * 2.3, y: y0 + p }));
  let start = staffLeft + 8.2 + keyWidth + 1.2;
  if (s === 0) {
    signs.push({ type: "time", x: start + 2.2, y: y0, beats: TIME_BEATS });
    start += 5.0;
  }
  const onStaff = measures.filter((mm) => mm.staff === s);
  const scale = (staffRight - start) / onStaff.reduce((sum, mm) => sum + mm.natural, 0);
  if (onStaff.length) signs.push({ type: "number", x: staffLeft + 0.2, y: y0 + 12.5, text: String(onStaff[0].m) });
  let mx = start;
  onStaff.forEach((mm, k) => {
    const width = mm.natural * scale;
    mm.evs.forEach((e, j) => {
      e.x = mx + mm.offsets[j] * scale;
      e.y0 = y0;
    });
    mx += width;
    const last = s === staffCount - 1 && k === onStaff.length - 1;
    if (last) {
      segments.push({ kind: "bar", x1: mx - 1.6, y1: y0, x2: mx - 1.6, y2: y0 + 8 });
      segments.push({ kind: "final", x1: mx - 0.45, y1: y0, x2: mx - 0.45, y2: y0 + 8 });
    } else {
      segments.push({ kind: "bar", x1: mx, y1: y0, x2: mx, y2: y0 + 8 });
    }
  });
}

// Beams: an eighth on a whole beat and the eighth on the half beat after it share one beam
const beamed = new Set();
events.forEach((e, i) => {
  const n = events[i + 1];
  if (!n || e.pos === null || n.pos === null || e.base !== EIGHTH || n.base !== EIGHTH || e.dotted || n.dotted) return;
  if (n.measure !== e.measure || !Number.isInteger(e.beat) || Math.abs(n.beat - e.beat - EIGHTH) > 1e-9) return;
  const d1 = e.pos - 4;
  const d2 = n.pos - 4;
  const dir = Math.abs(d1) === Math.abs(d2) ? (d1 === d2 ? (d1 < 0 ? 1 : -1) : -1) : Math.abs(d1) > Math.abs(d2) ? (d1 < 0 ? 1 : -1) : d2 < 0 ? 1 : -1;
  const sx1 = e.x + dir * (HEAD_RX - 0.12);
  const sx2 = n.x + dir * (HEAD_RX - 0.12);
  const delta = Math.max(-1.5, Math.min(1.5, n.pos - e.pos));
  const a = dir > 0 ? Math.max(e.pos + 7, n.pos + 7 - delta) : Math.min(e.pos - 7, n.pos - 7 - delta);
  segments.push({ kind: "stem", x1: sx1, y1: e.y0 + e.pos, x2: sx1, y2: e.y0 + a });
  segments.push({ kind: "stem", x1: sx2, y1: n.y0 + n.pos, x2: sx2, y2: n.y0 + a + delta });
  const inset = dir > 0 ? -0.45 : 0.45;
  segments.push({ kind: "beam", x1: sx1, y1: e.y0 + a + inset, x2: sx2, y2: n.y0 + a + delta + inset });
  beamed.add(e).add(n);
});

// Heads, stems, flags, dots, ledger lines and accidentals of the notes; rests of the empty rows
events.forEach((e) => {
  if (e.x === undefined) return;
  if (e.pos === null) {
    rests.push({ x: e.x, y: e.y0 + 4, id: `r${e.row}`, e });
    if (e.dotted) signs.push({ type: "dot", x: e.x + 2.0, y: e.y0 + 5 });
    return;
  }
  heads.push({ x: e.x, y: e.y0 + e.pos, id: `n${e.row}`, e });
  const dir = e.pos < 4 ? 1 : -1;
  if (e.base < 4 && !beamed.has(e)) {
    const sx = e.x + dir * (HEAD_RX - 0.12);
    const tip = e.y0 + e.pos + dir * 7;
    segments.push({ kind: "stem", x1: sx, y1: e.y0 + e.pos, x2: sx, y2: tip });
    const flags = Math.max(0, Math.round(-Math.log2(e.base)));
    for (let f = 0; f < flags; f += 1) signs.push({ type: "flag", x: sx, y: tip - dir * f * 1.6, dir });
  }
  if (e.dotted) signs.push({ type: "dot", x: e.x + HEAD_RX + 1.0, y: e.y0 + (e.pos % 2 === 0 ? e.pos + 1 : e.pos) });
  if (e.sign) signs.push({ type: "acc", glyph: e.sign, x: e.x - HEAD_RX - 1.3, y: e.y0 + e.pos });
  for (let p = -2; p >= e.pos; p -= 2) segments.push({ kind: "ledger", x1: e.x - 1.9, y1: e.y0 + p, x2: e.x + 1.9, y2: e.y0 + p });
  for (let p = 10; p <= e.pos; p += 2) segments.push({ kind: "ledger", x1: e.x - 1.9, y1: e.y0 + p, x2: e.x + 1.9, y2: e.y0 + p });
});

// One shared x array for all line series; a null between segments breaks the line
const lineX = segments.flatMap((g) => [g.x1, g.x2, g.x2]);
const kinds = ["staff", "ledger", "bar", "stem", "final", "beam"];
const widths = { staff: 1.3, ledger: 1.6, bar: 1.6, stem: 1.7, final: 0.75 * ppu, beam: 0.9 * ppu };
const lineSeries = kinds.map((k) => ({
  type: "line",
  id: k,
  color: INK,
  curve: "linear",
  data: segments.flatMap((g) => (g.kind === k ? [g.y1, g.y2, null] : [null, null, null])),
}));
const describe = (e) => `${e.label ?? "rest"} · ${lengthName(e)} · measure ${e.measure}, beat ${e.beat}`;

// Treble clef as one smooth stroke in staff steps: the curl circles the G line (2), the top passes line 8
const CLEF = [
  [2.5, 2.0], [2.5, 2.9, 1.2, 3.1, 1.0, 2.0], [0.8, 0.5, 2.5, -0.5, 3.3, 0.6], [4.1, 1.7, 3.6, 3.7, 2.2, 4.3],
  [0.5, 5.0, 0.2, 6.7, 1.3, 8.1], [2.1, 9.2, 3.3, 10.5, 2.9, 11.9], [2.6, 12.7, 1.5, 12.2, 1.7, 10.4],
  [1.9, 7.0, 2.5, 2.0, 2.7, -2.3], [2.8, -3.7, 1.2, -4.1, 0.9, -3.0],
];

function NoteHead({ x, y, dataIndex, isHighlighted, isFaded, color, size, seriesId, ...rest }) {
  const k = Math.abs(useXScale()(1) - useXScale()(0));
  const e = heads[dataIndex].e;
  const hollow = e.base >= 2;
  const rx = (e.base >= 4 ? 1.5 : HEAD_RX) * k;
  return (
    <g transform={`translate(${x}, ${y}) rotate(${e.base >= 4 ? 0 : -22})`} {...rest}>
      <title>{describe(e)}</title>
      <ellipse rx={rx} ry={0.92 * k} fill={INK} />
      {hollow && <ellipse rx={rx * (e.base >= 4 ? 0.48 : 0.72)} ry={0.42 * k} fill={PAGE_BG} transform={`rotate(${e.base >= 4 ? -55 : -8})`} />}
    </g>
  );
}

function RestSign({ x, y, dataIndex, isHighlighted, isFaded, color, size, seriesId, ...rest }) {
  const k = Math.abs(useXScale()(1) - useXScale()(0));
  const e = rests[dataIndex].e;
  const u = (v) => (v * k).toFixed(2);
  const shape =
    e.base >= 4 ? (
      <rect x={u(-1.3)} y={u(-2)} width={u(2.6)} height={u(1)} fill={INK} />
    ) : e.base >= 2 ? (
      <rect x={u(-1.3)} y={u(-1)} width={u(2.6)} height={u(1)} fill={INK} />
    ) : e.base >= 1 ? (
      <path
        d={`M${u(-0.6)},${u(-3.2)} L${u(0.7)},${u(-1.5)} L${u(-0.4)},${u(0)} L${u(0.7)},${u(1.4)} C${u(-0.6)},${u(0.9)} ${u(-0.9)},${u(2.4)} ${u(0.1)},${u(3)}`}
        fill="none" stroke={INK} strokeWidth={u(0.55)} strokeLinejoin="round"
      />
    ) : (
      <g>
        <circle cx={u(-0.5)} cy={u(-0.9)} r={u(0.55)} fill={INK} />
        <path d={`M${u(-0.6)},${u(-0.5)} Q${u(0.3)},${u(-0.2)} ${u(0.9)},${u(-1.3)} L${u(-0.2)},${u(2.2)}`} fill="none" stroke={INK} strokeWidth={u(0.35)} />
      </g>
    );
  return (
    <g transform={`translate(${x}, ${y})`} {...rest}>
      <title>{describe(e)}</title>
      <rect x={u(-1.5)} y={u(-3.5)} width={u(3)} height={u(7)} fill="transparent" />
      {shape}
    </g>
  );
}

function NotationSigns() {
  const xs = useXScale();
  const ys = useYScale();
  const k = Math.abs(xs(1) - xs(0));
  return (
    <g fill={INK} style={{ pointerEvents: "none" }}>
      <text x={xs(staffRight)} y={ys(14)} textAnchor="end" fontSize={15} fontStyle="italic" fill={INK_SOFT} fontFamily="DejaVu Serif, Georgia, serif">
        {ORIGIN}
      </text>
      {signs.map((g, i) => {
        if (g.type === "clef") {
          const pt = (u, v) => `${xs(g.x + u).toFixed(2)},${ys(g.y + v).toFixed(2)}`;
          const d = `M${pt(...CLEF[0])}` + CLEF.slice(1).map((c) => ` C${pt(c[0], c[1])} ${pt(c[2], c[3])} ${pt(c[4], c[5])}`).join("");
          return (
            <g key={i}>
              <path d={d} fill="none" stroke={INK} strokeWidth={0.5 * k} strokeLinecap="round" />
              <circle cx={xs(g.x + 1.2)} cy={ys(g.y - 2.9)} r={0.62 * k} />
            </g>
          );
        }
        if (g.type === "time")
          return [TIME_BEATS, 4].map((n, j) => (
            <text key={`${i}-${j}`} x={xs(g.x)} y={ys(g.y + (j ? 2 : 6))} textAnchor="middle" dominantBaseline="central" fontSize={5.6 * k} fontWeight="bold" fontFamily="DejaVu Serif, Georgia, serif">
              {n}
            </text>
          ));
        if (g.type === "acc")
          return (
            <text key={i} x={xs(g.x)} y={ys(g.y + (g.glyph === "♭" ? 0.9 : 0))} textAnchor="middle" dominantBaseline="central" fontSize={4.2 * k} fontFamily="DejaVu Sans, sans-serif">
              {g.glyph}
            </text>
          );
        if (g.type === "dot") return <circle key={i} cx={xs(g.x)} cy={ys(g.y)} r={0.4 * k} />;
        if (g.type === "flag") {
          const p = (u, v) => `${xs(g.x + u).toFixed(2)},${ys(g.y - g.dir * v).toFixed(2)}`;
          return <path key={i} d={`M${p(0, 0)} C${p(0.3, 1.6)} ${p(2.5, 2.2)} ${p(1.7, 5.2)}`} fill="none" stroke={INK} strokeWidth={0.5 * k} strokeLinecap="round" />;
        }
        return (
          <text key={i} x={xs(g.x)} y={ys(g.y)} fontSize={14} fill={INK_SOFT} fontFamily="DejaVu Sans, sans-serif">
            {g.text}
          </text>
        );
      })}
    </g>
  );
}

const lineStyles = Object.fromEntries(
  kinds.map((k) => [`& .MuiLineChart-line[data-series="${k}"]`, { strokeWidth: widths[k], strokeLinecap: "butt" }]),
);

export default function Chart() {
  return (
    <Box sx={{ width: SIZE.width, height: SIZE.height }}>
      <Box sx={{ height: TITLE_BAND, display: "flex", alignItems: "flex-end", justifyContent: "center", color: INK, fontSize: 22, fontWeight: 600, fontFamily: "DejaVu Sans, sans-serif" }}>
        {`${TUNE} · sheet-music-melody · javascript · muix · anyplot.ai`}
      </Box>
      <ChartsContainer
        width={SIZE.width}
        height={CHART_H}
        margin={{ top: 0, bottom: 0, left: 0, right: 0 }}
        skipAnimation
        xAxis={[{ id: "x", scaleType: "linear", data: lineX, min: 0, max: xMax, position: "none" }]}
        yAxis={[{ id: "y", scaleType: "linear", min: yMin, max: yMax, position: "none" }]}
        series={[
          ...lineSeries,
          { type: "scatter", id: "notes", label: "Note", color: INK, data: heads.map(({ x, y, id }) => ({ x, y, id })), valueFormatter: (_v, { dataIndex }) => describe(heads[dataIndex].e) },
          { type: "scatter", id: "rests", label: "Rest", color: INK, data: rests.map(({ x, y, id }) => ({ x, y, id })), valueFormatter: (_v, { dataIndex }) => describe(rests[dataIndex].e) },
        ]}
        sx={lineStyles}
      >
        <LinePlot />
        <NotationSigns />
        <ScatterPlot slots={{ marker: (props) => (props.seriesId === "rests" ? <RestSign {...props} /> : <NoteHead {...props} />) }} />
        <ChartsTooltip trigger="item" />
      </ChartsContainer>
    </Box>
  );
}
