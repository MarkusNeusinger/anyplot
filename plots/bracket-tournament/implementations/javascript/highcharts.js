// anyplot.ai
// bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Constants
const SCORE_NOTE =
  "Chess engine knockout · scores count games won in each 10-game match (draws not counted) · a level match went to a blitz playoff";
const ROUND_NAMES = { 2: "Final", 4: "Semifinals", 8: "Quarterfinals" };

// Columns: set these to your data's column names
const ROUND = "Round"; // role: round
const MATCH = "Match"; // role: match
const ENGINE_A = "Upper engine"; // role: team_a
const ENGINE_B = "Lower engine"; // role: team_b
const GAMES_A = "Games won, upper"; // role: score_a
const GAMES_B = "Games won, lower"; // role: score_b
const WINNER = "Winner"; // role: winner
const PLAYOFF = "Playoff"; // role: tiebreak
const SEED_A = "Seed, upper"; // role: seed_a
const SEED_B = "Seed, lower"; // role: seed_b

// Data: replace this block with your own records, one object per match
const data = [
  [1, 1, "Rookmoss", "Kingthicket", 4, 1, "Rookmoss", null, 1, 16],
  [1, 2, "Stalemoor", "Skewerling", 2, 2, "Skewerling", "blitz 1–3", 8, 9],
  [1, 3, "Plyburrow", "Fianchip", 3, 1, "Plyburrow", null, 5, 12],
  [1, 4, "Pawnquill", "Bitbramble", 1, 2, "Bitbramble", null, 4, 13],
  [1, 5, "Quartzbit", "Checkbriar", 3, 2, "Quartzbit", null, 6, 11],
  [1, 6, "Knightfern", "Prunewick", 3, 0, "Knightfern", null, 3, 14],
  [1, 7, "Evalark", "Tablebard", 1, 3, "Tablebard", null, 7, 10],
  [1, 8, "Zugthistle", "Castle Moth", 4, 2, "Zugthistle", null, 2, 15],
  [2, 1, "Rookmoss", "Skewerling", 3, 1, "Rookmoss", null, 1, 9],
  [2, 2, "Plyburrow", "Bitbramble", 3, 1, "Plyburrow", null, 5, 13],
  [2, 3, "Quartzbit", "Knightfern", 1, 3, "Knightfern", null, 6, 3],
  [2, 4, "Tablebard", "Zugthistle", 2, 2, "Zugthistle", "blitz 1–2", 10, 2],
  [3, 1, "Rookmoss", "Plyburrow", 2, 1, "Rookmoss", null, 1, 5],
  [3, 2, "Knightfern", "Zugthistle", 3, 1, "Knightfern", null, 3, 2],
  [4, 1, "Rookmoss", "Knightfern", 2, 2, "Knightfern", "blitz 0–2", 1, 3],
].map(([round, match, a, b, sa, sb, winner, playoff, seedA, seedB]) => ({
  [ROUND]: round,
  [MATCH]: match,
  [ENGINE_A]: a,
  [ENGINE_B]: b,
  [GAMES_A]: sa,
  [GAMES_B]: sb,
  [WINNER]: winner,
  [PLAYOFF]: playoff,
  [SEED_A]: seedA,
  [SEED_B]: seedB,
}));

// Plot: reads only data and the constants above
const MARGIN = { top: 104, right: 24, bottom: 24, left: 24 };
const plotW = SIZE.width - MARGIN.left - MARGIN.right;
const plotH = SIZE.height - MARGIN.top - MARGIN.bottom;
// Round index from the ranked round values; match positions keep their gaps (an unplayed match) unless
// the numbers span more slots than the first round has, and are then ranked too
const valid = data.filter((d) => Number.isFinite(d[ROUND]) && Number.isFinite(d[MATCH]));
const roundValues = [...new Set(valid.map((d) => d[ROUND]))].sort((a, b) => a - b);
const nRounds = Math.max(1, roundValues.length);
const matchValues = [...new Set(valid.map((d) => d[MATCH]))].sort((a, b) => a - b);
const keepGaps = matchValues.at(-1) - matchValues[0] < 2 ** (nRounds - 1);
const matches = valid.map((d) => ({
  ...d,
  roundIdx: roundValues.indexOf(d[ROUND]) + 1,
  matchIdx: keepGaps ? d[MATCH] - matchValues[0] + 1 : matchValues.indexOf(d[MATCH]) + 1,
}));
const nCols = 2 * nRounds - 1;
const colW = plotW / nCols;
const slotW = colW * 0.82;

