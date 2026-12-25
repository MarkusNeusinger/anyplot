// anyplot.ai
// guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-25
//# anyplot-orientation: landscape
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { useXScale, useYScale } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { getContrastRatio } from "@mui/material/styles";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "guitar-chord-chart · javascript · muix · anyplot.ai";
const SONG = "Chords of “Redshift”, an invented song for a planetarium night";
const FRETS = 4; // frets per diagram, the same in every diagram
const OPEN_MIDI: Record<number, number> = { 6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64 }; // standard tuning E2 A2 D3 G3 B3 E4
const STRINGS = Object.keys(OPEN_MIDI).map(Number).sort((a, b) => b - a); // 6 (low E) on the left
const FINGER_NAMES: Record<number, string> = { 1: "index", 2: "middle", 3: "ring", 4: "little" };
const FINGER_COLOR = (f: number | null) => (f != null && t.palette[f - 1]) || t.ink; // same Imprint color per finger everywhere
const OPEN_MARK = "◯";
const MUTED_MARK = "✕";
const DOT_R = 16;
const BARRE_W = 30;
const HEADER_H = 84;
const KEY_H = 56;
const COLS = 4;

// Letters and pitch classes for spelling a note the way its chord spells it
const LETTERS = "CDEFGAB";
const NATURAL_PC = [0, 2, 4, 5, 7, 9, 11];
const LETTER_STEP = [0, 1, 1, 2, 2, 3, 4, 4, 4, 5, 6, 6]; // semitones above the root -> letters above it
const ACCIDENTAL: Record<string, number> = { "♯": 1, "#": 1, "♭": -1, b: -1 };
const SIGN: Record<number, string> = { [-2]: "♭♭", [-1]: "♭", 0: "", 1: "♯", 2: "♯♯" };
const spellNote = (midi: number, chordName: string) => {
  const m = /^([A-G])([♯♭#b]?)/.exec(chordName) ?? ["C", "C", ""];
  const rootLetter = LETTERS.indexOf(m[1]);
  const rootPc = (NATURAL_PC[rootLetter] + (ACCIDENTAL[m[2]] ?? 0) + 12) % 12;
  const letter = (rootLetter + LETTER_STEP[(((midi - rootPc) % 12) + 12) % 12]) % 7;
  const acc = ((((midi - NATURAL_PC[letter]) % 12) + 18) % 12) - 6;
  return `${LETTERS[letter]}${SIGN[acc] ?? ""}${Math.floor((midi - acc) / 12) - 1}`;
};
// The finger number takes whichever page ink contrasts more with its dot's fill
const labelInk = (fill: string) =>
  getContrastRatio(fill, t.ink) >= getContrastRatio(fill, t.pageBg) ? t.ink : t.pageBg;

// Columns: set these to your data's column names
const CHORD = "Chord"; // role: chord
const STRING = "String"; // role: string
const FRET = "Fret"; // role: fret
const FINGER = "Finger"; // role: finger

// Data: replace this block with your own records, one object per string and chord
// (fret 0 = open, -1 = not played, finger null where no finger presses)
const shapes: [string, (number | null)[], (number | null)[]][] = [
  ["Em", [0, 2, 2, 0, 0, 0], [null, 2, 3, null, null, null]],
  ["G", [3, 2, 0, 0, 0, 3], [2, 1, null, null, null, 3]],
  ["D", [-1, -1, 0, 2, 3, 2], [null, null, null, 1, 3, 2]],
  ["C", [-1, 3, 2, 0, 1, 0], [null, 3, 2, null, 1, null]],
  ["Am", [-1, 0, 2, 2, 1, 0], [null, null, 2, 3, 1, null]],
  ["B7", [-1, 2, 1, 2, 0, 2], [null, 2, 1, 3, null, 4]],
  ["F♯m", [2, 4, 4, 2, 2, 2], [1, 3, 4, 1, 1, 1]],
  ["Bm", [7, 9, 9, 7, 7, 7], [1, 3, 4, 1, 1, 1]],
];
const data = shapes.flatMap(([chord, frets, fingers]) =>
  frets.map((fret, i) => ({ [CHORD]: chord, [STRING]: 6 - i, [FRET]: fret, [FINGER]: fingers[i] })),
);

// Plot: reads only data and the constants above
const chordNames = [...new Set(data.map((d) => d[CHORD]))];
const diagrams = chordNames.map((name) => {
  const rows = data.filter((d) => d[CHORD] === name && d[STRING] != null);
  const pressed = rows.filter((d) => d[FRET] != null && d[FRET] > 0);
  const pressedFrets = pressed.map((d) => d[FRET]);
  const fromNut = pressedFrets.length === 0 || Math.max(...pressedFrets) <= FRETS;
  const base = fromNut ? 1 : Math.min(...pressedFrets);
  const yOf = (fret: number) => fret - base + 0.5; // middle of the fret's space, never on a fret line
  // A barre: one finger pressing several strings at the same fret
  const barres = [...new Set(pressed.map((d) => d[FINGER]).filter((f) => f != null))]
    .map((finger) => {
      const held = pressed.filter((d) => d[FINGER] === finger);
      const strings = held.map((d) => d[STRING]);
      return { finger, fret: held[0][FRET], lo: Math.min(...strings), hi: Math.max(...strings), count: held.length };
    })
    .filter((b) => b.count > 1);
  const barreFingers = new Set(barres.map((b) => b.finger));
  const dots = pressed.filter((d) => !barreFingers.has(d[FINGER]));
  const byString = new Map(rows.map((d) => [d[STRING], d]));
  const state = (s: number) => {
    const fret = byString.get(s)?.[FRET];
    return fret === 0 ? OPEN_MARK : fret == null || fret < 0 ? MUTED_MARK : "";
  };
  const note = (s: number) => {
    const fret = byString.get(s)?.[FRET];
    return fret != null && fret >= 0 ? spellNote(OPEN_MIDI[s] + fret, name) : "";
  };
  const fingersUsed = [...new Set(dots.map((d) => d[FINGER]))];
  const series = [
    ...barres.map((b) => ({
      type: "line" as const,
      id: `barre-${b.finger}`,
      xAxisId: `barre-${b.finger}`,
      color: FINGER_COLOR(b.finger),
      data: [yOf(b.fret), yOf(b.fret)],
      label: `${b.finger} ${FINGER_NAMES[b.finger] ?? ""} (barre)`,
    })),
    ...fingersUsed.map((f) => ({
      type: "scatter" as const,
      id: `finger-${f ?? "none"}`,
      xAxisId: "notes",
      color: FINGER_COLOR(f),
      markerSize: DOT_R,
      label: f != null ? `${f} ${FINGER_NAMES[f] ?? ""}` : "pressed",
      data: dots.filter((d) => d[FINGER] === f).map((d) => ({ x: d[STRING], y: yOf(d[FRET]) })),
    })),
  ];
  const labels = [
    ...dots.filter((d) => d[FINGER] != null).map((d) => ({ x: d[STRING], y: yOf(d[FRET]), finger: d[FINGER] })),
    ...barres.map((b) => ({ x: (b.lo + b.hi) / 2, y: yOf(b.fret), finger: b.finger })),
  ];
  return { name, fromNut, base, state, note, series, labels, barres };
});

// Finger numbers on the dots and once on each barre
function FingerNumbers({ labels }: { labels: { x: number; y: number; finger: number }[] }) {
  const xScale = useXScale("notes");
  const yScale = useYScale();
  return (
    <g>
      {labels.map((l) => (
        <text
          key={`${l.x}-${l.y}`}
          x={xScale(l.x)}
          y={yScale(l.y)}
          textAnchor="middle"
          dominantBaseline="central"
          fontSize={17}
          fontWeight={700}
          fill={labelInk(FINGER_COLOR(l.finger))}
        >
          {l.finger}
        </text>
      ))}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const rowsN = Math.ceil(diagrams.length / COLS);
  const cellW = width / COLS;
  const cellH = (height - HEADER_H - KEY_H) / rowsN;
  const nameH = 34;
  const chartW = Math.min(cellW - 30, 370);
  const sideW = 72; // fret label band on the left, mirrored on the right so the grid stays centered
  const chartH = cellH - nameH;
  const xConfig = {
    scaleType: "linear" as const,
    data: STRINGS,
    min: Math.min(...STRINGS),
    max: Math.max(...STRINGS),
    reverse: true,
    tickInterval: STRINGS,
    tickLabelInterval: () => true,
    disableLine: true,
    tickSize: 10, // invisible ticks (see sx) that hold the labels clear of the grid
  };
  // A barre's line ends move in by half its width, so the rounded caps end on its outer strings
  const capInset = (BARRE_W / 2 / (chartW - 2 * sideW)) * (Math.max(...STRINGS) - Math.min(...STRINGS));
  const barreAxes = (barres: { finger: number; lo: number; hi: number }[]) =>
    barres.map((b) => ({ ...xConfig, id: `barre-${b.finger}`, position: "none" as const, data: [b.hi - capInset, b.lo + capInset] }));

  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: HEADER_H, px: "40px", pt: "18px", boxSizing: "border-box" }}>
        <Typography sx={{ color: t.ink, fontSize: "22px", fontWeight: 600, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ color: t.inkSoft, fontSize: "16px", lineHeight: 1.2, mt: "8px" }}>
          {`${SONG} · ${diagrams.length} chords · sounding notes below each string`}
        </Typography>
      </Box>
      <Box sx={{ display: "grid", gridTemplateColumns: `repeat(${COLS}, ${cellW}px)`, gridAutoRows: `${cellH}px` }}>
        {diagrams.map((dg) => (
          <Box key={dg.name} sx={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
            <Typography sx={{ height: nameH, color: t.ink, fontSize: "24px", fontWeight: 700, lineHeight: `${nameH}px` }}>
              {dg.name}
            </Typography>
            <ChartsContainer
              width={chartW}
              height={chartH}
              skipAnimation
              margin={{ top: 4, right: sideW, bottom: 8, left: 0 }}
              xAxis={[
                {
                  ...xConfig,
                  id: "notes",
                  position: "bottom",
                  height: 30,
                  valueFormatter: (v: number) => dg.note(v),
                  tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
                },
                {
                  ...xConfig,
                  id: "states",
                  position: "top",
                  height: 34,
                  valueFormatter: (v: number) => dg.state(v),
                  tickLabelStyle: { fontSize: 17, fontWeight: 700, fill: t.ink },
                },
                ...barreAxes(dg.barres),
              ]}
              yAxis={[
                {
                  id: "frets",
                  min: 0,
                  max: FRETS,
                  reverse: true,
                  width: sideW,
                  tickInterval: [0.5],
                  valueFormatter: () => (dg.fromNut ? "" : `${dg.base} fr`),
                  disableLine: true,
                  tickSize: BARRE_W / 2 + 6, // keeps "N fr" clear of a barre's rounded end
                  tickLabelStyle: { fontSize: 17, fontWeight: 600, fill: t.ink },
                },
              ]}
              series={dg.series}
              sx={{
                '& .MuiLineChart-line[data-series^="barre"]': { strokeWidth: BARRE_W, strokeLinecap: "round" },
                "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 2 },
                "& .MuiChartsAxis-root .MuiChartsAxis-tick": { stroke: "transparent" },
              }}
            >
              {STRINGS.map((s) => (
                <ChartsReferenceLine key={`s${s}`} x={s} axisId="notes" lineStyle={{ stroke: t.ink, strokeWidth: 2 }} />
              ))}
              {Array.from({ length: FRETS + 1 }, (_, k) => (
                <ChartsReferenceLine
                  key={`f${k}`}
                  y={k}
                  lineStyle={{ stroke: t.ink, strokeWidth: k === 0 && dg.fromNut ? 8 : 2, strokeLinecap: "square" }}
                />
              ))}
              <LinePlot skipAnimation />
              <ScatterPlot />
              <FingerNumbers labels={dg.labels} />
              <ChartsXAxis axisId="notes" />
              <ChartsXAxis axisId="states" />
              <ChartsYAxis axisId="frets" />
            </ChartsContainer>
          </Box>
        ))}
      </Box>
      <Box sx={{ height: KEY_H, display: "flex", alignItems: "center", justifyContent: "center", gap: "34px" }}>
        {Object.entries(FINGER_NAMES).map(([f, label]) => (
          <Box key={f} sx={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <svg width={30} height={30}>
              <circle cx={15} cy={15} r={14} fill={FINGER_COLOR(Number(f))} />
              <text x={15} y={15} textAnchor="middle" dominantBaseline="central" fontSize={15} fontWeight={700} fill={labelInk(FINGER_COLOR(Number(f)))}>
                {f}
              </text>
            </svg>
            <Typography sx={{ fontSize: 16, color: t.ink }}>{label}</Typography>
          </Box>
        ))}
        <Typography sx={{ fontSize: 16, color: t.ink }}>
          <Box component="span" sx={{ fontSize: 17, fontWeight: 700, mr: "8px" }}>{OPEN_MARK}</Box>open string
        </Typography>
        <Typography sx={{ fontSize: 16, color: t.ink }}>
          <Box component="span" sx={{ fontSize: 20, mr: "8px" }}>{MUTED_MARK}</Box>string not played
        </Typography>
      </Box>
    </Box>
  );
}
