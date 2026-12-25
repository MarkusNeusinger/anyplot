// anyplot.ai
// bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const INK_MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";
const BRAND = t.palette[0];
const BRAND_TINT = "rgba(0, 158, 115, 0.14)";

// Constants
const TITLE = "bracket-tournament · javascript · chartjs · anyplot.ai";
const SUBTITLE = "Inter-hospital staff football cup · scores are goals; a level match was settled on penalties, noted beside it";

// Columns: set these to your data's column names
const ROUND = "Round"; // role: round
const MATCH = "Match"; // role: match
const TEAM_A = "Upper team"; // role: team_a
const TEAM_B = "Lower team"; // role: team_b
const SCORE_A = "Upper score"; // role: score_a
const SCORE_B = "Lower score"; // role: score_b
const WINNER = "Winner"; // role: winner
const TIEBREAK = "Tiebreak"; // role: tiebreak
const SEED_A = "Upper seed"; // role: seed_a
const SEED_B = "Lower seed"; // role: seed_b

// Data: replace this block with your own records, one object per row
const data = [
  { [ROUND]: 1, [MATCH]: 1, [TEAM_A]: "Riverside General", [TEAM_B]: "Pinecrest Maternity", [SCORE_A]: 4, [SCORE_B]: 0, [WINNER]: "Riverside General", [TIEBREAK]: null, [SEED_A]: 1, [SEED_B]: 16 },
  { [ROUND]: 1, [MATCH]: 2, [TEAM_A]: "Ashby Vale Hospital", [TEAM_B]: "Cranmoor Cottage", [SCORE_A]: 1, [SCORE_B]: 1, [WINNER]: "Cranmoor Cottage", [TIEBREAK]: "4–5 pen.", [SEED_A]: 8, [SEED_B]: 9 },
  { [ROUND]: 1, [MATCH]: 3, [TEAM_A]: "Elmcourt Clinic", [TEAM_B]: "Fenwick Heart Centre", [SCORE_A]: 2, [SCORE_B]: 1, [WINNER]: "Elmcourt Clinic", [TIEBREAK]: null, [SEED_A]: 5, [SEED_B]: 12 },
  { [ROUND]: 1, [MATCH]: 4, [TEAM_A]: "Harrowfield Children's", [TEAM_B]: "Brookhollow Hospice", [SCORE_A]: 3, [SCORE_B]: 2, [WINNER]: "Harrowfield Children's", [TIEBREAK]: null, [SEED_A]: 4, [SEED_B]: 13 },
  { [ROUND]: 1, [MATCH]: 5, [TEAM_A]: "Northgate Royal", [TEAM_B]: "Oakridge District", [SCORE_A]: 1, [SCORE_B]: 2, [WINNER]: "Oakridge District", [TIEBREAK]: null, [SEED_A]: 3, [SEED_B]: 14 },
  { [ROUND]: 1, [MATCH]: 6, [TEAM_A]: "Kestrel Bay Medical", [TEAM_B]: "Halden Park Rehab", [SCORE_A]: 3, [SCORE_B]: 1, [WINNER]: "Kestrel Bay Medical", [TIEBREAK]: null, [SEED_A]: 6, [SEED_B]: 11 },
  { [ROUND]: 1, [MATCH]: 7, [TEAM_A]: "Larchmont Memorial", [TEAM_B]: "Wexley Teaching", [SCORE_A]: 0, [SCORE_B]: 2, [WINNER]: "Wexley Teaching", [TIEBREAK]: null, [SEED_A]: 7, [SEED_B]: 10 },
  { [ROUND]: 1, [MATCH]: 8, [TEAM_A]: "St. Brigid's Infirmary", [TEAM_B]: "Saltmarsh Infirmary", [SCORE_A]: 5, [SCORE_B]: 1, [WINNER]: "St. Brigid's Infirmary", [TIEBREAK]: null, [SEED_A]: 2, [SEED_B]: 15 },
  { [ROUND]: 2, [MATCH]: 1, [TEAM_A]: "Riverside General", [TEAM_B]: "Cranmoor Cottage", [SCORE_A]: 3, [SCORE_B]: 1, [WINNER]: "Riverside General", [TIEBREAK]: null, [SEED_A]: 1, [SEED_B]: 9 },
  { [ROUND]: 2, [MATCH]: 2, [TEAM_A]: "Elmcourt Clinic", [TEAM_B]: "Harrowfield Children's", [SCORE_A]: 2, [SCORE_B]: 2, [WINNER]: "Harrowfield Children's", [TIEBREAK]: "2–4 pen.", [SEED_A]: 5, [SEED_B]: 4 },
  { [ROUND]: 2, [MATCH]: 3, [TEAM_A]: "Oakridge District", [TEAM_B]: "Kestrel Bay Medical", [SCORE_A]: 0, [SCORE_B]: 1, [WINNER]: "Kestrel Bay Medical", [TIEBREAK]: null, [SEED_A]: 14, [SEED_B]: 6 },
  { [ROUND]: 2, [MATCH]: 4, [TEAM_A]: "Wexley Teaching", [TEAM_B]: "St. Brigid's Infirmary", [SCORE_A]: 1, [SCORE_B]: 3, [WINNER]: "St. Brigid's Infirmary", [TIEBREAK]: null, [SEED_A]: 10, [SEED_B]: 2 },
  { [ROUND]: 3, [MATCH]: 1, [TEAM_A]: "Riverside General", [TEAM_B]: "Harrowfield Children's", [SCORE_A]: 1, [SCORE_B]: 2, [WINNER]: "Harrowfield Children's", [TIEBREAK]: null, [SEED_A]: 1, [SEED_B]: 4 },
  { [ROUND]: 3, [MATCH]: 2, [TEAM_A]: "Kestrel Bay Medical", [TEAM_B]: "St. Brigid's Infirmary", [SCORE_A]: 0, [SCORE_B]: 2, [WINNER]: "St. Brigid's Infirmary", [TIEBREAK]: null, [SEED_A]: 6, [SEED_B]: 2 },
  { [ROUND]: 4, [MATCH]: 1, [TEAM_A]: "Harrowfield Children's", [TEAM_B]: "St. Brigid's Infirmary", [SCORE_A]: 2, [SCORE_B]: 1, [WINNER]: "Harrowfield Children's", [TIEBREAK]: null, [SEED_A]: 4, [SEED_B]: 2 },
];