// Text sizes follow the longest name, so every name fits its slot
const names = matches.flatMap((d) => [d[ENGINE_A], d[ENGINE_B]]).filter((n) => n != null);
const longest = Math.max(6, ...names.map((n) => String(n).length));
const hasSeeds = matches.some((d) => d[SEED_A] != null || d[SEED_B] != null);
const seedW = hasSeeds ? 26 : 0;
const namePx = Math.max(10, Math.min(16, Math.floor((slotW - seedW - 48) / (longest * 0.6))));

// Layout: two-sided bracket, first half of each round on the left, final in the center
const areaTop = 46;
const areaH = plotH - areaTop;
const perSide = 2 ** (nRounds - 2);
const unit = areaH / perSide;
const slotH = Math.min(38, unit * 0.36);
const halfOf = (r) => 2 ** (nRounds - r) / 2;
const place = (r, m) => {
  if (r === nRounds) return { col: nRounds - 1, y: areaTop + areaH / 2, side: 0 };
  const left = m <= halfOf(r);
  const k = left ? m : m - halfOf(r);
  return { col: left ? r - 1 : nCols - r, y: areaTop + (k - 0.5) * 2 ** (r - 1) * unit, side: left ? -1 : 1 };
};
const box = (p) => {
  const cx = (p.col + 0.5) * colW;
  return { ...p, cx, x0: cx - slotW / 2, x1: cx + slotW / 2 };
};

const finalMatch = matches.find((d) => d.roundIdx === nRounds);
const champion = finalMatch ? finalMatch[WINNER] : null;
const byKey = new Map(matches.map((d) => [`${d.roundIdx}-${d.matchIdx}`, d]));

const fills = [];
const borders = [];
const pathBorders = [];
const links = [];
const pathLinks = [];
const labels = [];
const notes = [];
const rect = (x0, y0, x1, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0], null];

matches.forEach((d) => {
  const p = box(place(d.roundIdx, d.matchIdx));
  const slots = [
    { team: d[ENGINE_A], score: d[GAMES_A], seed: d[SEED_A], top: p.y - slotH },
    { team: d[ENGINE_B], score: d[GAMES_B], seed: d[SEED_B], top: p.y },
  ];
  slots.forEach((s) => {
    const mid = s.top + slotH / 2;
    const won = s.team != null && s.team === d[WINNER];
    const weight = won ? "700" : "400";
    const color = won ? t.ink : t.inkSoft;
    // A slot's fill is one thick line; linecap "square" leaves the SVG default butt cap, flush with the slot edge
    fills.push([p.x0, mid], [p.x1, mid], null);
    if (champion != null && s.team === champion) pathBorders.push(...rect(p.x0, s.top, p.x1, s.top + slotH));
    if (s.seed != null) {
      labels.push({ x: p.x0 + 9, y: mid, name: String(s.seed), align: "left", size: namePx - 3, weight: "400", color: t.inkSoft });
    }
    labels.push({ x: p.x0 + 9 + seedW, y: mid, name: s.team ?? "", align: "left", size: namePx, weight, color });
    labels.push({ x: p.x1 - 10, y: mid, name: s.score ?? "", align: "right", size: namePx, weight, color });
  });
  borders.push(...rect(p.x0, p.y - slotH, p.x1, p.y + slotH), [p.x0, p.y], [p.x1, p.y], null);
  if (d[PLAYOFF] != null && d[PLAYOFF] !== "") {
    notes.push({ x: p.x0 + 4, y: p.y + slotH + 14, name: d[PLAYOFF] });
  }

  // Connector: from where the two slots meet to the middle of the slot the winner fills
  const nextIdx = Math.ceil(d.matchIdx / 2);
  if (!byKey.has(`${d.roundIdx + 1}-${nextIdx}`)) return;
  const q = box(place(d.roundIdx + 1, nextIdx));
  const ty = d.matchIdx % 2 === 1 ? q.y - slotH / 2 : q.y + slotH / 2;
  const exitX = p.side < 0 ? p.x1 : p.x0;
  const entryX = q.x0 > exitX ? q.x0 : q.x1;
  const midX = (exitX + entryX) / 2;
  const segment = [[exitX, p.y], [midX, p.y], [midX, ty], [entryX, ty], null];
  (champion != null && d[WINNER] === champion ? pathLinks : links).push(...segment);
});

