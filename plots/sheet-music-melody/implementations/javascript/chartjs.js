// anyplot.ai
// sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 89/100 | Created: 2027-01-01
const t = window.ANYPLOT_TOKENS;

// Constants: rules of treble-clef notation that hold for any tune
const LETTERS = "CDEFGAB";
const BOTTOM_LINE_STEP = 2 + 7 * 4; // E4, in diatonic steps from C0
const SHARP_LETTERS = "FCGDAEB";
const FLAT_LETTERS = "BEADGCF";
const SHARP_PLACES = [8, 5, 9, 6, 3, 7, 4]; // staff steps of F♯5 C♯5 G♯5 D♯5 A♯4 E♯5 B♯4
const FLAT_PLACES = [4, 7, 3, 6, 2, 5, 1]; // staff steps of B♭4 E♭5 A♭4 D♭5 G♭4 C♭5 F♭4
const KEY_SIGNATURES = {
  "C major": 0, "G major": 1, "D major": 2, "A major": 3, "E major": 4, "B major": 5, "F# major": 6, "C# major": 7,
  "F major": -1, "Bb major": -2, "Eb major": -3, "Ab major": -4, "Db major": -5, "Gb major": -6, "Cb major": -7,
  "A minor": 0, "E minor": 1, "B minor": 2, "F# minor": 3, "C# minor": 4, "D minor": -1, "G minor": -2, "C minor": -3, "F minor": -4,
};
const LENGTH_NAMES = { 4: "whole", 2: "half", 1: "quarter", 0.5: "eighth", 0.25: "sixteenth" };
const SIGNS = { 1: "♯", "-1": "♭", 0: "♮" };
const ALTERATIONS = { "#": 1, "♯": 1, b: -1, "♭": -1 };
const EIGHTH = 0.5; // in quarter notes: the length beamed in pairs inside one beat
const MEASURES_PER_STAFF = 4;
const STAFF_WIDTH = 86; // in staff spaces
const STAFF_GAP = 11.5; // from one bottom line to the next, in staff spaces
const STEM = 3.5;
const HEAD_HALF = 0.62; // half the width of a note head
// Treble clef as one stroke, in staff spaces from its left edge and the bottom line; the curl circles the G line (y = 1)
const CLEF_PATH = [
  [1.62, 1.72], [1.15, 1.9], [0.72, 1.45], [0.78, 0.72], [1.38, 0.3], [2.08, 0.55], [2.36, 1.3], [2.02, 2.15],
  [1.3, 2.8], [0.78, 3.6], [0.85, 4.65], [1.3, 5.65], [1.66, 5.35], [1.62, 4.55], [1.24, 3.7], [1.3, 2.4],
  [1.52, 0.45], [1.66, -0.85], [1.48, -1.5], [1.04, -1.62], [0.78, -1.32],
];

// Catmull-Rom curve through points, sampled densely so a plain line series draws it smooth
const smooth = (pts, steps = 8) =>
  pts
    .slice(0, -1)
    .flatMap((p, i) => {
      const [p0, p2, p3] = [pts[Math.max(i - 1, 0)], pts[i + 1], pts[Math.min(i + 2, pts.length - 1)]];
      return Array.from({ length: steps }, (_, k) => {
        const u = k / steps;
        return [0, 1].map(
          (c) =>
            0.5 * (2 * p[c] + (p2[c] - p0[c]) * u + (2 * p0[c] - 5 * p[c] + 4 * p2[c] - p3[c]) * u * u +
              (3 * p[c] - p0[c] - 3 * p2[c] + p3[c]) * u * u * u),
        );
      });
    })
    .concat([pts[pts.length - 1]]);

// Tune: set these to your melody's name, origin, key and time signature (quarter notes per measure)
const TUNE = "Ode to Joy";
const CREDIT = "Ludwig van Beethoven, 1824";
const KEY = "D major";
const TIME = "4/4";