// Plot: reads only data and the constants above
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const PAD = 24;
const AREA_W = window.ANYPLOT_SIZE.width - 2 * PAD;
const FAMILY = Chart.defaults.font.family;
const FONT = { name: 15, seed: 11, score: 16, note: 12, champ: 20, sub: 13 };

// Text widths decide the slot width, so the longest name and its score always fit
const measureCtx = document.createElement("canvas").getContext("2d");
const textW = (s, size, weight = 400) => {
  measureCtx.font = `${weight} ${size}px ${FAMILY}`;
  return measureCtx.measureText(s).width;
};
const show = (v) => (v == null ? "" : String(v));

const rows = data.filter((d) => Number.isFinite(d[ROUND]) && Number.isFinite(d[MATCH]));
const rounds = [...new Set(rows.map((d) => d[ROUND]))].sort((a, b) => a - b);
const R = rounds.length;
const col = (d) => rounds.indexOf(d[ROUND]);
// A match sits centered between the two matches that feed it: its center in units of first-round match pitch
const center = (d) => (d[MATCH] - 0.5) * 2 ** col(d);
const findMatch = (c, m) => rows.find((d) => col(d) === c && d[MATCH] === m);

const finalMatch = rows.filter((d) => col(d) === R - 1).sort((a, b) => a[MATCH] - b[MATCH])[0];
const champion = finalMatch ? finalMatch[WINNER] ?? null : null;
const onPath = (name) => champion != null && name === champion;

