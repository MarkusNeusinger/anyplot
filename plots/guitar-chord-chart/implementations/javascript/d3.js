// anyplot.ai
// guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const isLight = window.ANYPLOT_THEME !== "dark";
const darkInk = isLight ? t.ink : t.pageBg;
const lightInk = isLight ? t.pageBg : t.ink;

// Constants
const N_STRINGS = 6; // string 6 is the low E string, string 1 the high E string
const N_FRETS = 5; // frets shown in every diagram
const FINGER_NAMES = { 1: "index", 2: "middle", 3: "ring", 4: "little" };

// Text on a dot takes the theme ink that contrasts more with the dot's fill
const luminance = (hex) => {
  const c = d3.rgb(hex);
  const lin = (v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
  return 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
};
const inkOn = (hex) => (luminance(hex) > 0.18 ? darkInk : lightInk);

// Columns: set these to your data's column names
const CHORD = "Chord"; // role: chord
const STRING = "String"; // role: string
const FRET = "Fret"; // role: fret
const FINGER = "Finger"; // role: finger

// Data: replace this block with your own records, one object per row
// Chord sheet of a beginner guitar course: open chords first, then the first barre shapes.
// Frets and fingers run from string 6 to string 1; -1 is a string that is not played.
const shapes = [
  ["C", [-1, 3, 2, 0, 1, 0], [null, 3, 2, null, 1, null]],
  ["G", [3, 2, 0, 0, 0, 3], [2, 1, null, null, null, 3]],
  ["D", [-1, -1, 0, 2, 3, 2], [null, null, null, 1, 3, 2]],
  ["A", [-1, 0, 2, 2, 2, 0], [null, null, 1, 2, 3, null]],
  ["E", [0, 2, 2, 1, 0, 0], [null, 2, 3, 1, null, null]],
  ["Am", [-1, 0, 2, 2, 1, 0], [null, null, 2, 3, 1, null]],
  ["Em", [0, 2, 2, 0, 0, 0], [null, 2, 3, null, null, null]],
  ["Dm", [-1, -1, 0, 2, 3, 1], [null, null, null, 2, 3, 1]],
  ["B7", [-1, 2, 1, 2, 0, 2], [null, 2, 1, 3, null, 4]],
  ["F", [1, 3, 3, 2, 1, 1], [1, 3, 4, 2, 1, 1]],
  ["Bm", [-1, 2, 4, 4, 3, 2], [null, 1, 3, 4, 2, 1]],
  ["A (barre)", [5, 7, 7, 6, 5, 5], [1, 3, 4, 2, 1, 1]],
];
const data = shapes.flatMap(([chord, frets, fingers]) =>
  frets.map((fret, i) => ({ [CHORD]: chord, [STRING]: N_STRINGS - i, [FRET]: fret, [FINGER]: fingers[i] })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CHORD] != null && d[STRING] != null && d[FRET] != null);
const chords = [...new Set(rows.map((d) => d[CHORD]))];
const fingerColor = (f) => (FINGER_NAMES[f] ? t.palette[f - 1] : t.inkSoft);

// Layout: the column count that gives the largest diagrams
const margin = { top: 96, right: 40, bottom: 92, left: 40 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const layouts = d3.range(1, chords.length + 1).map((cols) => {
  const nRows = Math.ceil(chords.length / cols);
  const cw = iw / cols;
  const ch = ih / nRows;
  return { cols, cw, ch, gap: Math.min((ch - 84) / N_FRETS, (cw - 96) / (0.74 * (N_STRINGS - 1))) };
});
const layout = d3.greatest(layouts, (l) => l.gap);
const fretGap = Math.min(layout.gap, 62);
const stringGap = 0.74 * fretGap;
const gridW = stringGap * (N_STRINGS - 1);
const gridH = fretGap * N_FRETS;
const dotR = Math.min(stringGap, fretGap) * 0.4;
const markR = Math.min(stringGap * 0.3, 11);
const blockH = 84 + gridH;

// One record per diagram: position, first fret, barres
const diagrams = chords.map((chord, i) => {
  const strings = rows.filter((d) => d[CHORD] === chord);
  const pressed = strings.filter((d) => d[FRET] > 0);
  const maxFret = d3.max(pressed, (d) => d[FRET]) ?? 0;
  const base = maxFret <= N_FRETS ? 1 : d3.min(pressed, (d) => d[FRET]);
  const groups = d3.groups(
    pressed.filter((d) => d[FINGER] != null),
    (d) => d[FINGER],
    (d) => d[FRET],
  );
  const barres = groups.flatMap(([finger, byFret]) =>
    byFret
      .filter(([, members]) => members.length > 1)
      .map(([fret, members]) => ({ finger, fret, members, hi: d3.max(members, (d) => d[STRING]), lo: d3.min(members, (d) => d[STRING]) })),
  );
  const inBarre = new Set(barres.flatMap((b) => b.members));
  return {
    chord,
    base,
    atNut: base === 1,
    x0: margin.left + (i % layout.cols) * layout.cw + (layout.cw - gridW) / 2,
    y0: margin.top + Math.floor(i / layout.cols) * layout.ch + (layout.ch - blockH) / 2 + 72,
    strings,
    dots: pressed.filter((d) => !inBarre.has(d)),
    barres,
  };
});
const sx = (dg, s) => dg.x0 + (N_STRINGS - s) * stringGap;
const fy = (dg, fret) => dg.y0 + (fret - dg.base + 0.5) * fretGap;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const panel = svg
  .selectAll("g.diagram")
  .data(diagrams)
  .join("g")
  .attr("class", "diagram");

// Chord names
panel
  .append("text")
  .attr("x", (dg) => dg.x0 + gridW / 2)
  .attr("y", (dg) => dg.y0 - 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text((dg) => dg.chord);

// Strings (vertical) and frets (horizontal)
panel
  .selectAll("line.string")
  .data((dg) => d3.range(N_STRINGS, 0, -1).map((s) => ({ dg, s })))
  .join("line")
  .attr("x1", (d) => sx(d.dg, d.s))
  .attr("x2", (d) => sx(d.dg, d.s))
  .attr("y1", (d) => d.dg.y0)
  .attr("y2", (d) => d.dg.y0 + gridH)
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.6);
panel
  .selectAll("line.fret")
  .data((dg) => d3.range(1, N_FRETS + 1).map((k) => ({ dg, k })))
  .join("line")
  .attr("x1", (d) => d.dg.x0)
  .attr("x2", (d) => d.dg.x0 + gridW)
  .attr("y1", (d) => d.dg.y0 + d.k * fretGap)
  .attr("y2", (d) => d.dg.y0 + d.k * fretGap)
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.6);

// Top line: a thick nut from the first fret, otherwise a thin line and the starting fret
panel
  .append("line")
  .attr("x1", (dg) => dg.x0 - (dg.atNut ? 0.8 : 0))
  .attr("x2", (dg) => dg.x0 + gridW + (dg.atNut ? 0.8 : 0))
  .attr("y1", (dg) => dg.y0 - (dg.atNut ? 3 : 0))
  .attr("y2", (dg) => dg.y0 - (dg.atNut ? 3 : 0))
  .attr("stroke", t.ink)
  .attr("stroke-width", (dg) => (dg.atNut ? 7 : 1.6));
panel
  .filter((dg) => !dg.atNut)
  .append("text")
  .attr("x", (dg) => dg.x0 - dotR - 10)
  .attr("y", (dg) => dg.y0 + fretGap / 2)
  .attr("text-anchor", "end")
  .attr("dominant-baseline", "central")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((dg) => `${dg.base} fr`);

// Open strings (hollow circle) and strings not played (cross) above the top line
const markY = (dg) => dg.y0 - 14 - markR - (dg.atNut ? 3 : 0);
panel
  .selectAll("circle.open")
  .data((dg) => dg.strings.filter((d) => d[FRET] === 0).map((d) => ({ dg, d })))
  .join("circle")
  .attr("cx", (m) => sx(m.dg, m.d[STRING]))
  .attr("cy", (m) => markY(m.dg))
  .attr("r", markR)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2);
