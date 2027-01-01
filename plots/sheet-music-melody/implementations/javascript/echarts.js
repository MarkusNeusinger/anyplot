// anyplot.ai
// sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 89/100 | Created: 2027-01-01
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: the tune, its origin, and the key and time signature of the chart
const TUNE = "Ode to Joy";
const ORIGIN = "Ludwig van Beethoven, 1824";
const KEY = "F major";
const TIME_SIGNATURE = "4/4";
const MEASURES_PER_STAFF = 4;
const REPEAT_LABEL = "Repeats an earlier measure note for note";
const LETTERS = ["C", "D", "E", "F", "G", "A", "B"];
const SHARP_ORDER = ["F", "C", "G", "D", "A", "E", "B"];
const FLAT_ORDER = ["B", "E", "A", "D", "G", "C", "F"];
const SHARP_STEPS = [8, 5, 9, 6, 3, 7, 4]; // treble-clef places, in half line distances above E4
const FLAT_STEPS = [4, 7, 3, 6, 2, 5, 1];
const MAJOR_KEYS = { C: 0, G: 1, D: 2, A: 3, E: 4, B: 5, "F#": 6, "C#": 7, F: -1, Bb: -2, Eb: -3, Ab: -4, Db: -5, Gb: -6, Cb: -7 };
const LENGTH_NAMES = { 4: "whole", 3: "dotted half", 2: "half", 1.5: "dotted quarter", 1: "quarter", 0.75: "dotted eighth", 0.5: "eighth", 0.25: "sixteenth" };
const SIGN_TEXT = { 1: "♯", "-1": "♭", 0: "♮" };

// Glyph outlines drawn for this chart, in units of a tenth of a line distance; cy is the height of the glyph's reference point
const GLYPHS = {
  1: { w: 8, h: 29, cy: 15.2, path: "M2,2 L3,2 L3,29 L2,29 Z M5,0 L6,0 L6,27 L5,27 Z M0,11 L8,8.5 L8,11 L0,13.5 Z M0,19 L8,16.5 L8,19 L0,21.5 Z" },
  "-1": { w: 7.2, h: 30, cy: 23.5, path: "M0,0 L1.2,0 L1.2,30 L0,30 Z M1.2,21 L3,19 L5,18.2 L6.6,18.6 L7.2,20.2 L6.6,22.4 L4.5,25.5 L1.2,30 Z M1.2,27.6 L3.5,25 L5.2,22.6 L5.6,20.8 L4.8,20 L3,20.6 L1.2,22.8 Z" },
  0: { w: 7, h: 30, cy: 15, path: "M0,0 L1.2,0 L1.2,22 L0,22 Z M5.8,8 L7,8 L7,30 L5.8,30 Z M0,9 L7,7 L7,9.8 L0,11.8 Z M0,19.5 L7,17.5 L7,20.3 L0,22.3 Z" },
  quarterRest: { w: 10, h: 30, cy: 15, path: "M2.5,0 L9.5,8.5 L6,13.5 L10,21.5 L7.5,20.6 L4,21 L5.8,29 L4.6,30 L0.5,24.5 L0.8,20.6 L4,18.4 L6.2,18.8 L1.5,13 L5.2,8.6 L1.6,1.2 Z" },
  eighthRest: { w: 10, h: 20, cy: 10, path: "M0.3,2.8 L1.1,0.9 L2.8,0.4 L4.3,1.4 L5,3.2 L7,3 L9,0.6 L10,0.6 L5.5,20 L4.4,20 L8.2,4.8 L6,5.6 L3.5,5.6 L1.2,4.9 Z" },
};

// Treble clef as one smooth stroke: x in line distances from its left edge, y in half line distances above E4
const CLEF = [
  [1.05, 2.3], [0.7, 2.0], [0.9, 1.3], [1.5, 1.2], [1.9, 2.0], [1.6, 3.1], [0.8, 3.4], [0.15, 2.6], [0.1, 1.2],
  [0.9, 0.1], [1.8, 0.3], [2.15, 1.7], [1.75, 4.0], [1.0, 6.0], [0.8, 8.0], [1.0, 10.0], [1.45, 11.3], [1.8, 10.5],
  [1.55, 8.6], [1.15, 6.5], [1.15, 3.0], [1.3, -1.0], [1.3, -2.6], [0.9, -3.4], [0.4, -3.2], [0.35, -2.6],
];

