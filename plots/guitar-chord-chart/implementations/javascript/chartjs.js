// anyplot.ai
// guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
const t = window.ANYPLOT_TOKENS;

// Constants
const N_FRETS = 5; // frets drawn in every diagram
const OPEN_MIDI = { 6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64 }; // standard tuning E2 A2 D3 G3 B3 E4
const SHARP_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];
const FLAT_NAMES = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"];
const FLAT_KEYS = ["F", "B♭", "E♭", "A♭", "D♭", "G♭", "Dm", "Gm", "Cm", "Fm", "B♭m", "E♭m"]; // chords spelled with flats
const FINGER_NAMES = { 1: "index", 2: "middle", 3: "ring", 4: "little" };
// the text color, near-black or white, with the higher contrast on a fill
const textOn = (hex) => {
  const lin = (k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const lum = 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
  return (lum + 0.05) / 0.0573 > 1.05 / (lum + 0.05) ? "#1A1A17" : "#FFFFFF";
};

// Columns: set these to your data's column names
const CHORD = "Chord"; // role: chord
const STRING = "String"; // role: string
const FRET = "Fret"; // role: fret
const FINGER = "Finger"; // role: finger

// Data: replace this block with your own records, one object per row
// Chords of "Heron at Dawn", an invented campfire song; per chord, strings 6 to 1 as [fret, finger]
const shapes = [
  ["D", [[-1], [-1], [0], [2, 1], [3, 3], [2, 2]]],
  ["G", [[3, 2], [2, 1], [0], [0], [0], [3, 3]]],
  ["Em", [[0], [2, 2], [2, 3], [0], [0], [0]]],
  ["A", [[-1], [0], [2, 1], [2, 2], [2, 3], [0]]],
  ["Bm", [[-1], [2, 1], [4, 3], [4, 4], [3, 2], [2, 1]]],
  ["F♯m", [[2, 1], [4, 3], [4, 4], [2, 1], [2, 1], [2, 1]]],
  ["A7", [[-1], [0], [2, 2], [0], [2, 3], [0]]],
  ["D (barre)", [[-1], [5, 1], [7, 2], [7, 3], [7, 4], [5, 1]]],
];
const data = shapes.flatMap(([chord, strings]) =>
  strings.map(([fret, finger], i) => ({ [CHORD]: chord, [STRING]: 6 - i, [FRET]: fret, [FINGER]: finger ?? null })),
);

// Plot: reads only data and the constants above
const chords = [...new Set(data.map((d) => d[CHORD]))];
const cols = Math.min(chords.length, Math.ceil(Math.sqrt(chords.length * 2)));
const rows = Math.ceil(chords.length / cols);
const FRET_H = 1.3; // height of one fret space, in string spacings
const COL_PITCH = 8.2;
const ROW_PITCH = 1.3 * N_FRETS + 3.6;

const strings = [];
const frets = [];
const nut = [];
const openMarks = [];
const mutedMarks = [];
const dots = {}; // finger -> points
const barres = {}; // finger -> segments separated by GAP
const texts = []; // labels drawn by the inline plugin
const GAP = { x: null, y: null }; // breaks a line dataset between segments
const fingerColor = (f) => t.palette[f - 1] ?? t.inkSoft; // the same Imprint color for a finger everywhere

chords.forEach((chord, k) => {
  const rowsOf = data.filter((d) => d[CHORD] === chord && Number.isFinite(d[STRING]) && Number.isFinite(d[FRET]));
  const x0 = (k % cols) * COL_PITCH;
  const y0 = -Math.floor(k / cols) * ROW_PITCH;
  const sx = (s) => x0 + (6 - s);
  const pressed = rowsOf.filter((d) => d[FRET] > 0);
  const maxFret = pressed.length ? Math.max(...pressed.map((d) => d[FRET])) : 0;
  const start = maxFret <= N_FRETS ? 1 : Math.min(...pressed.map((d) => d[FRET]));
  const fy = (fret) => y0 - (fret - start + 0.5) * FRET_H;
  const bottom = y0 - N_FRETS * FRET_H;

  for (let s = 6; s >= 1; s--) strings.push({ x: sx(s), y: y0 }, { x: sx(s), y: bottom }, GAP);
  for (let j = start === 1 ? 1 : 0; j <= N_FRETS; j++) {
    frets.push({ x: sx(6), y: y0 - j * FRET_H }, { x: sx(1), y: y0 - j * FRET_H }, GAP);
  }
  if (start === 1) nut.push({ x: sx(6), y: y0 }, { x: sx(1), y: y0 }, GAP);
  else texts.push({ x: sx(6) - 0.45, y: fy(start), text: `${start} fr`, align: "right", size: 17, color: t.ink });
  texts.push({ x: x0 + 2.5, y: y0 + 1.25, text: String(chord), align: "center", size: 21, weight: "bold", color: t.ink });

  // A barre: one finger pressing several strings at one fret
  const covered = new Set();
  const byFinger = Object.groupBy(
    pressed.filter((d) => d[FINGER] != null),
    (d) => `${d[FINGER]}|${d[FRET]}`,
  );
  Object.values(byFinger)
    .filter((group) => group.length > 1)
    .forEach((group) => {
      const finger = group[0][FINGER];
      const [lo, hi] = [Math.min(...group.map((d) => d[STRING])), Math.max(...group.map((d) => d[STRING]))];
      const info = { chord, finger, fret: group[0][FRET], span: `strings ${hi}–${lo}` };
      // hover points every quarter string spacing, so the text answers along the whole bar
      const steps = (hi - lo) * 4;
      const along = Array.from({ length: steps + 1 }, (_, i) => ({ x: sx(hi) + (i / steps) * (sx(lo) - sx(hi)), y: fy(info.fret), ...info }));
      (barres[finger] ??= []).push(...along, GAP);
      group.forEach((d) => covered.add(d));
      texts.push({ x: (sx(hi) + sx(lo)) / 2, y: fy(info.fret), text: String(finger), align: "center", size: 17,
        weight: "bold", color: textOn(fingerColor(finger)) });
    });

  const spelling = FLAT_KEYS.includes(String(chord).match(/^[A-G][♯♭]?m?(?!aj)/)?.[0]) ? FLAT_NAMES : SHARP_NAMES;
  rowsOf.forEach((d) => {
    const s = d[STRING];
    if (d[FRET] < 0) mutedMarks.push({ x: sx(s), y: y0 + 0.5, chord, string: s });
    else {
      texts.push({ x: sx(s), y: bottom - 0.55, text: spelling[(OPEN_MIDI[s] + d[FRET]) % 12] ?? "", align: "center",
        size: 15, color: t.inkSoft });
      if (d[FRET] === 0) openMarks.push({ x: sx(s), y: y0 + 0.5, chord, string: s });
      else if (!covered.has(d)) {
        const finger = d[FINGER] ?? 0;
        (dots[finger] ??= []).push({ x: sx(s), y: fy(d[FRET]), chord, string: s, fret: d[FRET], finger });
        if (finger) texts.push({ x: sx(s), y: fy(d[FRET]), text: String(finger), align: "center", size: 17,
          weight: "bold", color: textOn(fingerColor(finger)) });
      }
    }
  });
});

// px per string spacing, read from the laid-out scales; dots and barres size from it
const unit = (chart) => {
  const { x, y } = chart.scales;
  const px = Math.min(Math.abs(x.getPixelForValue(1) - x.getPixelForValue(0)),
    Math.abs(y.getPixelForValue(0) - y.getPixelForValue(FRET_H)));
  return Number.isFinite(px) && px > 0 ? px : 45;
};
const dotRadius = (ctx) => 0.34 * unit(ctx.chart);
const markRadius = (ctx) => 0.2 * unit(ctx.chart);
const lineSet = (points, width) => ({ data: points, showLine: true, pointRadius: 0, pointHoverRadius: 0,
  borderColor: t.ink, borderWidth: width, pointHitRadius: 0, structural: true, order: 2 }); // higher order paints first, under the marks

const fingers = [...new Set([...Object.keys(dots), ...Object.keys(barres)].map(Number))].sort((a, b) => a - b);
const datasets = [
  lineSet(strings, 2),
  lineSet(frets, 2),
  lineSet(nut, 9),
  ...fingers.filter((f) => barres[f]).map((f) => ({
    ...lineSet(barres[f], (ctx) => 2 * dotRadius(ctx)),
    borderColor: fingerColor(f),
    borderCapStyle: "round",
    structural: false,
    order: 1,
    pointHitRadius: dotRadius,
  })),
  ...fingers.filter((f) => dots[f]).map((f) => ({
    label: f ? `${f} ${FINGER_NAMES[f] ?? "finger"}` : "Pressed, finger not given",
    data: dots[f],
    backgroundColor: fingerColor(f),
    borderColor: fingerColor(f),
    pointRadius: dotRadius,
    pointHoverRadius: dotRadius,
    inKey: true,
  })),
  { label: "Open string, rings", data: openMarks, pointStyle: "circle", backgroundColor: t.pageBg, borderColor: t.ink,
    borderWidth: 2.5, pointRadius: markRadius, pointHoverRadius: markRadius, inKey: true },
  { label: "Not played", data: mutedMarks, pointStyle: "crossRot", borderColor: t.ink, borderWidth: 3,
    pointRadius: markRadius, pointHoverRadius: markRadius, inKey: true },
];

const labelPlugin = {
  id: "chordLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.textBaseline = "middle";
    texts.forEach((l) => {
      ctx.font = `${l.weight ?? "normal"} ${l.size}px ${Chart.defaults.font.family}`;
      ctx.fillStyle = l.color;
      ctx.textAlign = l.align;
      ctx.fillText(l.text, scales.x.getPixelForValue(l.x), scales.y.getPixelForValue(l.y));
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [labelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: true },
    layout: { padding: { left: 24, right: 24, top: 4, bottom: 8 } },
    scales: {
      x: { display: false, min: -1.9, max: (cols - 1) * COL_PITCH + 6.0 },
      y: { display: false, min: -((rows - 1) * ROW_PITCH + N_FRETS * FRET_H + 1.0), max: 2.0 },
    },
    plugins: {
      title: { display: true, text: "guitar-chord-chart · javascript · chartjs · anyplot.ai", color: t.ink,
        font: { size: 22, weight: "600" }, padding: { top: 14, bottom: 4 } },
      subtitle: { display: true, text: "Chords of “Heron at Dawn”, an invented campfire song", color: t.inkSoft,
        font: { size: 16 }, padding: { bottom: 6 } },
      legend: {
        position: "bottom",
        onClick: () => {}, // the key only explains; a click changes nothing
        onHover: () => {},
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, padding: 26,
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].inKey === true },
      },
      tooltip: {
        filter: (item) => !item.dataset.structural,
        usePointStyle: true,
        callbacks: {
          labelPointStyle: (item) => ({ pointStyle: item.raw.span ? "rectRounded" : "circle", rotation: 0 }),
          label: (item) => {
            const p = item.raw;
            if (p.span) return `${p.chord}: barre, finger ${p.finger} at fret ${p.fret}, ${p.span}`;
            if (p.fret) return `${p.chord}: string ${p.string}, fret ${p.fret}, finger ${p.finger || "–"}`;
            return `${p.chord}: string ${p.string}, ${item.dataset.label.toLowerCase()}`;
          },
        },
      },
    },
  },
});
