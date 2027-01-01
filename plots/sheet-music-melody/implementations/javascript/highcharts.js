// anyplot.ai
// sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2027-01-01
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Note heads and rests as Highcharts marker symbols, each drawn inside the marker's square box
const HEAD = { rx: 1.22, ry: 0.9, tilt: (20 * Math.PI) / 180 }; // in half line distances
const HEAD_HALF_W = Math.hypot(HEAD.rx * Math.cos(HEAD.tilt), HEAD.ry * Math.sin(HEAD.tilt));
const REST_BOX = 3.2; // half size of a rest's marker box, in half line distances
const ellipse = (cx, cy, rx, ry, tilt, sense) => {
  const path = [];
  for (let i = 0; i <= 32; i++) {
    const a = (sense * 2 * Math.PI * i) / 32;
    const [ex, ey] = [rx * Math.cos(a), ry * Math.sin(a)];
    path.push([i ? "L" : "M", cx + ex * Math.cos(tilt) - ey * Math.sin(tilt), cy - ex * Math.sin(tilt) - ey * Math.cos(tilt)]);
  }
  return [...path, ["Z"]];
};
const symbols = Highcharts.SVGRenderer.prototype.symbols;
symbols.noteFilled = (x, y, w) => {
  const s = w / 2 / HEAD_HALF_W;
  return ellipse(x + w / 2, y + w / 2, HEAD.rx * s, HEAD.ry * s, HEAD.tilt, 1);
};
symbols.noteHollow = (x, y, w) => {
  const s = w / 2 / HEAD_HALF_W;
  return [
    ...ellipse(x + w / 2, y + w / 2, HEAD.rx * s, HEAD.ry * s, HEAD.tilt, 1),
    ...ellipse(x + w / 2, y + w / 2, HEAD.rx * 0.78 * s, HEAD.ry * 0.42 * s, HEAD.tilt * 1.9, -1),
  ];
};
// rests as sub-paths of [dx, dy] points around the middle line, y upwards
const REST_SHAPES = {
  restWhole: [[[-1, 2], [1, 2], [1, 1.1], [-1, 1.1]]],
  restHalf: [[[-1, 0], [1, 0], [1, 0.9], [-1, 0.9]]],
  restQuarter: [[[-0.3, 3], [0.8, 1.5], [-0.2, 0.3], [0.7, -0.9], [-0.5, -1.2], [0.1, -2.5]]],
  restEighth: [[[-0.75, 1.2], [-0.45, 0.85], [0.75, 1.3], [-0.25, -1.9]], [[-0.75, 1.35], [-0.55, 1.2]]],
};
for (const [name, parts] of Object.entries(REST_SHAPES)) {
  symbols[name] = (x, y, w) => {
    const s = w / 2 / REST_BOX;
    return parts.flatMap((pts) =>
      pts.map(([dx, dy], i) => [i ? "L" : "M", x + w / 2 + dx * s, y + w / 2 - dy * s]).concat(pts.length === 4 ? [["Z"]] : []),
    );
  };
}