// A note length as a base value and a dot: 1.5 is a dotted quarter
const noteValue = (dur) => {
  const bases = [4, 2, 1, 0.5, 0.25];
  const exact = bases.find((b) => Math.abs(dur - b) < 1e-6 || Math.abs(dur - 1.5 * b) < 1e-6);
  if (exact != null) return { base: exact, dotted: Math.abs(dur - exact) > 1e-6 };
  return { base: bases.reduce((p, c) => (Math.abs(Math.log(c / dur)) < Math.abs(Math.log(p / dur)) ? c : p)), dotted: false };
};

// An outline of a tilted ellipse around the origin, as an SVG path; reverse winding cuts a hole
const ellipsePath = (a, b, tilt, reverse) => {
  const pts = Array.from({ length: 48 }, (_, k) => {
    const th = ((reverse ? -1 : 1) * 2 * Math.PI * k) / 48;
    const x = a * Math.cos(th) * Math.cos(tilt) - b * Math.sin(th) * Math.sin(tilt);
    const y = -(a * Math.cos(th) * Math.sin(tilt) + b * Math.sin(th) * Math.cos(tilt));
    return `${x.toFixed(3)},${y.toFixed(3)}`;
  });
  return `M${pts.join(" L")} Z`;
};

// Points on a cubic Bézier curve
const cubic = (p0, p1, p2, p3, n = 14) =>
  Array.from({ length: n + 1 }, (_, k) => {
    const u = k / n;
    const v = 1 - u;
    return [0, 1].map((i) => v * v * v * p0[i] + 3 * v * v * u * p1[i] + 3 * v * u * u * p2[i] + u * u * u * p3[i]);
  });

// Columns: set these to your data's column names
const MEASURE = "Measure"; // role: measure
const BEAT = "Beat"; // role: beat
const PITCH = "Pitch"; // role: pitch
const DURATION = "Duration (quarter notes)"; // role: duration

// Data: replace this block with your own records, one object per row (pitch null for a rest)
const data = [
  [1, 1, "A4", 1], [1, 2, "A4", 1], [1, 3, "Bb4", 1], [1, 4, "C5", 1],
  [2, 1, "C5", 1], [2, 2, "Bb4", 1], [2, 3, "A4", 1], [2, 4, "G4", 1],
  [3, 1, "F4", 1], [3, 2, "F4", 1], [3, 3, "G4", 1], [3, 4, "A4", 1],
  [4, 1, "A4", 1.5], [4, 2.5, "G4", 0.5], [4, 3, "G4", 2],
  [5, 1, "A4", 1], [5, 2, "A4", 1], [5, 3, "Bb4", 1], [5, 4, "C5", 1],
  [6, 1, "C5", 1], [6, 2, "Bb4", 1], [6, 3, "A4", 1], [6, 4, "G4", 1],
  [7, 1, "F4", 1], [7, 2, "F4", 1], [7, 3, "G4", 1], [7, 4, "A4", 1],
  [8, 1, "G4", 1.5], [8, 2.5, "F4", 0.5], [8, 3, "F4", 2],
  [9, 1, "G4", 1], [9, 2, "G4", 1], [9, 3, "A4", 1], [9, 4, "F4", 1],
  [10, 1, "G4", 1], [10, 2, "A4", 0.5], [10, 2.5, "Bb4", 0.5], [10, 3, "A4", 1], [10, 4, "F4", 1],
  [11, 1, "G4", 1], [11, 2, "A4", 0.5], [11, 2.5, "Bb4", 0.5], [11, 3, "A4", 1], [11, 4, "G4", 1],
  [12, 1, "F4", 1], [12, 2, "G4", 1], [12, 3, "C4", 2],
  [13, 1, "A4", 1], [13, 2, "A4", 1], [13, 3, "Bb4", 1], [13, 4, "C5", 1],
  [14, 1, "C5", 1], [14, 2, "Bb4", 1], [14, 3, "A4", 1], [14, 4, "G4", 1],
  [15, 1, "F4", 1], [15, 2, "F4", 1], [15, 3, "G4", 1], [15, 4, "A4", 1],
  [16, 1, "G4", 1.5], [16, 2.5, "F4", 0.5], [16, 3, "F4", 2],
].map(([measure, beat, pitch, duration]) => ({ [MEASURE]: measure, [BEAT]: beat, [PITCH]: pitch, [DURATION]: duration }));

