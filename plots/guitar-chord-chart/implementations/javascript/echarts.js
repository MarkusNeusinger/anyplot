// anyplot.ai
// guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const FRETS_SHOWN = 5; // every diagram shows at least this many fret spaces
const OPEN_MIDI = { 6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64 }; // standard tuning E2 A2 D3 G3 B3 E4
const SHARP_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];
const FLAT_NAMES = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"];
const FLAT_KEYS = ["F", "Dm", "Gm", "Cm", "Fm"]; // keys without ♭ in the root that are still spelled with flats
const FINGER_NAMES = { 1: "index", 2: "middle", 3: "ring", 4: "little" };
const CROSS = "path://M2,0 L5,3 L8,0 L10,2 L7,5 L10,8 L8,10 L5,7 L2,10 L0,8 L3,5 L0,2 Z";
const luminance = (hex) => {
  const lin = [0, 1, 2].map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
};

// Columns: set these to your data's column names
const CHORD = "Chord"; // role: chord
const STRING = "String"; // role: string
const FRET = "Fret"; // role: fret
const FINGER = "Finger"; // role: finger

// Data: replace this block with your own records, one object per row
const data = [
  ["G", [3, 2, 0, 0, 0, 3], [2, 1, null, null, null, 3]],
  ["C", [-1, 3, 2, 0, 1, 0], [null, 3, 2, null, 1, null]],
  ["D", [-1, -1, 0, 2, 3, 2], [null, null, null, 1, 3, 2]],
  ["Em", [0, 2, 2, 0, 0, 0], [null, 2, 3, null, null, null]],
  ["Am", [-1, 0, 2, 2, 1, 0], [null, null, 2, 3, 1, null]],
  ["F", [1, 3, 3, 2, 1, 1], [1, 3, 4, 2, 1, 1]],
  ["Bm", [-1, 2, 4, 4, 3, 2], [null, 1, 3, 4, 2, 1]],
  ["C♯m", [-1, 4, 6, 6, 5, 4], [null, 1, 3, 4, 2, 1]],
].flatMap(([chord, frets, fingers]) =>
  frets.map((fret, i) => ({ [CHORD]: chord, [STRING]: 6 - i, [FRET]: fret, [FINGER]: fingers[i] })),
);

// Plot: reads only data and the constants above
const { width: W, height: H } = window.ANYPLOT_SIZE;
const rows = data.filter((d) => d[CHORD] != null && d[STRING] != null && d[FRET] != null);
const chords = [...new Set(rows.map((d) => d[CHORD]))];
const stringCount = Math.max(...rows.map((d) => d[STRING]));
const spans = chords.map((c) => {
  const pressed = rows.filter((d) => d[CHORD] === c && d[FRET] > 0).map((d) => d[FRET]);
  return pressed.length ? Math.max(...pressed) - Math.min(...pressed) + 1 : 1;
});
const fretCount = Math.max(FRETS_SHOWN, ...spans);
const fingerColor = (f) => t.palette[(((Math.round(f) - 1) % t.palette.length) + t.palette.length) % t.palette.length];
const textOn = (hex) => {
  const l = luminance(hex);
  return (l + 0.05) / 0.05 >= 1.05 / (l + 0.05) ? "#1A1A17" : "#FAF8F1"; // the two page colors, whichever reads better on the fill
};

// Layout: one cell per chord, every diagram the same size
const rowCount = Math.ceil(chords.length / 6);
const colCount = Math.ceil(chords.length / rowCount);
const top0 = 112;
const bottom0 = 78;
const cellW = (W - 80) / colCount;
const cellH = (H - top0 - bottom0) / rowCount;
const nameH = 44;
const markH = 30;
const notesH = 30;
const fretAvail = (cellH - nameH - markH - notesH - 12) / fretCount;
const gap = Math.min((cellW - 110) / Math.max(stringCount - 1, 1), fretAvail / 1.15);
const fretH = gap * 1.15;
const dot = 0.74 * Math.min(gap, fretH);
const gridW = gap * (stringCount - 1);
const gridH = fretH * fretCount;

const lineItems = [];
const barres = [];
const dotsByFinger = new Map();
const opens = [];
const mutes = [];
const labels = [];