panel
  .selectAll("path.mute")
  .data((dg) => dg.strings.filter((d) => d[FRET] < 0).map((d) => ({ dg, d })))
  .join("path")
  .attr("d", (m) => {
    const cx = sx(m.dg, m.d[STRING]);
    const cy = markY(m.dg);
    const a = markR * 0.85;
    return `M${cx - a},${cy - a}L${cx + a},${cy + a}M${cx - a},${cy + a}L${cx + a},${cy - a}`;
  })
  .attr("stroke", t.ink)
  .attr("stroke-width", 2.4)
  .attr("stroke-linecap", "round");

// Barres: one round-ended bar from the first to the last string the finger presses
const barreMarks = panel
  .selectAll("g.barre")
  .data((dg) => dg.barres.map((b) => ({ dg, b })))
  .join("g");
barreMarks
  .append("rect")
  .attr("x", (m) => sx(m.dg, m.b.hi) - dotR)
  .attr("y", (m) => fy(m.dg, m.b.fret) - dotR)
  .attr("width", (m) => sx(m.dg, m.b.lo) - sx(m.dg, m.b.hi) + 2 * dotR)
  .attr("height", 2 * dotR)
  .attr("rx", dotR)
  .attr("fill", (m) => fingerColor(m.b.finger));
barreMarks
  .append("text")
  .attr("x", (m) => (sx(m.dg, m.b.hi) + sx(m.dg, m.b.lo)) / 2)
  .attr("y", (m) => fy(m.dg, m.b.fret))
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .attr("fill", (m) => inkOn(fingerColor(m.b.finger)))
  .style("font-size", "16px")
  .style("font-weight", "700")
  .text((m) => m.b.finger);

