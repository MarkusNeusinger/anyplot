// anyplot.ai
// sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2027-01-01
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const BRAND = t.palette[0]; // Imprint palette position 1 marks the measures that repeat

// Constants: rules of treble-clef notation, true for any melody
const LETTERS = "CDEFGAB";
const SHARP_ORDER = "FCGDAEB";
const FLAT_ORDER = "BEADGCF";
const SHARP_STEPS = [8, 5, 9, 6, 3, 7, 4]; // F5 C5 G5 D5 A4 E5 B4, in half spaces above the bottom line
const FLAT_STEPS = [4, 7, 3, 6, 2, 5, 1]; // B4 E5 A4 D5 G4 C5 F4
const KEY_FIFTHS = {
  "C major": 0, "G major": 1, "D major": 2, "A major": 3, "E major": 4, "B major": 5, "F# major": 6, "C# major": 7,
  "F major": -1, "Bb major": -2, "Eb major": -3, "Ab major": -4, "Db major": -5, "Gb major": -6, "Cb major": -7,
};
const NOTE_VALUES = [[4, "whole"], [2, "half"], [1, "quarter"], [0.5, "eighth"], [0.25, "sixteenth"]];
const MEASURES_PER_STAFF = 4;
const EIGHTH = 0.5; // length of an eighth note in quarter notes: two in one beat share a beam
// The tune, its key and its time signature: constants of the chart, not columns
const TUNE = "Frère Jacques";
const ORIGIN = "Traditional, France";
const KEY = "F major";
const TIME_SIGNATURE = [4, 4]; // quarter notes per measure over the quarter note