const slots = rows.flatMap((d) => [
  { d, side: "a", name: show(d[TEAM_A]), score: show(d[SCORE_A]), seed: show(d[SEED_A]) },
  { d, side: "b", name: show(d[TEAM_B]), score: show(d[SCORE_B]), seed: show(d[SEED_B]) },
]);
const seedW = Math.max(0, ...slots.map((s) => textW(s.seed, FONT.seed)));
const nameW = Math.max(0, ...slots.map((s) => textW(s.name, FONT.name, 700)));
const scoreW = Math.max(0, ...slots.map((s) => textW(s.score, FONT.score, 700)));
const noteW = Math.max(0, ...rows.map((d) => textW(show(d[TIEBREAK]), FONT.note)));
const seedCol = seedW > 0 ? seedW + 8 : 0;
const slotW = 12 + seedCol + nameW + 16 + scoreW + 12;
const wins = rows.filter((d) => onPath(d[WINNER])).length;
const champSub = champion == null ? "" : `${wins} ${wins === 1 ? "win" : "wins"}`;
const champW = Math.max(slotW * 0.8, textW(show(champion), FONT.champ, 700) + 36);
const gap = Math.max(40, (AREA_W - R * slotW - champW) / R);
const pitch = slotW + gap;
const colX = (c) => c * pitch;
const turnDx = Math.min(gap - 14, Math.max(gap / 2, noteW + 16));

const nPos = Math.max(2 ** (R - 1), ...rows.map((d) => d[MATCH] * 2 ** col(d)));
const pitchPx = (window.ANYPLOT_SIZE.height - 170) / nPos;
const SH = Math.min(0.36, 46 / pitchPx); // slot height in pitch units

const rect = (x0, x1, y0, y1) => [
  { x: x0, y: y0 }, { x: x1, y: y0 }, { x: x1, y: y1 }, { x: x0, y: y1 }, { x: x0, y: y0 },
];
const shape = { type: "scatter", showLine: true, pointRadius: 0, pointHoverRadius: 0, pointHitRadius: 0 };

const datasets = [];
// Connectors: from the seam of each match to the vertical middle of the slot its winner fills
rows.forEach((d) => {
  const c = col(d);
  const x1 = colX(c) + slotW;
  const y = center(d);
  const green = onPath(d[WINNER]);
  let path = null;
  if (c < R - 1) {
    const target = findMatch(c + 1, Math.ceil(d[MATCH] / 2));
    if (target) {
      const ty = center(target) + (d[MATCH] % 2 === 1 ? -SH / 2 : SH / 2);
      path = [{ x: x1, y }, { x: x1 + turnDx, y }, { x: x1 + turnDx, y: ty }, { x: colX(c + 1), y: ty }];
    }
  } else if (d === finalMatch && champion != null) {
    path = [{ x: x1, y }, { x: colX(R), y }];
  }
  if (path) {
    datasets.push({
      ...shape, label: `${show(d[WINNER])} advances`, data: path, fill: false,
      borderColor: green ? BRAND : INK_MUTED, borderWidth: green ? 3.5 : 1.5, order: green ? 2 : 5,
    });
  }
});
// Slots: two equal boxes per match, touching at the seam
slots.forEach((s) => {
  const x0 = colX(col(s.d));
  const y = center(s.d);
  const [y0, y1] = s.side === "a" ? [y - SH, y] : [y, y + SH];
  const green = onPath(s.name);
  datasets.push({
    ...shape, label: s.name, data: rect(x0, x0 + slotW, y0, y1), fill: "shape",
    backgroundColor: green ? BRAND_TINT : t.elevatedBg,
    borderColor: green ? BRAND : INK_MUTED, borderWidth: green ? 3 : 1.25, order: green ? 1 : 4,
  });
});
// Champion's box after the final
const champBox = finalMatch && champion != null
  ? { x0: colX(R), x1: colX(R) + champW, y0: center(finalMatch) - SH, y1: center(finalMatch) + SH }
  : null;
if (champBox) {
  datasets.push({
    ...shape, label: `Champion: ${champion}`, data: rect(champBox.x0, champBox.x1, champBox.y0, champBox.y1),
    fill: "shape", backgroundColor: BRAND_TINT, borderColor: BRAND, borderWidth: 3.5, order: 0,
  });
}