// Finger dots, centered on their string in the middle of their fret space
const dotMarks = panel
  .selectAll("g.dot")
  .data((dg) => dg.dots.map((d) => ({ dg, d })))
  .join("g");
dotMarks
  .append("circle")
  .attr("cx", (m) => sx(m.dg, m.d[STRING]))
  .attr("cy", (m) => fy(m.dg, m.d[FRET]))
  .attr("r", dotR)
  .attr("fill", (m) => fingerColor(m.d[FINGER]));
dotMarks
  .append("text")
  .attr("x", (m) => sx(m.dg, m.d[STRING]))
  .attr("y", (m) => fy(m.dg, m.d[FRET]))
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .attr("fill", (m) => inkOn(fingerColor(m.d[FINGER])))
  .style("font-size", "16px")
  .style("font-weight", "700")
  .text((m) => m.d[FINGER] ?? "");

// Key: the four fingers, the hollow circle and the cross
const keyItems = [
  ...Object.entries(FINGER_NAMES).map(([f, name]) => ({ kind: "finger", f: +f, label: `${name} finger` })),
  { kind: "open", label: "open string" },
  { kind: "mute", label: "string not played" },
];
const slotW = 200;
const keyX0 = (width - slotW * keyItems.length) / 2;
const keyY = height - 44;
const key = svg
  .append("g")
  .selectAll("g")
  .data(keyItems)
  .join("g")
  .attr("transform", (k, i) => `translate(${keyX0 + i * slotW + 20},${keyY})`);
key
  .filter((k) => k.kind === "finger")
  .append("circle")
  .attr("r", 15)
  .attr("fill", (k) => fingerColor(k.f));
key
  .filter((k) => k.kind === "finger")
  .append("text")
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .attr("fill", (k) => inkOn(fingerColor(k.f)))
  .style("font-size", "16px")
  .style("font-weight", "700")
  .text((k) => k.f);
key
  .filter((k) => k.kind === "open")
  .append("circle")
  .attr("r", 10)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2);
key
  .filter((k) => k.kind === "mute")
  .append("path")
  .attr("d", "M-9,-9L9,9M-9,9L9,-9")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2.4)
  .attr("stroke-linecap", "round");
key
  .append("text")
  .attr("x", 26)
  .attr("dominant-baseline", "central")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((k) => k.label);

// Title and subtitle
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 42)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("guitar-chord-chart · javascript · d3 · anyplot.ai");
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Chord sheet of a beginner guitar course: open chords and the first barre shapes · numbers name the fretting finger");