const parsePitch = (text) => {
  const m = /^([A-G])(##|#|bb|b|♯|♭|♮)?(-?\d+)$/.exec(String(text).trim());
  if (!m) return null;
  const alter = { "#": 1, "♯": 1, "##": 2, b: -1, "♭": -1, bb: -2 }[m[2]] ?? 0;
  return { letter: m[1], alter, octave: +m[3], step: +m[3] * 7 + LETTERS.indexOf(m[1]) - 30 }; // E4 is step 0
};
const noteValue = (dur) => {
  const [base, name] = NOTE_VALUES.find(([v]) => dur >= v - 1e-9) ?? NOTE_VALUES[NOTE_VALUES.length - 1];
  return { base, name, dotted: Math.abs(dur - base * 1.5) < 1e-6 };
};
const ellipse = (cx, cy, rx, ry, deg) => {
  const a = (deg * Math.PI) / 180;
  const dx = rx * Math.cos(a);
  const dy = rx * Math.sin(a);
  return `M${cx + dx},${cy + dy}A${rx},${ry} ${deg} 1 0 ${cx - dx},${cy - dy}A${rx},${ry} ${deg} 1 0 ${cx + dx},${cy + dy}Z`;
};

// Columns: set these to your data's column names
const MEASURE = "Measure"; // role: measure
const BEAT = "Beat"; // role: beat
const PITCH = "Pitch"; // role: pitch
const DURATION = "Duration (quarter notes)"; // role: duration

// Data: replace this block with your own records, one object per row (pitch null for a rest)
const data = [
  { [MEASURE]: 1, [BEAT]: 1, [PITCH]: "F4", [DURATION]: 1 },
  { [MEASURE]: 1, [BEAT]: 2, [PITCH]: "G4", [DURATION]: 1 },
  { [MEASURE]: 1, [BEAT]: 3, [PITCH]: "A4", [DURATION]: 1 },
  { [MEASURE]: 1, [BEAT]: 4, [PITCH]: "F4", [DURATION]: 1 },
  { [MEASURE]: 2, [BEAT]: 1, [PITCH]: "F4", [DURATION]: 1 },
  { [MEASURE]: 2, [BEAT]: 2, [PITCH]: "G4", [DURATION]: 1 },
  { [MEASURE]: 2, [BEAT]: 3, [PITCH]: "A4", [DURATION]: 1 },
  { [MEASURE]: 2, [BEAT]: 4, [PITCH]: "F4", [DURATION]: 1 },
  { [MEASURE]: 3, [BEAT]: 1, [PITCH]: "A4", [DURATION]: 1 },
  { [MEASURE]: 3, [BEAT]: 2, [PITCH]: "Bb4", [DURATION]: 1 },
  { [MEASURE]: 3, [BEAT]: 3, [PITCH]: "C5", [DURATION]: 2 },
  { [MEASURE]: 4, [BEAT]: 1, [PITCH]: "A4", [DURATION]: 1 },
  { [MEASURE]: 4, [BEAT]: 2, [PITCH]: "Bb4", [DURATION]: 1 },
  { [MEASURE]: 4, [BEAT]: 3, [PITCH]: "C5", [DURATION]: 2 },
  { [MEASURE]: 5, [BEAT]: 1, [PITCH]: "C5", [DURATION]: 0.5 },
  { [MEASURE]: 5, [BEAT]: 1.5, [PITCH]: "D5", [DURATION]: 0.5 },
  { [MEASURE]: 5, [BEAT]: 2, [PITCH]: "C5", [DURATION]: 0.5 },
  { [MEASURE]: 5, [BEAT]: 2.5, [PITCH]: "Bb4", [DURATION]: 0.5 },
  { [MEASURE]: 5, [BEAT]: 3, [PITCH]: "A4", [DURATION]: 1 },
  { [MEASURE]: 5, [BEAT]: 4, [PITCH]: "F4", [DURATION]: 1 },
  { [MEASURE]: 6, [BEAT]: 1, [PITCH]: "C5", [DURATION]: 0.5 },
  { [MEASURE]: 6, [BEAT]: 1.5, [PITCH]: "D5", [DURATION]: 0.5 },
  { [MEASURE]: 6, [BEAT]: 2, [PITCH]: "C5", [DURATION]: 0.5 },
  { [MEASURE]: 6, [BEAT]: 2.5, [PITCH]: "Bb4", [DURATION]: 0.5 },
  { [MEASURE]: 6, [BEAT]: 3, [PITCH]: "A4", [DURATION]: 1 },
  { [MEASURE]: 6, [BEAT]: 4, [PITCH]: "F4", [DURATION]: 1 },
  { [MEASURE]: 7, [BEAT]: 1, [PITCH]: "F4", [DURATION]: 1 },
  { [MEASURE]: 7, [BEAT]: 2, [PITCH]: "C4", [DURATION]: 1 },
  { [MEASURE]: 7, [BEAT]: 3, [PITCH]: "F4", [DURATION]: 2 },
  { [MEASURE]: 8, [BEAT]: 1, [PITCH]: "F4", [DURATION]: 1 },
  { [MEASURE]: 8, [BEAT]: 2, [PITCH]: "C4", [DURATION]: 1 },
  { [MEASURE]: 8, [BEAT]: 3, [PITCH]: "F4", [DURATION]: 2 },
];

// Plot: reads only data and the constants above
const fmt = d3.format("~g");
const plural = new Intl.PluralRules("en");
const fifths = KEY_FIFTHS[KEY] ?? 0;
const keyAlter = Object.fromEntries([...LETTERS].map((l) => [l, 0]));
for (let i = 0; i < Math.abs(fifths); i++) keyAlter[(fifths > 0 ? SHARP_ORDER : FLAT_ORDER)[i]] = Math.sign(fifths);
const keySteps = (fifths > 0 ? SHARP_STEPS : FLAT_STEPS).slice(0, Math.abs(fifths));

// One event per drawable row: a note with a readable pitch, or a rest
const events = data
  .filter((d) => d[MEASURE] != null && d[BEAT] != null && d[DURATION] != null && +d[DURATION] > 0)
  .map((d) => {
    const isRest = d[PITCH] == null || String(d[PITCH]).trim() === "";
    return { measure: +d[MEASURE], beat: +d[BEAT], dur: +d[DURATION], isRest, pitch: isRest ? null : parsePitch(d[PITCH]) };
  })
  .filter((e) => e.isRest || e.pitch != null);
const measures = d3.groups(events, (e) => e.measure)
  .sort((a, b) => a[0] - b[0])
  .map(([number, evs]) => ({ number, evs: evs.sort((a, b) => a.beat - b.beat) }));

// Accidentals: printed only where a note differs from the key signature or from an earlier sign in its measure
const signature = (m) => m.evs.map((e) => `${e.beat}:${e.dur}:${e.isRest ? "r" : e.pitch.step * 10 + e.pitch.alter}`).join("|");
measures.forEach((m, i) => {
  m.repeats = i > 0 && signature(m) === signature(measures[i - 1]);
  const state = {};
  for (const e of m.evs) {
    e.value = noteValue(e.dur);
    if (e.isRest) continue;
    const id = `${e.pitch.letter}${e.pitch.octave}`;
    const current = state[id] ?? keyAlter[e.pitch.letter];
    e.accidental = e.pitch.alter !== current ? e.pitch.alter : null;
    state[id] = e.pitch.alter;
  }
  // Eighth notes on a whole beat and the half beat after it share one beam
  for (let k = 0; k + 1 < m.evs.length; k++) {
    const [a, b] = [m.evs[k], m.evs[k + 1]];
    const onBeat = Math.abs(a.beat - Math.round(a.beat)) < 1e-6;
    if (onBeat && !a.isRest && !b.isRest && a.dur === EIGHTH && b.dur === EIGHTH && Math.abs(b.beat - a.beat - EIGHTH) < 1e-6) {
      a.beamWith = b;
      b.beamed = true;
      k++;
    }
  }
});

// Staves: about four measures each, spread evenly
const nStaves = Math.ceil(measures.length / MEASURES_PER_STAFF);
const staves = d3.range(nStaves).map((i) => {
  const base = Math.floor(measures.length / nStaves);
  const start = i * base + Math.min(i, measures.length % nStaves);
  return measures.slice(start, start + base + (i < measures.length % nStaves ? 1 : 0));
});

// Horizontal spacing in staff spaces: longer notes take more room, not in proportion
const slotWidth = (e) => {
  const minimum = (e.accidental != null ? 1.3 : 0) + 1.35 + (e.value.dotted ? 0.75 : 0) + 0.6;
  return Math.max(1.1 + 1.45 * Math.sqrt(e.dur), minimum);
};
const measureWidth = (m) => 1.1 + d3.sum(m.evs, slotWidth);
const prefixWidth = (i) => 3.4 + keySteps.length * 1.0 + (i === 0 ? 2.6 : 0.4);
const x0 = 64;
const x1 = width - 64;
const top = 122;
const systemH = (height - top - 20) / Math.max(1, nStaves);
const widest = d3.max(staves, (st, i) => prefixWidth(i) + d3.sum(st, measureWidth)) ?? 1;
const s = Math.min(26, systemH / 13, (x1 - x0) / widest); // one staff space in px
const half = s / 2;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const ink = (m) => (m.repeats ? BRAND : t.ink);

svg.append("text").attr("x", width / 2).attr("y", 48).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text(`${TUNE} · sheet-music-melody · javascript · d3 · anyplot.ai`);
if (measures.some((m) => m.repeats)) {
  const key = svg.append("g").attr("transform", `translate(${width / 2},84)`);
  key.append("path").attr("d", ellipse(-176, -5, 7.5, 5.2, -20)).attr("fill", BRAND);
  key.append("text").attr("x", -160).attr("y", 0).attr("fill", t.inkSoft).style("font-size", "16px")
    .text("green: a measure that repeats the one before it");
}

// Treble clef, drawn as one smooth curve in staff spaces (x right, y up from the bottom line)
const CLEF = "M-0.45,-1.45C-0.8,-1.9 -0.1,-2.2 0.18,-1.75C0.38,-1.2 0.02,3.2 0.02,4.9C0.02,5.6 0.45,6.05 0.6,5.6"
  + "C0.78,5.05 0.55,4.45 0.02,3.95C-0.6,3.35 -1.05,2.6 -1.0,1.6C-0.95,0.5 0.0,-0.05 0.55,0.15"
  + "C1.12,0.35 1.18,1.6 0.6,1.9C0.1,2.15 -0.48,1.78 -0.38,1.2C-0.3,0.85 0.05,0.72 0.3,0.85";
const clefPath = (cx, bottom) => CLEF.replace(/(-?\d*\.?\d+),(-?\d*\.?\d+)/g, (_, px, py) => `${cx + px * s},${bottom - py * s}`);
const accidentalPath = (kind, x, y) => {
  if (kind > 0) {
    return `M${x - 0.18 * s},${y - 1.3 * s}V${y + 1.45 * s}M${x + 0.18 * s},${y - 1.45 * s}V${y + 1.3 * s}`
      + `M${x - 0.45 * s},${y - 0.25 * s}L${x + 0.45 * s},${y - 0.55 * s}M${x - 0.45 * s},${y + 0.55 * s}L${x + 0.45 * s},${y + 0.25 * s}`;
  }
  if (kind < 0) {
    return `M${x - 0.25 * s},${y - 1.9 * s}V${y + 0.5 * s}C${x + 0.55 * s},${y + 0.05 * s} ${x + 0.6 * s},${y - 0.75 * s} ${x - 0.25 * s},${y - 0.25 * s}`;
  }
  return `M${x - 0.2 * s},${y - 1.35 * s}V${y + 0.55 * s}L${x + 0.2 * s},${y + 0.4 * s}M${x + 0.2 * s},${y + 1.35 * s}V${y - 0.55 * s}L${x - 0.2 * s},${y - 0.4 * s}`;
};

staves.forEach((staff, i) => {
  const bottom = top + i * systemH + systemH / 2 + 1.2 * s; // y of the bottom staff line
  const yOf = (step) => bottom - step * half;
  const midY = yOf(4);
  const g = svg.append("g");

  for (let line = 0; line < 5; line++) {
    g.append("line").attr("x1", x0).attr("x2", x1).attr("y1", yOf(line * 2)).attr("y2", yOf(line * 2))
      .attr("stroke", t.ink).attr("stroke-width", Math.max(1.2, 0.07 * s));
  }
  g.append("path").attr("d", clefPath(x0 + 1.5 * s, bottom)).attr("fill", "none").attr("stroke", t.ink)
    .attr("stroke-width", 0.22 * s).attr("stroke-linecap", "round");
  g.append("circle").attr("cx", x0 + 1.05 * s).attr("cy", bottom + 1.5 * s).attr("r", 0.3 * s).attr("fill", t.ink);
  keySteps.forEach((step, k) => {
    g.append("path").attr("d", accidentalPath(Math.sign(fifths), x0 + (3.6 + k) * s, yOf(step))).attr("fill", "none")
      .attr("stroke", t.ink).attr("stroke-width", 0.13 * s);
  });
  if (i === 0) {
    TIME_SIGNATURE.forEach((num, k) => {
      g.append("text").attr("x", x0 + (3.4 + keySteps.length + 1.0) * s).attr("y", yOf(k === 0 ? 6 : 2) + 0.75 * s)
        .attr("text-anchor", "middle").attr("fill", t.ink).style("font-family", "DejaVu Serif, serif")
        .style("font-size", `${2.6 * s}px`).style("font-weight", "700").text(num);
    });
    g.append("text").attr("x", x1).attr("y", yOf(8) - 2.3 * s).attr("text-anchor", "end").attr("fill", t.inkSoft)
      .style("font-size", "16px").style("font-style", "italic").text(ORIGIN);
  }
  g.append("text").attr("x", x0).attr("y", yOf(8) - 2.3 * s).attr("fill", t.inkSoft).style("font-size", "14px")
    .text(staff[0].number);

  // Justify the measures to the staff width
  const startX = x0 + prefixWidth(i) * s;
  const stretch = (x1 - startX) / (d3.sum(staff, measureWidth) * s);
  let mx = startX;
  staff.forEach((m, k) => {
    const color = ink(m);
    const mw = measureWidth(m) * s * stretch;
    let slotX = mx + 0.9 * s * stretch;
    for (const e of m.evs) {
      const sw = slotWidth(e) * s * stretch;
      const accW = e.accidental != null ? 1.3 * s : 0;
      e.x = slotX + accW + 0.7 * s;
      e.color = color;
      const eg = g.append("g");
      const beatText = `measure ${m.number}, beat ${fmt(e.beat)}`;
      const lengthText = `${e.value.dotted ? "dotted " : ""}${e.value.name}`;
      const beatsText = `${fmt(e.dur)} ${plural.select(e.dur) === "one" ? "beat" : "beats"}`;
      if (e.isRest) {
        e.group = eg;
        const rx = e.x;
        if (e.value.base >= 4) eg.append("rect").attr("x", rx - 0.6 * s).attr("y", yOf(6)).attr("width", 1.2 * s).attr("height", 0.5 * s).attr("fill", color);
        else if (e.value.base >= 2) eg.append("rect").attr("x", rx - 0.6 * s).attr("y", yOf(4) - 0.5 * s).attr("width", 1.2 * s).attr("height", 0.5 * s).attr("fill", color);
        else if (e.value.base >= 1) {
          eg.append("path").attr("fill", "none").attr("stroke", color).attr("stroke-width", 0.3 * s).attr("stroke-linejoin", "round")
            .attr("d", `M${rx - 0.25 * s},${yOf(7)}L${rx + 0.35 * s},${yOf(5.4)}L${rx - 0.25 * s},${yOf(4)}L${rx + 0.3 * s},${yOf(2.6)}`
              + `C${rx - 0.35 * s},${yOf(2.1)} ${rx - 0.35 * s},${yOf(1.2)} ${rx + 0.15 * s},${yOf(0.9)}`);
        } else {
          eg.append("circle").attr("cx", rx - 0.3 * s).attr("cy", yOf(5.1)).attr("r", 0.26 * s).attr("fill", color);
          eg.append("path").attr("fill", "none").attr("stroke", color).attr("stroke-width", 0.16 * s).attr("stroke-linecap", "round")
            .attr("d", `M${rx - 0.3 * s},${yOf(4.8)}Q${rx + 0.15 * s},${yOf(4.7)} ${rx + 0.45 * s},${yOf(5.4)}L${rx - 0.05 * s},${yOf(1.6)}`);
        }
        if (e.value.dotted) eg.append("circle").attr("cx", rx + 0.9 * s).attr("cy", yOf(5)).attr("r", 0.17 * s).attr("fill", color);
        eg.append("title").text(`${lengthText} rest (${beatsText}) · ${beatText}`);
      } else {
        const { step } = e.pitch;
        const y = yOf(step);
        e.y = y;
        e.group = eg;
        const rx = e.value.base >= 4 ? 0.8 * s : 0.62 * s;
        for (let ls = -2; ls >= step; ls -= 2) eg.append("line").attr("x1", e.x - rx - 0.35 * s).attr("x2", e.x + rx + 0.35 * s).attr("y1", yOf(ls)).attr("y2", yOf(ls)).attr("stroke", t.ink).attr("stroke-width", 0.1 * s);
        for (let ls = 10; ls <= step; ls += 2) eg.append("line").attr("x1", e.x - rx - 0.35 * s).attr("x2", e.x + rx + 0.35 * s).attr("y1", yOf(ls)).attr("y2", yOf(ls)).attr("stroke", t.ink).attr("stroke-width", 0.1 * s);
        if (e.accidental != null) {
          eg.append("path").attr("d", accidentalPath(Math.sign(e.accidental), e.x - rx - 0.75 * s, y)).attr("fill", "none")
            .attr("stroke", color).attr("stroke-width", 0.13 * s);
        }
        const hollow = e.value.base >= 2;
        const head = ellipse(e.x, y, rx, 0.44 * s, -20);
        const hole = e.value.base >= 4 ? ellipse(e.x, y, 0.42 * s, 0.26 * s, 50) : ellipse(e.x, y, 0.46 * s, 0.2 * s, -32);
        eg.append("path").attr("d", hollow ? head + hole : head).attr("fill", color).attr("fill-rule", "evenodd");
        if (e.value.dotted) {
          const dotStep = step % 2 === 0 ? step + 1 : step;
          eg.append("circle").attr("cx", e.x + rx + 0.5 * s).attr("cy", yOf(dotStep)).attr("r", 0.17 * s).attr("fill", color);
        }
        const name = `${e.pitch.letter}${{ 1: "♯", 2: "𝄪", "-1": "♭", "-2": "𝄫" }[e.pitch.alter] ?? ""}`;
        g.append("text").attr("x", e.x).attr("y", yOf(-6.6)).attr("text-anchor", "middle").attr("fill", t.inkSoft)
          .style("font-size", `${Math.round(0.66 * s)}px`).text(name);
        eg.append("title").text(`${name}${e.pitch.octave} · ${lengthText} note (${beatsText}) · ${beatText}`);
      }
      slotX += sw;
    }

    // Stems, beams and flags
    const stemX = (e, up) => e.x + (up ? 0.57 : -0.57) * s;
    const stemEnd = (e, up) => (up ? Math.min(e.y - 3.5 * s, midY) : Math.max(e.y + 3.5 * s, midY));
    for (const e of m.evs) {
      if (e.isRest || e.value.base >= 4 || e.beamed) continue;
      if (e.beamWith) {
        const b = e.beamWith;
        const da = e.pitch.step - 4;
        const db = b.pitch.step - 4;
        const far = Math.abs(da) === Math.abs(db) ? (da === db ? da : 1) : Math.abs(da) > Math.abs(db) ? da : db;
        const up = far < 0;
        const [xa, xb] = [stemX(e, up), stemX(b, up)];
        const slope = Math.max(-0.75 * s, Math.min(0.75 * s, stemEnd(b, up) - stemEnd(e, up)));
        const ya = up ? Math.min(stemEnd(e, up), stemEnd(b, up) - slope) : Math.max(stemEnd(e, up), stemEnd(b, up) - slope);
        const th = (up ? 1 : -1) * 0.5 * s;
        for (const [n, xs, ye] of [[e, xa, ya], [b, xb, ya + slope]]) {
          n.group.append("line").attr("x1", xs).attr("x2", xs).attr("y1", n.y + (up ? -0.15 : 0.15) * s).attr("y2", ye)
            .attr("stroke", n.color).attr("stroke-width", 0.12 * s);
        }
        e.group.append("path").attr("d", `M${xa},${ya}L${xb},${ya + slope}L${xb},${ya + slope + th}L${xa},${ya + th}Z`).attr("fill", e.color);
        continue;
      }
      const up = e.pitch.step < 4;
      const sx = stemX(e, up);
      const ey = stemEnd(e, up);
      e.group.append("line").attr("x1", sx).attr("x2", sx).attr("y1", e.y + (up ? -0.15 : 0.15) * s).attr("y2", ey)
        .attr("stroke", e.color).attr("stroke-width", 0.12 * s);
      const flags = e.value.base <= 0.25 ? 2 : e.value.base <= 0.5 ? 1 : 0;
      const dir = up ? 1 : -1;
      for (let f = 0; f < flags; f++) {
        const fy = ey + dir * f * 0.9 * s;
        e.group.append("path").attr("fill", e.color)
          .attr("d", `M${sx},${fy}C${sx + 0.1 * s},${fy + dir * 1.0 * s} ${sx + 1.25 * s},${fy + dir * 1.3 * s} ${sx + 0.8 * s},${fy + dir * 2.9 * s}`
            + `C${sx + 0.95 * s},${fy + dir * 1.8 * s} ${sx + 0.25 * s},${fy + dir * 1.45 * s} ${sx},${fy + dir * 1.25 * s}Z`);
      }
    }

    // Bar lines: thin between measures, a thin and a thick line at the end of the piece
    mx += mw;
    const last = i === staves.length - 1 && k === staff.length - 1;
    const bx = last ? mx - 0.25 * s : mx;
    g.append("line").attr("x1", last ? bx - 0.55 * s : bx).attr("x2", last ? bx - 0.55 * s : bx).attr("y1", yOf(0)).attr("y2", yOf(8))
      .attr("stroke", t.ink).attr("stroke-width", 0.12 * s);
    if (last) g.append("line").attr("x1", bx).attr("x2", bx).attr("y1", yOf(0)).attr("y2", yOf(8)).attr("stroke", t.ink).attr("stroke-width", 0.5 * s);
  });
});