// Plot: reads only data and the constants above
const container = document.getElementById("container");
const W = container.clientWidth;
const H = container.clientHeight;
const LEFT = 60;
const RIGHT = W - 60;
const TOP = 115;
const BOTTOM = H - 22;
const INK = t.ink;
const ACCENT = t.palette[0];

// Key, time signature and the notes, read from the data
const keyFifths = MAJOR_KEYS[KEY.split(" ")[0]] ?? 0;
const keyAlter = Object.fromEntries(LETTERS.map((l) => [l, 0]));
(keyFifths > 0 ? SHARP_ORDER : FLAT_ORDER).slice(0, Math.abs(keyFifths)).forEach((l) => {
  keyAlter[l] = Math.sign(keyFifths);
});
const keySteps = (keyFifths > 0 ? SHARP_STEPS : FLAT_STEPS).slice(0, Math.abs(keyFifths));
const [timeTop, timeBottom] = TIME_SIGNATURE.split("/");

const events = data
  .filter((d) => Number.isFinite(d[MEASURE]) && Number.isFinite(d[BEAT]) && Number.isFinite(d[DURATION]) && d[DURATION] > 0)
  .map((d) => {
    const raw = d[PITCH] == null ? "" : String(d[PITCH]).trim();
    const m = raw.match(/^([A-G])(#|b|♯|♭)?(-?\d+)$/);
    const alter = m ? ({ "#": 1, "♯": 1, b: -1, "♭": -1 }[m[2]] ?? 0) : 0;
    return {
      measure: d[MEASURE],
      beat: d[BEAT],
      dur: d[DURATION],
      raw,
      rest: raw === "",
      valid: raw === "" || m != null,
      letter: m?.[1],
      alter,
      octave: m ? Number(m[3]) : 4,
      name: m ? `${m[1]}${alter ? SIGN_TEXT[alter] : ""}` : "",
      ...noteValue(d[DURATION]),
    };
  })
  .filter((e) => e.valid)
  .sort((a, b) => a.measure - b.measure || a.beat - b.beat);

// Height in half line distances above E4 from letter and octave alone; a printed sign only where the key or the measure says otherwise
let measureState = {};
events.forEach((e, i) => {
  if (i === 0 || events[i - 1].measure !== e.measure) measureState = {};
  e.step = e.rest ? 4 : (e.octave - 4) * 7 + LETTERS.indexOf(e.letter) - 2;
  e.sign = null;
  if (e.rest) return;
  const id = e.letter + e.octave;
  if ((measureState[id] ?? keyAlter[e.letter]) !== e.alter) e.sign = e.alter;
  measureState[id] = e.alter;
});

// A measure that repeats an earlier one note for note is colored
const measures = [...new Set(events.map((e) => e.measure))];
const signatures = measures.map((m) =>
  events
    .filter((e) => e.measure === m)
    .map((e) => `${e.beat}:${e.raw}:${e.dur}`)
    .join("|"),
);
const repeated = new Set(measures.filter((m, i) => signatures.indexOf(signatures[i]) < i));
events.forEach((e) => {
  e.color = repeated.has(e.measure) ? ACCENT : INK;
});

// Staves: equal width, even gaps, the line distance S fitted to the number of staves
const staffCount = Math.max(1, Math.ceil(measures.length / MEASURES_PER_STAFF));
const S = Math.min(18, (BOTTOM - TOP) / (staffCount * 10.5));
const systemHeight = (BOTTOM - TOP) / staffCount;
const staffBottom = Array.from({ length: staffCount }, (_, i) => TOP + i * systemHeight + 6 * S);
const yAt = (staff, step) => staffBottom[staff] - (step * S) / 2;
const keyStart = LEFT + 3.0 * S;
const keyEnd = keyStart + keySteps.length * 0.95 * S;
const timeX = keyEnd + 1.1 * S;
const contentStart = (staff) => keyEnd + (staff === 0 ? 2.6 * S : 0.7 * S);

// Horizontal room: a longer note takes more room, not in strict proportion
const LEAD = 1.0 * S;
const ACC_ROOM = 1.15 * S;
events.forEach((e) => {
  e.accRoom = e.sign != null ? ACC_ROOM : 0;
  e.room = S * (1.5 + 2 * Math.sqrt(e.dur)) + e.accRoom + (e.dotted ? 0.5 * S : 0);
});
const measureInfo = new Map();
for (let staff = 0; staff < staffCount; staff++) {
  const onStaff = measures.slice(staff * MEASURES_PER_STAFF, (staff + 1) * MEASURES_PER_STAFF);
  const natural = onStaff.map((m) => LEAD + events.filter((e) => e.measure === m).reduce((sum, e) => sum + e.room, 0));
  const stretch = (RIGHT - contentStart(staff)) / natural.reduce((a, b) => a + b, 0);
  let x = contentStart(staff);
  onStaff.forEach((m, i) => {
    measureInfo.set(m, { staff, x0: x, x1: x + natural[i] * stretch, stretch });
    x += natural[i] * stretch;
  });
}
measures.forEach((m) => {
  const { staff, x0, stretch } = measureInfo.get(m);
  let used = LEAD;
  events
    .filter((e) => e.measure === m)
    .forEach((e) => {
      e.staff = staff;
      e.x = x0 + used * stretch + e.accRoom + 0.7 * S;
      e.y = yAt(staff, e.step);
      used += e.room;
    });
});

// Strokes: staff lines, bar lines, ledger lines, stems, beams and flags
const strokes = [];
const stroke = (coords, width, color = INK) => strokes.push({ coords, lineStyle: { width, color } });
const THIN = Math.max(1, 0.07 * S);
const STEM_DX = 0.6 * S;
for (let staff = 0; staff < staffCount; staff++) {
  for (let line = 0; line <= 8; line += 2) stroke([[LEFT, yAt(staff, line)], [RIGHT, yAt(staff, line)]], THIN);
}
measures.forEach((m, i) => {
  const { staff, x1 } = measureInfo.get(m);
  const span = (x) => [[x, yAt(staff, 0)], [x, yAt(staff, 8)]];
  if (i < measures.length - 1) {
    stroke(span(x1), 1.5 * THIN);
  } else {
    stroke(span(x1 - 0.8 * S), 1.5 * THIN);
    stroke(span(x1 - 0.25 * S), 0.5 * S);
  }
});

const notes = events.filter((e) => !e.rest);
notes.forEach((e) => {
  for (let k = -2; k >= e.step; k -= 2) stroke([[e.x - 0.95 * S, yAt(e.staff, k)], [e.x + 0.95 * S, yAt(e.staff, k)]], THIN);
  for (let k = 10; k <= e.step; k += 2) stroke([[e.x - 0.95 * S, yAt(e.staff, k)], [e.x + 0.95 * S, yAt(e.staff, k)]], THIN);
});

const dirOf = (step) => (step < 4 ? 1 : -1);
const pairs = [];
notes.forEach((e, i) => {
  const n = notes[i + 1];
  const isEighth = (x) => x.base === 0.5 && !x.dotted;
  if (e.beamed || !n || !isEighth(e) || !isEighth(n) || !Number.isInteger(e.beat)) return;
  if (n.measure !== e.measure || n.beat !== e.beat + 0.5 || events[events.indexOf(e) + 1] !== n) return;
  e.beamed = n.beamed = true;
  pairs.push([e, n]);
});

pairs.forEach(([a, b]) => {
  const da = Math.abs(a.step - 4);
  const db = Math.abs(b.step - 4);
  const dir = da === db && dirOf(a.step) !== dirOf(b.step) ? -1 : dirOf(da >= db ? a.step : b.step);
  const slope = Math.max(-1, Math.min(1, b.step - a.step));
  const mid = (a.step + b.step) / 2 + 7 * dir;
  const ends = [mid - slope / 2, mid + slope / 2];
  const need = [a, b].map((e, i) => dir * ((dir > 0 ? Math.max(e.step + 6, 4) : Math.min(e.step - 6, 4)) - ends[i]));
  const shift = dir * Math.max(0, ...need);
  const xs = [a, b].map((e) => e.x + dir * STEM_DX);
  const ys = ends.map((s) => yAt(a.staff, s + shift));
  [a, b].forEach((e, i) => stroke([[xs[i], e.y], [xs[i], ys[i]]], 1.3 * THIN, e.color));
  const beamColor = a.color === b.color ? a.color : INK;
  stroke([[xs[0] - 0.6 * THIN, ys[0] + dir * 0.25 * S], [xs[1] + 0.6 * THIN, ys[1] + dir * 0.25 * S]], 0.5 * S, beamColor);
});

notes
  .filter((e) => !e.beamed && e.base < 4)
  .forEach((e) => {
    const dir = dirOf(e.step);
    const end = dir > 0 ? Math.max(e.step + 7, 4) : Math.min(e.step - 7, 4);
    const xs = e.x + dir * STEM_DX;
    const yt = yAt(e.staff, end);
    stroke([[xs, e.y], [xs, yt]], 1.3 * THIN, e.color);
    const flags = e.base <= 0.25 ? 2 : e.base <= 0.5 ? 1 : 0;
    for (let f = 0; f < flags; f++) {
      const y0 = yt + dir * f * 0.9 * S;
      const flag = cubic([xs, y0], [xs + 0.15 * S, y0 + dir * 1.1 * S], [xs + 1.25 * S, y0 + dir * 1.4 * S], [xs + 0.85 * S, y0 + dir * 2.9 * S]);
      stroke(flag, 0.28 * S, e.color);
    }
  });

// Note heads: filled for quarter and shorter, hollow for half and whole
const TILT = (20 * Math.PI) / 180;
const HEAD_A = 0.66 * S;
const HEAD_B = 0.48 * S;
const headSize = [
  2 * Math.sqrt(HEAD_A ** 2 * Math.cos(TILT) ** 2 + HEAD_B ** 2 * Math.sin(TILT) ** 2),
  2 * Math.sqrt(HEAD_A ** 2 * Math.sin(TILT) ** 2 + HEAD_B ** 2 * Math.cos(TILT) ** 2),
];
const FILLED_HEAD = `path://${ellipsePath(HEAD_A, HEAD_B, TILT, false)}`;
const HOLLOW_HEAD = `path://${ellipsePath(HEAD_A, HEAD_B, TILT, false)} ${ellipsePath(0.52 * S, 0.24 * S, (35 * Math.PI) / 180, true)}`;
const quarters = (e) => `${e.dur} quarter note${e.dur === 1 ? "" : "s"}`;
const lengthName = (e) => LENGTH_NAMES[e.dur] ?? quarters(e);
const headItem = (e) => ({
  value: [e.x, e.y],
  symbol: e.base >= 2 ? HOLLOW_HEAD : FILLED_HEAD,
  tip: `<b>${e.name}${e.octave}</b><br/>${lengthName(e)} note (${quarters(e)})<br/>Measure ${e.measure}, beat ${e.beat}`,
});

// Signs: accidentals, the key signature and dots
const glyph = (kind, x, y, color) => {
  const g = GLYPHS[kind];
  const k = S / 10;
  return { value: [x, y], symbol: `path://${g.path}`, symbolSize: [g.w * k, g.h * k], symbolOffset: [0, (g.h / 2 - g.cy) * k], itemStyle: { color } };
};
const signs = [];
keySteps.forEach((step, i) => {
  for (let staff = 0; staff < staffCount; staff++) {
    signs.push(glyph(Math.sign(keyFifths), keyStart + (i + 0.4) * 0.95 * S, yAt(staff, step), INK));
  }
});
notes.filter((e) => e.sign != null).forEach((e) => signs.push(glyph(e.sign, e.x - HEAD_A - 0.65 * S, e.y, e.color)));
const dots = events
  .filter((e) => e.dotted)
  .map((e) => {
    const dotStep = e.rest ? 5 : e.step % 2 === 0 ? e.step + 1 : e.step;
    return { value: [e.x + HEAD_A + 0.5 * S, yAt(e.staff, dotStep)], itemStyle: { color: e.color } };
  });

// Rests: their own signs, placed in the middle of the staff
const rests = events
  .filter((e) => e.rest)
  .map((e) => {
    const tip = `<b>Rest</b><br/>${lengthName(e)} rest (${quarters(e)})<br/>Measure ${e.measure}, beat ${e.beat}`;
    if (e.base >= 4) return { value: [e.x, yAt(e.staff, 5.5)], symbol: "rect", symbolSize: [1.2 * S, 0.5 * S], tip };
    if (e.base >= 2) return { value: [e.x, yAt(e.staff, 4.5)], symbol: "rect", symbolSize: [1.2 * S, 0.5 * S], tip };
    return { ...glyph(e.base >= 1 ? "quarterRest" : "eighthRest", e.x, yAt(e.staff, e.base >= 1 ? 4 : 4.5), INK), tip };
  });

// Text: time signature, note names, measure numbers and the origin
const textItem = (x, y, text, style) => ({ value: [x, y], label: { show: true, formatter: text, textBorderWidth: 0, opacity: 1, ...style } });
const texts = [
  textItem(timeX, yAt(0, 6), timeTop, { fontSize: 2.2 * S, fontWeight: "bold", fontFamily: "Georgia, serif", color: INK }),
  textItem(timeX, yAt(0, 2), timeBottom, { fontSize: 2.2 * S, fontWeight: "bold", fontFamily: "Georgia, serif", color: INK }),
  textItem(RIGHT, yAt(0, 8) - 3.4 * S, ORIGIN, { fontSize: 14, fontStyle: "italic", color: t.inkSoft, align: "right" }),
  ...notes.map((e) => textItem(e.x, yAt(e.staff, 0) + 2.7 * S, e.name, { fontSize: 13, color: t.inkSoft })),
  ...measures
    .filter((m, i) => i > 0 && i % MEASURES_PER_STAFF === 0)
    .map((m) => textItem(LEFT + 0.2 * S, yAt(measureInfo.get(m).staff, 8) - 1.7 * S, String(m), { fontSize: 13, color: t.inkSoft, align: "left" })),
];

// Treble clef on every staff, one smooth stroke each
const clefSeries = staffBottom.map((_, staff) => ({
  type: "line",
  smooth: 0.45,
  silent: true,
  showSymbol: false,
  data: CLEF.map(([cx, cy]) => [LEFT + (0.5 + cx) * S, yAt(staff, cy)]),
  lineStyle: { color: INK, width: 0.24 * S, cap: "round", join: "round" },
  z: 3,
}));
const clefTails = staffBottom.map((_, staff) => ({ value: [LEFT + (0.5 + CLEF.at(-1)[0]) * S, yAt(staff, CLEF.at(-1)[1])], symbol: "circle", symbolSize: 0.55 * S, itemStyle: { color: INK } }));

const chart = echarts.init(container);
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: `${TUNE} · sheet-music-melody · javascript · echarts · anyplot.ai`,
    left: "center",
    top: 18,
    textStyle: { color: INK, fontSize: 22, fontWeight: 600 },
  },
  legend: {
    show: repeated.size > 0,
    data: [REPEAT_LABEL],
    left: LEFT,
    top: yAt(0, 8) - 3.4 * S - 10,
    selectedMode: false,
    itemWidth: headSize[0],
    itemHeight: headSize[1],
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    textStyle: { color: INK, fontSize: 14 },
    formatter: (p) => p.data?.tip ?? "",
  },
  grid: { left: 0, right: 0, top: 0, bottom: 0 },
  xAxis: { type: "value", min: 0, max: W, show: false },
  yAxis: { type: "value", min: 0, max: H, inverse: true, show: false },
  series: [
    {
      type: "lines",
      coordinateSystem: "cartesian2d",
      polyline: true,
      silent: true,
      data: strokes,
      lineStyle: { cap: "butt", opacity: 1 },
      z: 2,
    },
    ...clefSeries,
    {
      type: "scatter",
      name: "Note",
      symbol: FILLED_HEAD,
      symbolSize: headSize,
      data: notes.filter((e) => e.color === INK).map(headItem),
      itemStyle: { color: INK, opacity: 1 },
      emphasis: { scale: 1.2 },
      z: 5,
    },
    {
      type: "scatter",
      name: REPEAT_LABEL,
      symbol: FILLED_HEAD,
      symbolSize: headSize,
      data: notes.filter((e) => e.color !== INK).map(headItem),
      itemStyle: { color: ACCENT, opacity: 1 },
      emphasis: { scale: 1.2 },
      z: 5,
    },
    {
      type: "scatter",
      name: "Rest",
      data: rests,
      itemStyle: { color: INK, opacity: 1 },
      z: 5,
    },
    {
      type: "scatter",
      silent: true,
      data: [...signs, ...clefTails],
      itemStyle: { opacity: 1 },
      z: 4,
    },
    {
      type: "scatter",
      silent: true,
      symbol: "circle",
      symbolSize: 0.38 * S,
      data: dots,
      itemStyle: { opacity: 1 },
      z: 4,
    },
    {
      type: "scatter",
      silent: true,
      symbol: "circle",
      symbolSize: 1,
      data: texts,
      itemStyle: { color: "transparent" },
      label: { position: "inside" },
      z: 4,
    },
  ],
});