const yTop = Math.min(...rows.map((d) => center(d) - SH)) - 0.06;
const yBottom = Math.max(...rows.map((d) => center(d) + SH)) + 0.06;

const roundName = (c) => {
  const k = R - 1 - c;
  if (k === 0) return "Final";
  if (k === 1) return "Semifinals";
  if (k === 2) return "Quarterfinals";
  return `Round of ${2 ** (k + 1)}`;
};
const headers = rounds.map((_, c) => ({ value: colX(c) + slotW / 2, label: roundName(c) }));
if (champBox) headers.push({ value: (champBox.x0 + champBox.x1) / 2, label: "Champion" });

// Names, seeds, scores and tiebreak notes, written into the slots the datasets drew
const slotText = {
  id: "slotText",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (x) => scales.x.getPixelForValue(x);
    const py = (y) => scales.y.getPixelForValue(y);
    const font = (size, weight = 400) => `${weight} ${size}px ${FAMILY}`;
    ctx.save();
    ctx.textBaseline = "middle";
    slots.forEach((s) => {
      const x0 = px(colX(col(s.d)));
      const x1 = px(colX(col(s.d)) + slotW);
      const yMid = py(center(s.d) + (s.side === "a" ? -SH / 2 : SH / 2));
      const won = s.d[WINNER] != null && s.name === s.d[WINNER];
      if (s.seed) {
        ctx.font = font(FONT.seed);
        ctx.fillStyle = INK_MUTED;
        ctx.textAlign = "right";
        ctx.fillText(s.seed, x0 + 12 + seedW, yMid + 1);
      }
      ctx.textAlign = "left";
      ctx.font = font(FONT.name, won ? 700 : 400);
      ctx.fillStyle = won ? t.ink : INK_MUTED;
      ctx.fillText(s.name, x0 + 12 + seedCol, yMid);
      ctx.textAlign = "right";
      ctx.font = font(FONT.score, won ? 700 : 400);
      ctx.fillText(s.score, x1 - 12, yMid);
    });
    rows.forEach((d) => {
      const note = show(d[TIEBREAK]);
      if (!note) return;
      // beside the match, on the side away from the connector's vertical leg
      const up = d[MATCH] % 2 === 1 || col(d) === R - 1;
      ctx.font = font(FONT.note, 600);
      ctx.fillStyle = t.inkSoft;
      ctx.textAlign = "left";
      ctx.fillText(note, px(colX(col(d)) + slotW) + 6, py(center(d) + (up ? -SH / 2 : SH / 2)));
    });
    if (champBox) {
      const cx = px((champBox.x0 + champBox.x1) / 2);
      const cy = py(center(finalMatch));
      ctx.textAlign = "center";
      ctx.font = font(FONT.champ, 700);
      ctx.fillStyle = t.ink;
      ctx.fillText(show(champion), cx, cy - 10);
      ctx.font = font(FONT.sub);
      ctx.fillStyle = t.inkSoft;
      ctx.fillText(champSub, cx, cy + 16);
    }
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [slotText],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: PAD, right: PAD, top: 6, bottom: PAD } },
    plugins: {
      title: { display: true, text: TITLE, color: t.ink, font: { size: 22, weight: "bold" }, padding: { top: 8, bottom: 4 } },
      subtitle: { display: true, text: SUBTITLE, color: t.inkSoft, font: { size: 15 }, padding: { bottom: 14 } },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        position: "top",
        min: 0,
        max: AREA_W,
        grid: { display: false },
        border: { display: false },
        afterBuildTicks: (axis) => {
          axis.ticks = headers.map((h) => ({ value: h.value }));
        },
        ticks: {
          autoSkip: false,
          maxRotation: 0,
          color: t.ink,
          font: { size: 17, weight: "bold" },
          callback: (_, i) => headers[i]?.label ?? "",
        },
      },
      y: { type: "linear", reverse: true, min: yTop, max: yBottom, display: false },
    },
  },
});