// Columns: set these to your data's column names
const MEASURE = "Measure"; // role: measure
const BEAT = "Beat"; // role: beat
const PITCH = "Pitch"; // role: pitch
const DURATION = "Duration (quarter notes)"; // role: duration

// Data: replace this block with your own records, one object per note or rest (pitch null for a rest)
// the theme of the finale of Beethoven's Ninth Symphony, in D major, all sixteen measures
const theme = [
  [1, 1, "F#4", 1], [1, 2, "F#4", 1], [1, 3, "G4", 1], [1, 4, "A4", 1],
  [2, 1, "A4", 1], [2, 2, "G4", 1], [2, 3, "F#4", 1], [2, 4, "E4", 1],
  [3, 1, "D4", 1], [3, 2, "D4", 1], [3, 3, "E4", 1], [3, 4, "F#4", 1],
  [4, 1, "F#4", 1.5], [4, 2.5, "E4", 0.5], [4, 3, "E4", 2],
  [5, 1, "F#4", 1], [5, 2, "F#4", 1], [5, 3, "G4", 1], [5, 4, "A4", 1],
  [6, 1, "A4", 1], [6, 2, "G4", 1], [6, 3, "F#4", 1], [6, 4, "E4", 1],
  [7, 1, "D4", 1], [7, 2, "D4", 1], [7, 3, "E4", 1], [7, 4, "F#4", 1],
  [8, 1, "E4", 1.5], [8, 2.5, "D4", 0.5], [8, 3, "D4", 2],
  [9, 1, "E4", 1], [9, 2, "E4", 1], [9, 3, "F#4", 1], [9, 4, "D4", 1],
  [10, 1, "E4", 1], [10, 2, "F#4", 0.5], [10, 2.5, "G4", 0.5], [10, 3, "F#4", 1], [10, 4, "D4", 1],
  [11, 1, "E4", 1], [11, 2, "F#4", 0.5], [11, 2.5, "G4", 0.5], [11, 3, "F#4", 1], [11, 4, "E4", 1],
  [12, 1, "D4", 1], [12, 2, "E4", 1], [12, 3, "A3", 2],
  [13, 1, "F#4", 1], [13, 2, "F#4", 1], [13, 3, "G4", 1], [13, 4, "A4", 1],
  [14, 1, "A4", 1], [14, 2, "G4", 1], [14, 3, "F#4", 1], [14, 4, "E4", 1],
  [15, 1, "D4", 1], [15, 2, "D4", 1], [15, 3, "E4", 1], [15, 4, "F#4", 1],
  [16, 1, "E4", 1.5], [16, 2.5, "D4", 0.5], [16, 3, "D4", 2],
];
const data = theme.map(([measure, beat, pitch, duration]) => ({
  [MEASURE]: measure,
  [BEAT]: beat,
  [PITCH]: pitch,
  [DURATION]: duration,
}));

// Plot: reads only data and the constants above
const keyCount = KEY_SIGNATURES[KEY] ?? 0;
const keyLetters = (keyCount > 0 ? SHARP_LETTERS : FLAT_LETTERS).slice(0, Math.abs(keyCount));
const keyPlaces = (keyCount > 0 ? SHARP_PLACES : FLAT_PLACES).slice(0, Math.abs(keyCount));
const keyAlter = Object.fromEntries([...keyLetters].map((letter) => [letter, Math.sign(keyCount)]));
const [timeTop, timeBottom] = TIME.split("/");