chords.forEach((chord, ci) => {
  const cx = 40 + cellW * ((ci % colCount) + 0.5);
  const blockTop = top0 + cellH * Math.floor(ci / colCount) + (cellH - (nameH + markH + gridH + notesH)) / 2;
  const left = cx - gridW / 2;
  const topY = blockTop + nameH + markH;
  const xOf = (s) => left + (stringCount - s) * gap;
  const own = rows.filter((d) => d[CHORD] === chord);
  const pressed = own.filter((d) => d[FRET] > 0);
  const frets = pressed.map((d) => d[FRET]);
  const atNut = !frets.length || Math.max(...frets) <= fretCount;
  const base = atNut ? 1 : Math.min(...frets);
  const yOf = (f) => topY + (f - base + 0.5) * fretH;

  // Strings, frets and the nut (a thick top line) or a thin top line with the starting fret
  for (let s = 1; s <= stringCount; s++) {
    lineItems.push({ coords: [[xOf(s), topY], [xOf(s), topY + gridH]], lineStyle: { width: 2 } });
  }
  for (let k = 0; k <= fretCount; k++) {
    const nut = k === 0 && atNut;
    lineItems.push({
      coords: [[left - (nut ? 1.5 : 0), topY + k * fretH], [left + gridW + (nut ? 1.5 : 0), topY + k * fretH]],
      lineStyle: { width: nut ? 8 : 2 },
    });
  }
  if (!atNut) {
    labels.push({ value: [left - 14, topY + fretH / 2], label: { formatter: `${base} fr`, align: "right", fontSize: 16, color: t.ink } });
  }
  labels.push({ value: [cx, blockTop + nameH / 2], label: { formatter: chord, fontSize: 26, fontWeight: "bold", color: t.ink } });

  // Barres: one finger pressing two or more strings at the same fret
  const barreFingers = new Set();
  [...new Set(pressed.map((d) => d[FINGER]).filter((f) => f != null))].forEach((f) => {
    const held = pressed.filter((d) => d[FINGER] === f);
    if (held.length > 1 && new Set(held.map((d) => d[FRET])).size === 1) {
      barreFingers.add(f);
      const xs = held.map((d) => xOf(d[STRING]));
      const y = yOf(held[0][FRET]);
      const color = fingerColor(f);
      barres.push({ coords: [[Math.min(...xs), y], [Math.max(...xs), y]], lineStyle: { color, width: dot } });
      labels.push({
        value: [(Math.min(...xs) + Math.max(...xs)) / 2, y],
        label: { formatter: String(f), fontSize: 16, fontWeight: "bold", color: textOn(color) },
      });
    }
  });

  // Dots, open strings, unplayed strings and the sounding notes
  const name = chord.match(/^([A-G][♯♭]?)(m(?!aj))?/);
  const key = name ? name[1] + (name[2] || "") : "";
  const spell = /♭/.test(key) || FLAT_KEYS.includes(key) ? FLAT_NAMES : SHARP_NAMES;
  own.forEach((d) => {
    const x = xOf(d[STRING]);
    if (d[FRET] < 0) mutes.push([x, topY - markH / 2 - 2]);
    else if (d[FRET] === 0) opens.push([x, topY - markH / 2 - 2]);
    else if (!barreFingers.has(d[FINGER])) {
      const f = d[FINGER] ?? null;
      if (!dotsByFinger.has(f)) dotsByFinger.set(f, []);
      dotsByFinger.get(f).push({ value: [x, yOf(d[FRET])], label: { show: f != null } });
    }
    if (d[FRET] >= 0 && OPEN_MIDI[d[STRING]] != null) {
      const midi = OPEN_MIDI[d[STRING]] + Math.round(d[FRET]);
      labels.push({ value: [x, topY + gridH + notesH / 2 + 4], label: { formatter: spell[midi % 12], fontSize: 14, color: t.inkSoft } });
    }
  });
});

const fingers = [...new Set(rows.map((d) => d[FINGER]).filter((f) => f != null))].sort((a, b) => a - b);
const fingerName = (f) => `${f} ${FINGER_NAMES[f] ?? "finger"}`;

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  textStyle: { color: t.inkSoft },
  title: {
    text: "guitar-chord-chart · javascript · echarts · anyplot.ai",
    subtext: "Campfire club starter sheet: open chords, barres and one shape up the neck",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  legend: {
    bottom: 22,
    left: "center",
    selectedMode: false, // the key only explains; a click must not hide a finger's dots and leave its barre
    itemGap: 30,
    itemWidth: 22,
    itemHeight: 22,
    textStyle: { color: t.ink, fontSize: 16 },
    data: [...fingers.map(fingerName), "open string", "string not played"],
  },
  grid: { left: 0, right: 0, top: 0, bottom: 0 },
  xAxis: { type: "value", min: 0, max: W, show: false },
  yAxis: { type: "value", min: 0, max: H, inverse: true, show: false },
  series: [
    {
      type: "lines",
      coordinateSystem: "cartesian2d",
      silent: true,
      z: 1,
      lineStyle: { color: t.ink, opacity: 1, cap: "butt" },
      data: lineItems,
    },
    {
      type: "lines",
      coordinateSystem: "cartesian2d",
      silent: true,
      z: 3,
      lineStyle: { opacity: 1, cap: "round" },
      data: barres,
    },
    ...[...dotsByFinger.entries()].map(([f, points]) => ({
      type: "scatter",
      name: f == null ? "finger not given" : fingerName(f),
      z: 4,
      symbolSize: dot,
      itemStyle: { color: f == null ? t.ink : fingerColor(f), opacity: 1 },
      label: {
        show: true,
        position: "inside",
        formatter: String(f),
        fontSize: 16,
        fontWeight: "bold",
        color: f == null ? t.pageBg : textOn(fingerColor(f)),
        opacity: 1,
      },
      data: points,
    })),
    ...fingers
      .filter((f) => !dotsByFinger.has(f))
      .map((f) => ({ type: "scatter", name: fingerName(f), itemStyle: { color: fingerColor(f) }, data: [] })),
    {
      type: "scatter",
      name: "open string",
      z: 4,
      symbol: "circle",
      symbolSize: 17,
      itemStyle: { color: "transparent", borderColor: t.ink, borderWidth: 2.5, opacity: 1 },
      data: opens,
    },
    {
      type: "scatter",
      name: "string not played",
      z: 4,
      symbol: CROSS,
      symbolSize: 16,
      itemStyle: { color: t.ink, opacity: 1 },
      data: mutes,
    },
    {
      type: "scatter",
      silent: true,
      z: 5,
      symbolSize: 0,
      itemStyle: { color: "transparent" },
      label: { show: true, position: "inside", opacity: 1 },
      data: labels,
    },
  ],
});