// Champion's box beside the final, on the side of the champion's slot
const CHAMP_H = 64;
const champBox = [];
const champFill = [];
if (finalMatch && champion != null) {
  const f = box(place(nRounds, finalMatch.matchIdx));
  const upper = finalMatch[ENGINE_A] === champion;
  const gap = 48;
  const y0 = upper ? f.y - slotH - gap - CHAMP_H : f.y + slotH + gap;
  champFill.push([f.x0, y0 + CHAMP_H / 2], [f.x1, y0 + CHAMP_H / 2]);
  champBox.push(...rect(f.x0, y0, f.x1, y0 + CHAMP_H));
  pathLinks.push([f.cx, upper ? f.y - slotH : f.y + slotH], [f.cx, upper ? y0 + CHAMP_H : y0], null);
  labels.push({ x: f.cx, y: y0 + 20, name: "CHAMPION", align: "center", size: 12, weight: "600", color: t.inkSoft });
  labels.push({ x: f.cx, y: y0 + 43, name: champion, align: "center", size: namePx + 4, weight: "700", color: t.ink });
}

// Round names above their columns
for (let r = 1; r <= nRounds; r++) {
  const teams = 2 ** (nRounds - r + 1);
  const title = ROUND_NAMES[teams] ?? `Round of ${teams}`;
  const cols = r === nRounds ? [nRounds - 1] : [r - 1, nCols - r];
  cols.forEach((c) => labels.push({ x: (c + 0.5) * colW, y: 14, name: title, align: "center", size: 16, weight: "600", color: t.ink }));
}

const muted = Highcharts.color(t.inkSoft).setOpacity(0.6).get();
const textSeries = (points, extra) => ({
  type: "scatter",
  marker: { enabled: false },
  data: points.map((l) => ({
    x: l.x,
    y: l.y,
    name: String(l.name),
    dataLabels: { align: l.align, style: { fontSize: `${l.size}px`, fontWeight: l.weight, color: l.color } },
  })),
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    verticalAlign: "middle",
    allowOverlap: true,
    crop: false,
    overflow: "allow",
    padding: 0,
    x: 0,
    y: 0,
    style: { textOutline: "none" },
    ...extra,
  },
});
const noteSeries = textSeries(
  notes.map((n) => ({ ...n, align: "left", size: 14, weight: "400", color: t.inkSoft })),
  { style: { textOutline: "none", fontStyle: "italic" } },
);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bracket-tournament · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: { text: SCORE_NOTE, style: { color: t.inkSoft, fontSize: "15px" } },
  xAxis: { visible: false, min: 0, max: plotW, minPadding: 0, maxPadding: 0, startOnTick: false, endOnTick: false },
  yAxis: {
    visible: false,
    reversed: true,
    min: 0,
    max: plotH,
    minPadding: 0,
    maxPadding: 0,
    startOnTick: false,
    endOnTick: false,
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false, cropThreshold: Infinity, turboThreshold: 0, states: { inactive: { opacity: 1 } } },
    line: { marker: { enabled: false }, linecap: "square", connectNulls: false },
  },
  series: [
    { type: "line", data: fills, color: t.elevatedBg, lineWidth: slotH },
    { type: "line", data: champFill, color: t.elevatedBg, lineWidth: CHAMP_H },
    { type: "line", data: links, color: muted, lineWidth: 1.6 },
    { type: "line", data: borders, color: muted, lineWidth: 1.4 },
    { type: "line", data: pathLinks, color: t.palette[0], lineWidth: 3.5 },
    { type: "line", data: pathBorders, color: t.palette[0], lineWidth: 3.5 },
    { type: "line", data: champBox, color: t.palette[0], lineWidth: 3.5 },
    textSeries(labels),
    noteSeries,
  ],
});