// One event per row: staff step from letter and octave alone, length name, printed accidental
const events = data
  .filter((d) => d[MEASURE] != null && d[BEAT] != null && d[DURATION] != null)
  .map((d) => {
    const match = /^([A-G])([#b♯♭]?)(-?\d+)$/.exec(String(d[PITCH] ?? "").trim());
    const duration = Number(d[DURATION]);
    const base = 2 ** Math.floor(Math.log2(duration) + 1e-9);
    const dotted = Math.abs(duration - 1.5 * base) < 1e-9;
    const event = { measure: Number(d[MEASURE]), beat: Number(d[BEAT]), duration, base, dotted, rest: !match };
    event.lengthName = `${dotted ? "dotted " : ""}${LENGTH_NAMES[base] ?? `${duration}-beat`}`;
    if (match) {
      const [, letter, sign, octave] = match;
      event.letter = letter;
      event.octave = Number(octave);
      event.alter = ALTERATIONS[sign] ?? 0;
      event.step = LETTERS.indexOf(letter) + 7 * event.octave - BOTTOM_LINE_STEP;
      event.name = `${letter}${event.alter ? SIGNS[event.alter] : ""}`;
    }
    return event;
  })
  .sort((a, b) => a.measure - b.measure || a.beat - b.beat);

const measures = [...new Set(events.map((e) => e.measure))];
const staffCount = Math.ceil(measures.length / MEASURES_PER_STAFF);
const perStaff = Math.ceil(measures.length / staffCount);
const weight = (e) => 1.6 + 2 * Math.sqrt(e.duration);

// Horizontal layout: every staff equally wide, every measure whole on one staff
const staves = Array.from({ length: staffCount }, (_, s) => {
  const staffMeasures = measures.slice(s * perStaff, (s + 1) * perStaff);
  const bottom = -s * STAFF_GAP;
  const keyStart = 3.3;
  const timeX = keyStart + keyPlaces.length + 0.9;
  const start = timeX + (s === 0 ? 1.6 : -0.6);
  const measureEvents = staffMeasures.map((m) => events.filter((e) => e.measure === m));
  const totalWeight = measureEvents.flat().reduce((sum, e) => sum + weight(e), 0);
  const stretch = (STAFF_WIDTH - start - staffMeasures.length * 2.6) / (totalWeight || 1);
  let cursor = start;
  const bars = measureEvents.map((list) => {
    cursor += 1.6;
    const shown = {};
    list.forEach((e) => {
      e.x = cursor + 0.65;
      e.bottom = bottom;
      cursor += weight(e) * stretch;
      if (!e.rest) {
        const held = `${e.letter}${e.octave}`;
        if (e.alter !== (shown[held] ?? keyAlter[e.letter] ?? 0)) e.sign = e.alter;
        shown[held] = e.alter;
      }
    });
    cursor += 1.0;
    return cursor;
  });
  return { bottom, keyStart, timeX, bars, first: staffMeasures[0] };
});

// Stems and beams: eighths on a whole beat and the half beat after it share one beam
const notes = events.filter((e) => !e.rest);
notes.forEach((e) => (e.up = e.step < 4));
notes.forEach((e, i) => {
  const next = notes[i + 1];
  const pair =
    next && e.base === EIGHTH && next.base === EIGHTH && !e.dotted && !next.dotted && next.measure === e.measure &&
    Number.isInteger(e.beat) && next.beat === e.beat + EIGHTH;
  if (!pair || e.beamed) return;
  const [a, b] = [e.step - 4, next.step - 4];
  const far = Math.abs(a) === Math.abs(b) ? (a === b ? a : 1) : Math.abs(a) > Math.abs(b) ? a : b;
  e.up = next.up = far < 0;
  e.beamed = next.beamed = true;
  e.partner = next;
});

const staffLines = [];
const thin = [];
const medium = [];
const heavy = [];
const thick = [];
const dots = [];
const labels = [];
const path = (list, pts) => list.push(...pts.map(([x, y]) => ({ x, y })), { x: NaN, y: NaN });
const headY = (e) => e.bottom + e.step / 2;

staves.forEach((staff, s) => {
  const yb = staff.bottom;
  for (let line = 0; line < 5; line++) path(staffLines, [[0, yb + line], [STAFF_WIDTH, yb + line]]);
  path(medium, smooth(CLEF_PATH.map(([x, y]) => [x + 0.35, yb + y])));
  dots.push({ x: 0.35 + 0.98, y: yb - 1.05, big: true });
  keyPlaces.forEach((place, i) => {
    const accidental = { x: staff.keyStart + 0.45 + i, y: yb + place / 2, sign: Math.sign(keyCount) };
    staff.keySigns = [...(staff.keySigns ?? []), accidental];
  });
  if (s === 0) {
    labels.push({ x: staff.timeX, y: yb + 3, text: timeTop, role: "time" });
    labels.push({ x: staff.timeX, y: yb + 1, text: timeBottom, role: "time" });
    labels.push({ x: STAFF_WIDTH, y: yb + 7.2, text: CREDIT, role: "credit" });
  } else {
    labels.push({ x: 0.35, y: yb + 6.6, text: String(staff.first), role: "number" });
  }
  staff.bars.forEach((x, i) => {
    const last = s === staves.length - 1 && i === staff.bars.length - 1;
    path(thin, [[last ? x - 0.75 : x, yb], [last ? x - 0.75 : x, yb + 4]]);
    if (last) path(thick, [[x - 0.22, yb], [x - 0.22, yb + 4]]);
  });
});

// Accidentals drawn as strokes, to the left of the head and at its height
const drawSign = (sign, ax, y) => {
  if (sign === 1) {
    path(thin, [[ax - 0.2, y - 1.25], [ax - 0.2, y + 1.35]]);
    path(thin, [[ax + 0.2, y - 1.35], [ax + 0.2, y + 1.25]]);
    path(heavy, [[ax - 0.45, y - 0.45], [ax + 0.45, y - 0.2]]);
    path(heavy, [[ax - 0.45, y + 0.2], [ax + 0.45, y + 0.45]]);
  } else if (sign === -1) {
    path(thin, [[ax - 0.25, y + 1.8], [ax - 0.25, y - 0.5]]);
    path(medium, smooth([[ax - 0.25, y + 0.1], [ax + 0.15, y + 0.42], [ax + 0.36, y + 0.15], [ax + 0.08, y - 0.22], [ax - 0.25, y - 0.5]]));
  } else {
    path(thin, [[ax - 0.22, y + 1.3], [ax - 0.22, y - 0.45]]);
    path(thin, [[ax + 0.22, y + 0.45], [ax + 0.22, y - 1.3]]);
    path(heavy, [[ax - 0.22, y + 0.25], [ax + 0.22, y + 0.45]]);
    path(heavy, [[ax - 0.22, y - 0.45], [ax + 0.22, y - 0.25]]);
  }
};
staves.forEach((staff) => (staff.keySigns ?? []).forEach((k) => drawSign(k.sign, k.x, k.y)));

notes.forEach((e) => {
  const y = headY(e);
  e.y = y;
  e.stemX = e.up ? e.x + HEAD_HALF - 0.06 : e.x - HEAD_HALF + 0.06;
  e.tip = y + (e.up ? STEM : -STEM);
  // ledger lines: one per line position between the staff and the note
  for (let p = -2; p >= e.step; p -= 2) path(thin, [[e.x - 1, e.bottom + p / 2], [e.x + 1, e.bottom + p / 2]]);
  for (let p = 10; p <= e.step; p += 2) path(thin, [[e.x - 1, e.bottom + p / 2], [e.x + 1, e.bottom + p / 2]]);
  if (e.sign !== undefined) drawSign(e.sign, e.x - 1.3, y);
  if (e.dotted) dots.push({ x: e.x + 1.05, y: e.bottom + (e.step % 2 === 0 ? e.step + 1 : e.step) / 2 });
  labels.push({ x: e.x, y: e.bottom - 3.5, text: e.name, role: "name" });
});

// Beams: straight, gently sloped, every stem at least three spaces long
notes.filter((e) => e.partner).forEach((e) => {
  const f = e.partner;
  const dir = e.up ? 1 : -1;
  const slope = Math.max(-0.75, Math.min(0.75, f.y - e.y));
  const lift = Math.max(0, ...[e, f].map((n, i) => dir * (n.y + dir * 3 - (e.y + dir * STEM + slope * i))));
  [e.beamStart, f.beamEnd] = [e.y + dir * (STEM + lift), e.y + dir * (STEM + lift) + slope];
  e.tip = e.beamStart;
  f.tip = f.beamEnd;
  f.stemX = f.up ? f.x + HEAD_HALF - 0.06 : f.x - HEAD_HALF + 0.06;
  e.stemX = e.up ? e.x + HEAD_HALF - 0.06 : e.x - HEAD_HALF + 0.06;
  path(thick, [[e.stemX - 0.05 * dir, e.tip - dir * 0.24], [f.stemX + 0.05 * dir, f.tip - dir * 0.24]]);
});

notes.filter((e) => e.base < 4).forEach((e) => {
  const dir = e.up ? 1 : -1;
  path(thin, [[e.stemX, e.y + dir * 0.2], [e.stemX, e.tip]]);
  if (e.beamed) return;
  for (let k = 0; k < Math.max(0, -Math.log2(e.base)); k++) {
    const tip = e.tip - dir * 0.85 * k;
    path(medium, smooth([[e.stemX, tip], [e.stemX + 0.2, tip - dir * 0.55], [e.stemX + 0.75, tip - dir * 1.15], [e.stemX + 0.95, tip - dir * 1.8], [e.stemX + 0.75, tip - dir * 2.5]]));
  }
});

// Rests: their own signs around the middle line
const rests = events.filter((e) => e.rest);
rests.forEach((e) => {
  const [x, m] = [e.x, e.bottom + 2];
  if (e.base >= 4) path(thick, [[x - 0.6, m + 0.76], [x + 0.6, m + 0.76]]);
  else if (e.base >= 2) path(thick, [[x - 0.6, m + 0.24], [x + 0.6, m + 0.24]]);
  else if (e.base >= 1) path(medium, smooth([[x + 0.05, m + 1.5], [x + 0.45, m + 0.9], [x - 0.15, m + 0.3], [x + 0.4, m - 0.4], [x - 0.2, m - 0.7], [x + 0.1, m - 1.35]], 4));
  else {
    dots.push({ x: x - 0.28, y: m + 0.62, big: true });
    path(medium, smooth([[x - 0.35, m + 0.45], [x, m + 0.38], [x + 0.35, m + 0.75], [x - 0.15, m - 0.95]], 4));
  }
  if (e.dotted) dots.push({ x: x + 1, y: m + 0.5 });
  e.y = m + 0.2;
});

// Font sizes and stroke widths follow the staff space, known once the chart has its area
let space = 18;
const notationText = {
  id: "notationText",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    labels.forEach((l) => {
      const fonts = {
        time: `bold ${2.3 * space}px Georgia, "Times New Roman", serif`,
        credit: `italic ${Math.max(14, 0.85 * space)}px sans-serif`,
        number: `${Math.max(13, 0.72 * space)}px sans-serif`,
        name: `${Math.max(14, 0.8 * space)}px sans-serif`,
      };
      ctx.font = fonts[l.role];
      ctx.fillStyle = l.role === "time" ? t.ink : t.inkSoft;
      ctx.textAlign = { time: "center", credit: "right", number: "left", name: "center" }[l.role];
      ctx.textBaseline = "middle";
      ctx.fillText(l.text, scales.x.getPixelForValue(l.x), scales.y.getPixelForValue(l.y) + (l.role === "time" ? 0.08 * space : 0));
    });
    ctx.restore();
  },
};

const stroke = (points, width) => ({
  data: points, width, showLine: true, borderColor: t.ink, pointRadius: 0, pointHitRadius: 0, pointHoverRadius: 0,
  // a dash longer than any stroke keeps Chart.js off its fast path, which merges points that share a pixel
  // column, while the points stay joined by straight segments (near-flat curves leave seams in thick strokes)
  borderCapStyle: "butt", borderJoinStyle: "round", spanGaps: false, tension: 0, borderDash: [1e6],
});
const title = `${TUNE} · sheet-music-melody · javascript · chartjs · anyplot.ai`;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);
const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      stroke(staffLines, 0.08),
      stroke(thin, 0.11),
      stroke(medium, 0.2),
      stroke(heavy, 0.27),
      stroke(thick, 0.48),
      { data: dots, backgroundColor: t.ink, borderWidth: 0, pointHitRadius: 0, pointHoverRadius: 0 },
      {
        data: notes.map((e) => ({
          x: e.x,
          y: e.y,
          info: [`${e.name}${e.octave}`, `Length: ${e.lengthName}`, `Measure ${e.measure}, beat ${e.beat}`],
        })),
        backgroundColor: t.ink,
        borderWidth: 0,
      },
      {
        data: rests.map((e) => ({ x: e.x, y: e.y, info: [`${e.lengthName} rest`, `Measure ${e.measure}, beat ${e.beat}`] })),
        pointRadius: 0,
        pointHoverRadius: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 24, right: 24, top: 4, bottom: 16 } },
    interaction: { mode: "nearest", intersect: true },
    scales: { x: { type: "linear", display: false }, y: { type: "linear", display: false } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: Math.round(22 * Math.min(1, 67 / title.length)), weight: "600" },
        padding: { top: 14, bottom: 14 },
      },
      legend: { display: false },
      tooltip: {
        filter: (item) => Array.isArray(item.raw?.info),
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        bodyFont: { size: 15 },
        displayColors: false,
        callbacks: { title: () => "", label: (item) => item.raw.info },
      },
    },
  },
  plugins: [notationText],
});

