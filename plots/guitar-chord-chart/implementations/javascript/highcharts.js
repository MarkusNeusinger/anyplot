// anyplot.ai
// guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// A cross marker for the strings that are not played (core Highcharts ships no "cross" symbol)
Highcharts.SVGRenderer.prototype.symbols.cross = (x, y, w, h) => [
  ["M", x, y], ["L", x + w, y + h], ["M", x + w, y], ["L", x, y + h],
];

// Constants
const MIN_FRETS = 4;  // frets drawn per diagram, more only when a chord spans further
const OPEN_MIDI = { 6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64 };  // standard tuning E2 A2 D3 G3 B3 E4
const FINGER_NAMES = { 1: "index", 2: "middle", 3: "ring", 4: "little" };
const LETTERS = ["C", "D", "E", "F", "G", "A", "B"];
const LETTER_PC = [0, 2, 4, 5, 7, 9, 11];
const DEGREE = [0, 1, 1, 2, 2, 3, 4, 4, 5, 5, 6, 6];  // semitones above the root → letter steps above it
const ACCIDENTAL = { "-2": "𝄫", "-1": "♭", 0: "", 1: "♯", 2: "𝄪" };

// the name of a MIDI note as the chord spells it: the letter follows the note's degree above the root
const spell = (midi, chordName) => {
  if (!Number.isInteger(midi)) return "";
  const m = /^([A-G])([♯♭]?)/.exec(chordName) ?? ["C", "C", ""];
  const rootLetter = LETTERS.indexOf(m[1]);
  const rootPc = (LETTER_PC[rootLetter] + (m[2] === "♯" ? 1 : m[2] === "♭" ? -1 : 0) + 12) % 12;
  const letter = (rootLetter + DEGREE[(midi - rootPc + 1200) % 12]) % 7;
  const acc = ((midi - LETTER_PC[letter] + 1206) % 12) - 6;
  return LETTERS[letter] + ACCIDENTAL[acc] + (Math.floor((midi - acc) / 12) - 1);
};