// Constants: the tune's name, origin, key and meter, then the rules of notation
const TUNE = "Drunken Sailor";
const ORIGIN = "Traditional sea shanty, British Isles";
const KEY = "D major"; // the key signature printed: two sharps, which E Dorian shares with D major
const TIME_SIGNATURE = "4/4"; // counted in quarter notes
const KEY_SIGNATURES = {
  "C major": 0, "G major": 1, "D major": 2, "A major": 3, "E major": 4, "B major": 5, "F# major": 6, "C# major": 7,
  "F major": -1, "Bb major": -2, "Eb major": -3, "Ab major": -4, "Db major": -5, "Gb major": -6, "Cb major": -7,
};
const SHARPS = { order: "FCGDAEB", pos: [8, 5, 9, 6, 3, 7, 4] }; // F5, C5, G5, D5, A4, E5, B4
const FLATS = { order: "BEADGCF", pos: [4, 7, 3, 6, 2, 5, 1] }; // B4, E5, A4, D5, G4, C5, F4
const STEP = { C: 0, D: 1, E: 2, F: 3, G: 4, A: 5, B: 6 };
const SIGN = { "-2": "𝄫", "-1": "♭", 0: "♮", 1: "♯", 2: "𝄪" };
const LENGTH_NAMES = { 4: "whole", 2: "half", 1: "quarter", 0.5: "eighth", 0.25: "sixteenth" };
// staff position in half line distances from E4 on the bottom line; the accidental never moves it
const parsePitch = (text) => {
  const m = /^([A-G])(##|bb|#|b|♯|♭|n|♮)?(-?\d)$/i.exec(String(text ?? "").trim());
  if (!m) return null;
  const letter = m[1].toUpperCase();
  const alter = { "#": 1, "♯": 1, "##": 2, b: -1, "♭": -1, bb: -2 }[m[2]] ?? 0;
  const pos = 7 * (Number(m[3]) - 4) + STEP[letter] - 2;
  return { letter, octave: Number(m[3]), alter, pos, name: letter + (alter ? SIGN[alter] : "") + m[3] };
};
// the nearest plain or dotted note value for a length in quarter notes
const noteValue = (q) => {
  let best = { base: 1, dotted: false, err: Infinity };
  for (const base of [4, 2, 1, 0.5, 0.25]) {
    for (const dotted of [false, true]) {
      const err = Math.abs(Math.log(q / (base * (dotted ? 1.5 : 1))));
      if (err < best.err) best = { base, dotted, err };
    }
  }
  return best;
};

// Columns: set these to your data's column names
const MEASURE = "Measure"; // role: measure
const BEAT = "Beat"; // role: beat
const PITCH = "Pitch"; // role: pitch
const DURATION = "Duration (quarter notes)"; // role: duration

// Data: replace this block with your own records, one object per row (pitch null for a rest)
const verse = [
  [1, 1, "B4", 1], [1, 2, "B4", 0.5], [1, 2.5, "B4", 0.5], [1, 3, "B4", 1], [1, 4, "B4", 0.5], [1, 4.5, "B4", 0.5],
  [2, 1, "B4", 1], [2, 2, "E4", 1], [2, 3, "G4", 1], [2, 4, "B4", 1],
  [3, 1, "A4", 1], [3, 2, "A4", 0.5], [3, 2.5, "A4", 0.5], [3, 3, "A4", 1], [3, 4, "A4", 0.5], [3, 4.5, "A4", 0.5],
  [4, 1, "A4", 1], [4, 2, "D4", 1], [4, 3, "F#4", 1], [4, 4, "A4", 1],
  [5, 1, "B4", 1], [5, 2, "B4", 0.5], [5, 2.5, "B4", 0.5], [5, 3, "B4", 1], [5, 4, "B4", 0.5], [5, 4.5, "B4", 0.5],
  [6, 1, "B4", 1], [6, 2, "C#5", 1], [6, 3, "D5", 1], [6, 4, "E5", 1],
  [7, 1, "D5", 1], [7, 2, "B4", 1], [7, 3, "A4", 1], [7, 4, "F#4", 1],
  [8, 1, "E4", 2], [8, 3, "E4", 2],
];
const data = verse.map(([m, b, p, q]) => ({ [MEASURE]: m, [BEAT]: b, [PITCH]: p, [DURATION]: q }));

// Plot: reads only data and the constants above
const ink = t.ink;
const accent = t.palette[0];
const keyCount = KEY_SIGNATURES[KEY] ?? 0;
const keySet = keyCount > 0 ? SHARPS : FLATS;
const keyAlter = Object.fromEntries([...keySet.order.slice(0, Math.abs(keyCount))].map((l) => [l, Math.sign(keyCount)]));
const [beatsPerBar, beatUnit] = TIME_SIGNATURE.split("/");

// measures in order, events in beat order; accidentals as the key signature and the measure decide
const measures = [...new Set(data.map((d) => d[MEASURE]).filter((m) => m != null))].sort((a, b) => a - b);
const bars = measures.map((m) => {
  const rows = data.map((d, i) => [d, i]).filter(([d]) => d[MEASURE] === m && d[DURATION] > 0);
  rows.sort(([a, i], [b, j]) => (a[BEAT] ?? Infinity) - (b[BEAT] ?? Infinity) || i - j);
  const state = {};
  let next = 1;
  const events = rows.map(([d]) => {
    const ev = { measure: m, beat: d[BEAT] ?? next, q: d[DURATION], pitch: parsePitch(d[PITCH]), ...noteValue(d[DURATION]) };
    next = ev.beat + ev.q;
    if (ev.pitch) {
      const held = ev.pitch.letter + ev.pitch.octave;
      const current = state[held] ?? keyAlter[ev.pitch.letter] ?? 0;
      ev.sign = ev.pitch.alter !== current ? SIGN[ev.pitch.alter] : null;
      state[held] = ev.pitch.alter;
    }
    return ev;
  });
  return { measure: m, events, key: JSON.stringify(events.map((e) => [e.beat, e.q, e.pitch?.name])) };
});

// a measure that repeats an earlier one note for note is colored, the rest stays in ink
bars.forEach((bar, j) => {
  const first = bars.findIndex((b) => b.key === bar.key);
  bar.repeatOf = first < j && bar.events.length ? bars[first].measure : null;
  bar.color = bar.repeatOf != null ? accent : ink;
});

// eighth pairs in one quarter beat share a beam and the stem direction of the note farther from the middle line
for (const { events } of bars) {
  events.forEach((ev, i) => {
    const b = events[i + 1];
    const isEighth = (e) => e && e.pitch && e.base === 0.5 && !e.dotted;
    if (isEighth(ev) && isEighth(b) && !ev.beamTo && Math.floor(ev.beat) === Math.floor(b.beat) && ev.beat % 1 === 0) {
      const [da, db] = [ev.pitch.pos - 4, b.pitch.pos - 4];
      const dir = Math.abs(da) === Math.abs(db) ? (da === db && da < 0 ? 1 : -1) : (Math.abs(da) > Math.abs(db) ? da : db) < 0 ? 1 : -1;
      [ev.dir, b.dir, ev.beamTo, b.beamed] = [dir, dir, b, true];
    }
    if (ev.pitch && !ev.dir) ev.dir = ev.pitch.pos < 4 ? 1 : -1;
  });
}

// horizontal room in half line distances: longer notes take more, not in strict proportion
const SLOT_EIGHTH = 3.4;
const [PAD_L, PAD_R, ACC_W, DOT_W] = [1.8, 0.8, 1.9, 1.2];
for (const bar of bars) {
  for (const ev of bar.events) {
    ev.acc = ev.sign ? ACC_W : 0;
    ev.width = ev.acc + SLOT_EIGHTH * ((ev.base * (ev.dotted ? 1.5 : 1)) / 0.5) ** 0.6 + (ev.dotted ? DOT_W : 0);
  }
  bar.natural = PAD_L + bar.events.reduce((s, e) => s + e.width, 0) + PAD_R;
}
const nStaves = Math.max(1, Math.min(bars.length, Math.max(2, Math.min(4, Math.ceil(bars.length / 4)))));
const perStaff = Math.ceil(bars.length / nStaves);
const staves = Array.from({ length: nStaves }, (_, s) => bars.slice(s * perStaff, (s + 1) * perStaff)).filter((b) => b.length);
const CLEF_W = 6;
const KEY_W = keyCount ? Math.abs(keyCount) * 1.5 + 0.9 : 0;
const TIME_W = 4.4;
const END_W = 1.4;
const prefix = (s) => CLEF_W + KEY_W + (s === 0 ? TIME_W : 0);
const naturalWidths = staves.map((st, s) => prefix(s) + st.reduce((w, b) => w + b.natural, 0) + (s === staves.length - 1 ? END_W : 0));

// one unit (half a line distance) in px, equal on both axes so the heads keep their shape
const MARGIN = { top: 64, right: 34, bottom: 18, left: 34 };
const plotW = window.ANYPLOT_SIZE.width - MARGIN.left - MARGIN.right;
const plotH = window.ANYPLOT_SIZE.height - MARGIN.top - MARGIN.bottom;
const positions = bars.flatMap((b) => b.events.filter((e) => e.pitch).map((e) => e.pitch.pos));
const up = Math.max(12.5, Math.max(...positions, 0) + 2);
const down = Math.max(4.5, 2 - Math.min(...positions, 0));
const TOP_BAND = 3.2;
const minGap = up + down + 1.5;
const u = Math.min(20, plotH / (TOP_BAND + up + down + (staves.length - 1) * minGap), plotW / Math.max(...naturalWidths));
const W = plotW / u;
const gap = staves.length > 1 ? Math.min(minGap,(plotH / u - TOP_BAND - up - down) / (staves.length - 1)) : 0;
const spare = plotH / u - (TOP_BAND + up + down + (staves.length - 1) * gap);
const yMax = TOP_BAND + up + spare / 2;

// collect the marks: lines go into null-separated paths, heads and rests into marker points
const paths = { staff: [], bar: [], ledger: [], clefs: [], final: [] };
const byColor = { stem: {}, beam: {}, flag: {} };
const seg = (list, x1, y1, x2, y2) => list.push([x1, y1], [x2, y2], null);
const colored = (kind, color) => (byColor[kind][color] ??= []);
const notes = { [ink]: [], [accent]: [] };
const dots = [];
const texts = [];
const label = (x, y, text, style, align = "center", dy = 0) => texts.push({ x, y, text, dataLabels: { align, y: dy, style } });
const glyph = { fontSize: `${(3.9 * u).toFixed(1)}px`, fontFamily: "'DejaVu Sans', sans-serif" };
// Catmull-Rom through anchor points, many closely spaced points per segment, so the clef is one smooth curve
const smooth = (pts, per = 14) => {
  const p = [pts[0], ...pts, pts[pts.length - 1]];
  const out = [];
  for (let i = 1; i < p.length - 2; i++) {
    for (let k = 0; k < per; k++) {
      const f = k / per;
      out.push([0, 1].map((c) => 0.5 * (2 * p[i][c] + (p[i + 1][c] - p[i - 1][c]) * f
        + (2 * p[i - 1][c] - 5 * p[i][c] + 4 * p[i + 1][c] - p[i + 2][c]) * f * f
        + (3 * p[i][c] - p[i - 1][c] - 3 * p[i + 1][c] + p[i + 2][c]) * f ** 3)));
    }
  }
  return [...out, p[p.length - 2]];
};
// foot hook ending in a dot, straight stem, round top loop, then the belly whose curl circles the G line from below
const CLEF_DOT = [1.95, -2.35];
const CLEF = smooth([
  CLEF_DOT, [2.15, -3.0], [2.7, -3.4], [3.2, -3.05], [3.3, -2.4], [3.3, -1], [3.3, 1], [3.3, 3], [3.3, 5], [3.3, 7.5], [3.35, 9.3],
  [3.2, 11.4], [2.5, 12.1], [1.7, 11.5], [1.4, 10.0], [1.8, 8.4], [2.8, 7.1], [4.0, 5.9], [5.0, 4.6], [5.2, 3.0], [4.5, 1.4],
  [3.1, 0.7], [1.8, 1.5], [1.5, 3.0], [2.3, 4.2], [3.4, 4.1], [3.9, 3.1], [3.5, 2.2], [2.9, 2.1],
]);

staves.forEach((staffBars, s) => {
  const yb = -s * gap;
  const last = s === staves.length - 1;
  for (let k = 0; k < 5; k++) seg(paths.staff, 0, yb + 2 * k, W, yb + 2 * k);
  paths.clefs.push(CLEF.map(([x, y]) => [x, yb + y])); // one series per staff keeps each data array short
  dots.push({ x: CLEF_DOT[0], y: yb + CLEF_DOT[1], marker: { fillColor: ink, radius: 0.55 * u } });
  for (let i = 0; i < Math.abs(keyCount); i++) label(CLEF_W + 0.7 + i * 1.5, yb + keySet.pos[i] + (keyCount < 0 ? 0.7 : 0), keyCount > 0 ? "♯" : "♭", { ...glyph, color: ink });
  if (s === 0) {
    const digits = { fontSize: `${(5.2 * u).toFixed(1)}px`, fontWeight: "700", fontFamily: "'DejaVu Serif', serif", color: ink };
    label(CLEF_W + KEY_W + TIME_W / 2, yb + 6, beatsPerBar, digits);
    label(CLEF_W + KEY_W + TIME_W / 2, yb + 2, beatUnit, digits);
    label(W, yb + up + 1.7, ORIGIN, { fontSize: "15px", fontStyle: "italic", fontWeight: "400", color: t.inkSoft }, "right");
  }
  label(0.1, yb + 11.2, String(staffBars[0].measure), { fontSize: "13px", fontWeight: "400", color: t.inkSoft }, "left");

  // every staff has the same width: its measures stretch to fill what the clef and signatures leave
  const stretch = (W - prefix(s) - (last ? END_W : 0)) / staffBars.reduce((w, b) => w + b.natural, 0);
  let x0 = prefix(s);
  for (const bar of staffBars) {
    let cursor = x0 + PAD_L * stretch;
    for (const ev of bar.events) {
      const color = bar.color;
      const info = `Measure ${ev.measure}, beat ${ev.beat}`;
      const length = `${ev.dotted ? "dotted " : ""}${LENGTH_NAMES[ev.base]}`;
      if (!ev.pitch) {
        const restName = { 4: "restWhole", 2: "restHalf", 1: "restQuarter" }[ev.base] ?? "restEighth";
        const filled = ev.base >= 2;
        notes[color].push({
          x: cursor + 1.1, y: yb + 4, info: `<b>Rest</b>, ${length}<br/>${info}`,
          marker: { symbol: restName, radius: REST_BOX * u, fillColor: filled ? color : "none", lineColor: color, lineWidth: filled ? 0 : 0.5 * u },
        });
        if (ev.dotted) dots.push({ x: cursor + 3.0, y: yb + 5, marker: { fillColor: color } });
      } else {
        const p = ev.pitch.pos;
        const hx = cursor + ev.acc * stretch + HEAD_HALF_W;
        const hy = yb + p;
        notes[color].push({
          x: hx, y: hy, info: `<b>${ev.pitch.name}</b>, ${length} note<br/>${info}`,
          marker: { symbol: ev.base >= 2 ? "noteHollow" : "noteFilled", fillColor: color },
        });
        if (ev.sign) label(hx - HEAD_HALF_W - 1.05, hy + (ev.sign === "♭" ? 0.7 : 0), ev.sign, { ...glyph, color });
        if (ev.dotted) dots.push({ x: hx + HEAD_HALF_W + 0.9, y: hy + (((p % 2) + 2) % 2 === 0 ? 1 : 0), marker: { fillColor: color } });
        for (let L = -2; L >= p; L -= 2) seg(paths.ledger, hx - 1.9, yb + L, hx + 1.9, yb + L);
        for (let L = 10; L <= p; L += 2) seg(paths.ledger, hx - 1.9, yb + L, hx + 1.9, yb + L);
        if (ev.base < 4) {
          const sx = hx + ev.dir * (HEAD_HALF_W - 0.12);
          ev.stem = { x: sx, y0: hy + 0.35 * ev.dir, end: ev.dir > 0 ? Math.max(hy + 7, yb + 4) : Math.min(hy - 7, yb + 4) };
        }
      }
      cursor += ev.width * stretch;
    }

    // beams: stems meet one straight beam, gently sloped, never shorter than five and a half units
    for (const ev of bar.events) {
      if (ev.beamTo && ev.stem && ev.beamTo.stem) {
        const [a, b] = [ev.stem, ev.beamTo.stem];
        const slope = Math.max(-1.5, Math.min(1.5, b.end - a.end));
        const mid = (a.end + b.end) / 2;
        let [ya, yb2] = [mid - slope / 2, mid + slope / 2];
        const shift = ev.dir > 0 ? Math.max(0, a.y0 + 5.5 - ya, b.y0 + 5.5 - yb2) : Math.min(0, a.y0 - 5.5 - ya, b.y0 - 5.5 - yb2);
        [a.end, b.end] = [ya + shift, yb2 + shift];
        seg(colored("beam", bar.color), a.x - 0.12, a.end - ev.dir * 0.5, b.x + 0.12, b.end - ev.dir * 0.5);
      }
    }
    for (const ev of bar.events) {
      if (!ev.stem) continue;
      seg(colored("stem", bar.color), ev.stem.x, ev.stem.y0, ev.stem.x, ev.stem.end);
      if (ev.base <= 0.5 && !ev.beamTo && !ev.beamed) {
        for (let f = 0; f < (ev.base === 0.25 ? 2 : 1); f++) {
          const [x, y, d] = [ev.stem.x, ev.stem.end + ev.dir * f * -1.6, -ev.dir];
          colored("flag", bar.color).push([x, y], [x + 0.6, y + d * 1.3], [x + 1.7, y + d * 2.8], [x + 1.4, y + d * 4.4], null);
        }
      }
    }
    x0 += bar.natural * stretch;
    const barX = last && bar === staffBars[staffBars.length - 1] ? W - 1.15 : x0;
    seg(paths.bar, barX, yb, barX, yb + 8);
  }
  if (last) seg(paths.final, W - 0.4 * 1, yb, W - 0.4, yb + 8);
});

// Chart
const lineSeries = (data, width, color, type = "line") => ({
  type, data, color, lineWidth: width, linecap: "butt", enableMouseTracking: false, showInLegend: false,
  marker: { enabled: false }, states: { hover: { enabled: false }, inactive: { enabled: false } }, cropThreshold: Infinity,
});
const coloredSeries = (kind, width, type) => Object.entries(byColor[kind]).map(([color, list]) => lineSeries(list, width, color, type));
const repeatTargets = [...new Set(bars.map((b) => b.repeatOf).filter((r) => r != null))];
const noteSeries = (color, name, inLegend) => ({
  type: "scatter", name, data: notes[color], color, showInLegend: inLegend && notes[color].length > 0,
  marker: { symbol: "noteFilled", radius: HEAD_HALF_W * u, lineWidth: 0, states: { hover: { radiusPlus: 0, lineWidthPlus: 0 } } },
  tooltip: { headerFormat: "", pointFormat: "{point.info}" }, stickyTracking: false, findNearestPointBy: "xy",
});
const title = `${TUNE} · sheet-music-melody · javascript · highcharts · anyplot.ai`;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent", animation: false, margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: title, y: 30,
    style: { color: t.ink, fontSize: `${Math.round(22 * Math.min(1, 67 / title.length))}px`, fontWeight: "600" },
  },
  xAxis: { min: 0, max: W, visible: false, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  yAxis: { min: yMax - plotH / u, max: yMax, visible: false, startOnTick: false, endOnTick: false },
  legend: {
    enabled: repeatTargets.length > 0, floating: true, align: "left", verticalAlign: "top", layout: "horizontal",
    x: 0, y: MARGIN.top + (yMax - up - 1.7) * u - 16, padding: 4,
    itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "400" }, itemHoverStyle: { color: t.inkSoft },
  },
  tooltip: {
    backgroundColor: t.elevatedBg, borderColor: t.inkSoft, style: { color: t.ink, fontSize: "14px" },
  },
  plotOptions: {
    series: { animation: false, events: { legendItemClick: () => false } },
    scatter: { dataLabels: { allowOverlap: true } },
  },
  series: [
    lineSeries(paths.staff, Math.max(1.2, 0.13 * u), ink),
    lineSeries(paths.bar, Math.max(1.4, 0.16 * u), ink),
    lineSeries(paths.final, 0.8 * u, ink),
    lineSeries(paths.ledger, Math.max(1.4, 0.16 * u), ink),
    ...paths.clefs.map((clef) => lineSeries(clef, 0.42 * u, ink, "spline")),
    ...coloredSeries("stem", 0.22 * u),
    ...coloredSeries("beam", 0.95 * u),
    ...coloredSeries("flag", 0.42 * u, "spline"),
    noteSeries(ink, "Notes", false),
    noteSeries(accent, `Repeats measure ${repeatTargets.join(", ")} note for note`, true),
    {
      type: "scatter", data: dots, enableMouseTracking: false, showInLegend: false,
      marker: { symbol: "circle", radius: 0.34 * u, lineWidth: 0 },
    },
    {
      type: "scatter", data: texts, enableMouseTracking: false, showInLegend: false, marker: { enabled: false },
      dataLabels: {
        enabled: true, format: "{point.text}", verticalAlign: "middle", padding: 0, crop: false, overflow: "allow",
        allowOverlap: true, style: { textOutline: "none" },
      },
    },
  ],
});