// One staff space takes the same number of pixels on both axes
const area = chart.chartArea;
const top = 7.8;
const depth = 4.3 + (staffCount - 1) * STAFF_GAP;
space = Math.min(area.width / STAFF_WIDTH, area.height / (top + depth));
const [xPad, yPad] = [(area.width / space - STAFF_WIDTH) / 2, (area.height / space - top - depth) / 2];
Object.assign(chart.options.scales.x, { min: -xPad, max: STAFF_WIDTH + xPad });
Object.assign(chart.options.scales.y, { min: -depth - yPad, max: top + yPad });
chart.data.datasets.forEach((ds) => {
  if (ds.width) ds.borderWidth = ds.width * space;
});
const [dotSet, noteSet, restSet] = chart.data.datasets.slice(5);
dotSet.pointRadius = dots.map((d) => (d.big ? 0.24 : 0.17) * space);
restSet.pointHitRadius = 1.2 * space;
noteSet.pointRadius = 0.6 * space;
noteSet.pointHitRadius = 0.4 * space;

// Note heads: tilted ellipses one space high, filled for quarter and shorter, hollow for half and whole
const headImage = (filled) => {
  const [w, h] = [Math.ceil(1.5 * space), Math.ceil(1.15 * space)];
  const paper = document.createElement("canvas");
  [paper.width, paper.height] = [2 * w, 2 * h];
  const ctx = paper.getContext("2d");
  ctx.scale(2, 2);
  ctx.translate(w / 2, h / 2);
  ctx.fillStyle = t.ink;
  ctx.beginPath();
  ctx.ellipse(0, 0, 0.66 * space, 0.44 * space, (-20 * Math.PI) / 180, 0, 2 * Math.PI);
  ctx.fill();
  if (!filled) {
    ctx.globalCompositeOperation = "destination-out";
    ctx.beginPath();
    ctx.ellipse(0, 0, 0.5 * space, 0.2 * space, (-35 * Math.PI) / 180, 0, 2 * Math.PI);
    ctx.fill();
  }
  const image = new Image(w, h);
  image.src = paper.toDataURL();
  return image;
};
const heads = [headImage(true), headImage(false)];
noteSet.pointStyle = notes.map((e) => heads[e.base < 2 ? 0 : 1]);
chart.update();
Promise.all(heads.map((image) => image.decode())).then(() => {
  chart.update();
  window.__anyplotReady = true;
});