// dark or light text, whichever contrasts more with a fill
const textOn = (hex) => {
  const lin = (k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const lum = 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
  return (lum + 0.05) / 0.0601 >= 0.991 / (lum + 0.05) ? "#1A1A17" : "#FAF8F1";
};

// Columns: set these to your data's column names
const CHORD = "Chord";  // role: chord
const STRING = "String";  // role: string
const FRET = "Fret";  // role: fret
const FINGER = "Finger";  // role: finger

// Data: replace this block with your own records, one object per row (fret 0 open, -1 not played)
const data = [
  ["F", [1, 3, 3, 2, 1, 1], [1, 3, 4, 2, 1, 1]],
  ["B♭", [-1, 1, 3, 3, 3, 1], [null, 1, 2, 3, 4, 1]],
  ["C", [-1, 3, 2, 0, 1, 0], [null, 3, 2, null, 1, null]],
  ["C7", [-1, 3, 2, 3, 1, 0], [null, 3, 2, 4, 1, null]],
  ["Dm", [-1, -1, 0, 2, 3, 1], [null, null, null, 2, 3, 1]],
  ["Am", [-1, 0, 2, 2, 1, 0], [null, null, 2, 3, 1, null]],
  ["Gm", [3, 5, 5, 3, 3, 3], [1, 3, 4, 1, 1, 1]],
  ["Dm (barre)", [-1, 5, 7, 7, 6, 5], [null, 1, 3, 4, 2, 1]],
].flatMap(([chord, frets, fingers]) =>
  frets.map((fret, i) => ({ [CHORD]: chord, [STRING]: 6 - i, [FRET]: fret, [FINGER]: fingers[i] })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CHORD] != null && d[STRING] != null && d[FRET] != null);
const chords = [...new Set(rows.map((d) => d[CHORD]))];
const strings = [...new Set(rows.map((d) => Number(d[STRING])))].sort((a, b) => b - a);
const fingers = [...new Set(rows.map((d) => d[FINGER]).filter((f) => f != null))].sort((a, b) => a - b);

// one diagram per chord: where it starts on the neck, and the same number of frets for all
const layout = chords.map((name) => {
  const own = rows.filter((d) => d[CHORD] === name);
  const pressed = own.filter((d) => d[FRET] > 0).map((d) => d[FRET]);
  const top = pressed.length ? Math.max(...pressed) : 1;
  const low = pressed.length ? Math.min(...pressed) : 1;
  return { name, own, base: top <= MIN_FRETS ? 1 : low, span: top - low + 1 };
});
const nFrets = Math.max(MIN_FRETS, ...layout.map((c) => c.span));

// the grid of small multiples in plot-area pixels (the axes are 1:1 with the plot area)
const W = 1560;
const H = 730;
const nRows = Math.ceil(chords.length / 6);
const nCols = Math.ceil(chords.length / nRows);
const cellW = W / nCols;
const cellH = H / nRows;
const s = Math.min(cellW / 390, cellH / (110 + 60 * nFrets), 1.4);
const sGap = 44 * s;
const fGap = 56 * s;
const gridW = sGap * (strings.length - 1);
const gridH = fGap * nFrets;
const blockH = (64 + 34) * s + gridH;
const dotR = Math.min(sGap, fGap) * 0.4;

const lines = { strings: [], frets: [], nut: [] };
const labels = { names: [], fretNo: [], notes: [] };
const open = [];
const muted = [];
const dots = Object.fromEntries([...fingers, "none"].map((f) => [f, []]));
const barres = Object.fromEntries(fingers.map((f) => [f, []]));

layout.forEach((c, i) => {
  const x0 = (i % nCols) * cellW + (cellW - gridW) / 2;
  const y0 = Math.floor(i / nCols) * cellH + (cellH - blockH) / 2 + 64 * s;
  const xOf = (str) => x0 + sGap * strings.indexOf(Number(str));
  const yOf = (fret) => y0 + fGap * (fret - c.base + 0.5);
  const x1 = x0 + gridW;

  labels.names.push({ x: x0 + gridW / 2, y: y0 - 50 * s, name: c.name });
  strings.forEach((str) => lines.strings.push([xOf(str), y0], [xOf(str), y0 + gridH], null));
  for (let k = c.base === 1 ? 1 : 0; k <= nFrets; k++) lines.frets.push([x0, y0 + fGap * k], [x1, y0 + fGap * k], null);
  if (c.base === 1) lines.nut.push([x0, y0], [x1, y0], null);
  else labels.fretNo.push({ x: x0 - dotR - 12 * s, y: yOf(c.base), name: `${c.base} fr` });

  // a barre: one finger on several strings at one fret
  const barreKeys = new Set();
  fingers.forEach((f) => {
    const held = c.own.filter((d) => d[FINGER] === f && d[FRET] > 0);
    const frets = [...new Set(held.map((d) => d[FRET]))];
    if (held.length < 2 || frets.length !== 1) return;
    const xs = held.map((d) => xOf(d[STRING]));
    const [xa, xb] = [Math.min(...xs), Math.max(...xs)];
    barres[f].push([xa, yOf(frets[0])], [xb, yOf(frets[0])], null);
    dots[f].push({ x: (xa + xb) / 2, y: yOf(frets[0]), chord: c.name, barre: true, finger: f, marker: { lineWidth: 0 } });
    held.forEach((d) => barreKeys.add(d[STRING]));
  });

  c.own.forEach((d) => {
    const x = xOf(d[STRING]);
    if (d[FRET] < 0) {
      muted.push({ x, y: y0 - 22 * s, chord: c.name, str: d[STRING] });
      return;
    }
    const note = spell(OPEN_MIDI[d[STRING]] + d[FRET], c.name);
    labels.notes.push({ x, y: y0 + gridH + 22 * s, name: note.replace(/-?\d+$/, "") });
    if (d[FRET] === 0) open.push({ x, y: y0 - 22 * s, chord: c.name, str: d[STRING], note });
    else if (!barreKeys.has(d[STRING])) {
      dots[d[FINGER] ?? "none"].push({ x, y: yOf(d[FRET]), chord: c.name, str: d[STRING], fret: d[FRET], finger: d[FINGER], note });
    }
  });
});

const lineSeries = (data, width, color) => ({
  type: "line", data, lineWidth: width, color, linecap: "round", showInLegend: false,
  enableMouseTracking: false, marker: { enabled: false }, cropThreshold: Infinity, turboThreshold: 0,
});
// a finger past the eighth Imprint colour falls back to the soft ink
const fingerColor = (i) => t.palette[i] ?? t.inkSoft;
const textSeries = (data, size, color, weight, align = "center") => ({
  type: "scatter", data, showInLegend: false, enableMouseTracking: false, marker: { enabled: false },
  dataLabels: { enabled: true, format: "{point.name}", align, verticalAlign: "middle", y: 0, crop: false, overflow: "allow",
    style: { color, fontSize: `${size}px`, fontWeight: weight, textOutline: "none" } },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" },
    margin: [96, 20, 74, 20] },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "guitar-chord-chart · javascript · highcharts · anyplot.ai", y: 30,
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: "Chords of “Raise the Roof Beam”, an invented work song in F", y: 58,
    style: { color: t.inkSoft, fontSize: "16px" } },
  xAxis: { min: 0, max: W, visible: false, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  yAxis: { min: 0, max: H, reversed: true, visible: false, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  legend: { enabled: true, align: "center", verticalAlign: "bottom", y: -8, symbolPadding: 8, itemDistance: 34,
    itemStyle: { color: t.inkSoft, fontSize: "16px", fontWeight: "400" }, itemHoverStyle: { color: t.ink } },
  tooltip: { backgroundColor: t.elevatedBg, borderColor: t.inkSoft, style: { color: t.ink, fontSize: "14px" },
    formatter() {
      const p = this.point;
      if (p.barre) return `<b>${p.chord}</b><br>barre, finger ${p.finger} (${FINGER_NAMES[p.finger] ?? "finger"})`;
      if (p.fret == null) return `<b>${p.chord}</b><br>string ${p.str}: ${p.note ? `open, ${p.note}` : "not played"}`;
      return `<b>${p.chord}</b><br>string ${p.str}, fret ${p.fret}, ${p.note}` +
        (p.finger != null ? `<br>finger ${p.finger} (${FINGER_NAMES[p.finger] ?? "finger"})` : "");
    } },
  plotOptions: { series: { animation: false, clip: false, states: { inactive: { enabled: false } } } },
  series: [
    lineSeries(lines.frets, 2, t.inkSoft),
    lineSeries(lines.strings, 2, t.ink),
    lineSeries(lines.nut, 8, t.ink),
    ...fingers.map((f, i) => ({ ...lineSeries(barres[f], 2 * dotR, fingerColor(i)), linkedTo: `finger-${f}` })),
    ...fingers.map((f, i) => ({
      id: `finger-${f}`, type: "scatter", name: `${f} ${FINGER_NAMES[f] ?? "finger"}`, data: dots[f], color: fingerColor(i),
      marker: { symbol: "circle", radius: dotR, lineWidth: 2, lineColor: t.pageBg },
      dataLabels: { enabled: true, format: `${f}`, align: "center", verticalAlign: "middle", y: 0, crop: false, overflow: "allow",
        style: { color: textOn(fingerColor(i)), fontSize: `${Math.round(dotR * 1.15)}px`, fontWeight: "700", textOutline: "none" } },
    })),
    { type: "scatter", name: "pressed", data: dots.none, color: t.ink, showInLegend: dots.none.length > 0,
      marker: { symbol: "circle", radius: dotR, lineWidth: 2, lineColor: t.pageBg } },
    { type: "scatter", name: "open string", data: open, color: t.ink,
      marker: { symbol: "circle", radius: 8 * s, lineWidth: 2.5, lineColor: t.ink, fillColor: "transparent" } },
    { type: "scatter", name: "string not played", data: muted, color: t.ink,
      marker: { symbol: "cross", radius: 7 * s, lineWidth: 3, lineColor: t.ink } },
    textSeries(labels.names, Math.round(24 * s), t.ink, "700"),
    textSeries(labels.fretNo, Math.round(16 * s), t.inkSoft, "600", "right"),
    textSeries(labels.notes, Math.round(15 * s), t.inkSoft, "400"),
  ],
});
