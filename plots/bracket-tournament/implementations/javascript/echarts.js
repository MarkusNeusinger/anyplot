// anyplot.ai
// bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 82/100 | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F"; // Imprint muted anchor: neutral lines and borders
const HIGHLIGHT = t.palette[0]; // Imprint position 1, reserved for the champion's path
const FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

// Constants
const TITLE = "bracket-tournament · javascript · echarts · anyplot.ai";
const SUBTITLE =
  "Regional Forklift Skills Cup, 16 warehouse teams · scores are course points out of 100 · a level heat goes to the faster run";
const LATE_ROUNDS = ["Final", "Semifinals", "Quarterfinals"]; // rounds counted back from the final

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
  [1, 1, "Harbour Gate DC", "Fernlea Cold Store", 92, 71, "Harbour Gate DC", null, 1, 16],
  [1, 2, "Ironbridge Depot", "Saltmarsh Crossdock", 84, 84, "Saltmarsh Crossdock", "faster run 1:41 v 1:47", 8, 9],
  [1, 3, "Kestrel Freight Hub", "Oakhurst Parcel Centre", 88, 79, "Kestrel Freight Hub", null, 5, 12],
  [1, 4, "Northfield Distribution", "Riverside Bonded Store", 77, 81, "Riverside Bonded Store", null, 4, 13],
  [1, 5, "Larkspur Logistics Park", "Millpond Rail Terminal", 90, 68, "Larkspur Logistics Park", null, 3, 14],
  [1, 6, "Copperfield Fulfilment", "Westmoor Haulage Yard", 82, 86, "Westmoor Haulage Yard", null, 6, 11],
  [1, 7, "Greywater Port Depot", "Thistledown Grocery DC", 79, 74, "Greywater Port Depot", null, 7, 10],
  [1, 8, "Brackenridge Air Cargo", "Ashby Lane Pallet Hub", 91, 76, "Brackenridge Air Cargo", null, 2, 15],
  [2, 1, "Harbour Gate DC", "Saltmarsh Crossdock", 89, 83, "Harbour Gate DC", null, 1, 9],
  [2, 2, "Kestrel Freight Hub", "Riverside Bonded Store", 85, 85, "Kestrel Freight Hub", "faster run 1:38 v 1:44", 5, 13],
  [2, 3, "Larkspur Logistics Park", "Westmoor Haulage Yard", 87, 80, "Larkspur Logistics Park", null, 3, 11],
  [2, 4, "Greywater Port Depot", "Brackenridge Air Cargo", 78, 88, "Brackenridge Air Cargo", null, 7, 2],
  [3, 1, "Harbour Gate DC", "Kestrel Freight Hub", 86, 90, "Kestrel Freight Hub", null, 1, 5],
  [3, 2, "Larkspur Logistics Park", "Brackenridge Air Cargo", 84, 82, "Larkspur Logistics Park", null, 3, 2],
  [4, 1, "Kestrel Freight Hub", "Larkspur Logistics Park", 93, 89, "Kestrel Freight Hub", null, 5, 3],
].map(([r, m, a, b, sa, sb, w, tb, ea, eb]) => ({
  [ROUND]: r, [MATCH]: m, [TEAM_A]: a, [TEAM_B]: b, [SCORE_A]: sa, [SCORE_B]: sb,
  [WINNER]: w, [TIEBREAK]: tb, [SEED_A]: ea, [SEED_B]: eb,
}));

// Plot: reads only data and the constants above
const { width: W, height: H } = window.ANYPLOT_SIZE;
const matches = data.filter((d) => d[ROUND] != null && d[MATCH] != null);
const nRounds = Math.max(...matches.map((d) => d[ROUND]));
const firstRound = Math.min(...matches.map((d) => d[ROUND]));
const finalMatch = matches.find((d) => d[ROUND] === nRounds);
const champion = finalMatch ? finalMatch[WINNER] : null;
const hasSeeds = matches.some((d) => d[SEED_A] != null || d[SEED_B] != null);
const roundName = (r) => LATE_ROUNDS[nRounds - r] ?? `Round of ${2 ** (nRounds - r + 1)}`;

// Text sizes (CSS px in the 1600 × 900 mount) and slot width from the longest name
const NAME_SIZE = 15;
const SEED_SIZE = 12;
const NOTE_SIZE = 12;
const ctx = document.createElement("canvas").getContext("2d");
const textWidth = (s, size, weight) => {
  ctx.font = `${weight} ${size}px ${FONT}`;
  return ctx.measureText(String(s ?? "")).width;
};
const names = matches.flatMap((d) => [d[TEAM_A], d[TEAM_B]]);
const scores = matches.flatMap((d) => [d[SCORE_A], d[SCORE_B]]);
const nameW = Math.max(...names.map((n) => textWidth(n, NAME_SIZE, "bold")));
const scoreW = Math.max(...scores.map((s) => textWidth(s, NAME_SIZE, "bold")));
const seedW = hasSeeds ? textWidth("88", SEED_SIZE, "normal") + 8 : 0;
const PAD = 10;
const slotW = Math.ceil(PAD + seedW + nameW + 18 + scoreW + PAD);

// Columns: one per round plus the champion's box, spread across the mount
const left = 40;
const right = 40;
const nCols = nRounds - firstRound + 2;
const colGap = Math.max(36, (W - left - right - nCols * slotW) / (nCols - 1));
const colX = (r) => left + (r - firstRound) * (slotW + colGap);

// Rows: each match centered between the two that feed it, from round and match alone
const top = 128;
const bottom = 26;
const leaves = 2 ** (nRounds - firstRound); // first-round match positions
const pitch = (H - top - bottom) / leaves;
const slotH = Math.min(30, pitch * 0.34);
const centerY = (r, m) => top + (m - 0.5) * pitch * 2 ** (r - firstRound);

// The champion's slot in each match, if any
const champSide = (d) => (champion == null ? null : d[TEAM_A] === champion ? "a" : d[TEAM_B] === champion ? "b" : null);

const elements = [];
const lines = [];
const greenLines = [];

// Round headers
for (let r = firstRound; r <= nRounds + 1; r++) {
  elements.push({
    type: "text",
    style: {
      text: r > nRounds ? "Champion" : roundName(r),
      x: colX(r) + slotW / 2, y: top - 30, textAlign: "center", textVerticalAlign: "middle",
      font: `bold 16px ${FONT}`, fill: t.ink,
    },
  });
}

// Connectors: right edge of a match at the height where its slots meet → facing edge of the winner's slot
const byKey = new Map(matches.map((d) => [`${d[ROUND]}-${d[MATCH]}`, d]));
for (const d of matches) {
  const r = d[ROUND];
  const m = d[MATCH];
  const x0 = colX(r) + slotW;
  const y0 = centerY(r, m);
  const xm = x0 + colGap / 2;
  let x1;
  let y1;
  let onPath;
  if (r === nRounds) {
    x1 = colX(r + 1);
    y1 = y0;
    onPath = champion != null;
  } else {
    const nextM = Math.ceil(m / 2);
    if (!byKey.has(`${r + 1}-${nextM}`)) continue;
    x1 = colX(r + 1);
    y1 = centerY(r + 1, nextM) + (m % 2 === 1 ? -slotH / 2 : slotH / 2);
    onPath = champion != null && d[WINNER] === champion;
  }
  (onPath ? greenLines : lines).push({
    type: "polyline",
    shape: { points: [[x0, y0], [xm, y0], [xm, y1], [x1, y1]] },
    style: { stroke: onPath ? HIGHLIGHT : MUTED, lineWidth: onPath ? 3.5 : 1.6, fill: null, lineJoin: "miter" },
  });
}

// Match slots, champion's slot outlined in the highlight color
const slotEls = [];
for (const d of matches) {
  const x = colX(d[ROUND]);
  const yc = centerY(d[ROUND], d[MATCH]);
  const side = champSide(d);
  const level = d[SCORE_A] != null && d[SCORE_A] === d[SCORE_B];
  [
    ["a", d[TEAM_A], d[SCORE_A], d[SEED_A], yc - slotH],
    ["b", d[TEAM_B], d[SCORE_B], d[SEED_B], yc],
  ].forEach(([s, name, score, seed, y]) => {
    const won = name === d[WINNER];
    slotEls.push({
      type: "rect",
      shape: { x, y, width: slotW, height: slotH },
      style: { fill: t.elevatedBg, stroke: MUTED, lineWidth: 1.2 },
    });
    if (hasSeeds && seed != null) {
      slotEls.push({
        type: "text",
        style: {
          text: String(seed), x: x + PAD, y: y + slotH / 2, textVerticalAlign: "middle",
          font: `normal ${SEED_SIZE}px ${FONT}`, fill: MUTED,
        },
      });
    }
    const textStyle = { font: `${won ? "bold" : "normal"} ${NAME_SIZE}px ${FONT}`, fill: won ? t.ink : t.inkSoft };
    slotEls.push({
      type: "text",
      style: { text: name ?? "", x: x + PAD + seedW, y: y + slotH / 2, textVerticalAlign: "middle", ...textStyle },
    });
    slotEls.push({
      type: "text",
      style: {
        text: score == null ? "" : String(score), x: x + slotW - PAD, y: y + slotH / 2,
        textAlign: "right", textVerticalAlign: "middle", ...textStyle,
      },
    });
    if (side === s) {
      slotEls.push({
        type: "rect",
        shape: { x, y, width: slotW, height: slotH },
        style: { fill: null, stroke: HIGHLIGHT, lineWidth: 3 },
        z: 10,
      });
    }
  });
  if (level && d[TIEBREAK] != null) {
    slotEls.push({
      type: "text",
      style: {
        text: `Level ${d[SCORE_A]}–${d[SCORE_B]} · ${d[TIEBREAK]}`, x: x + PAD, y: yc + slotH + 5,
        textAlign: "left", textVerticalAlign: "top", font: `italic ${NOTE_SIZE}px ${FONT}`, fill: t.inkSoft,
      },
    });
  }
}

// Champion's box after the final
if (champion != null) {
  const x = colX(nRounds + 1);
  const yc = centerY(nRounds, finalMatch[MATCH]);
  const seed = finalMatch[TEAM_A] === champion ? finalMatch[SEED_A] : finalMatch[SEED_B];
  const wins = matches.filter((d) => d[WINNER] === champion).length;
  slotEls.push(
    {
      type: "rect",
      shape: { x, y: yc - slotH * 1.4, width: slotW, height: slotH * 2.8, r: 4 },
      style: { fill: t.elevatedBg, stroke: HIGHLIGHT, lineWidth: 3.5 },
    },
    {
      type: "text",
      style: {
        text: champion, x: x + slotW / 2, y: yc - 4, textAlign: "center", textVerticalAlign: "bottom",
        font: `bold 18px ${FONT}`, fill: t.ink,
      },
    },
    {
      type: "text",
      style: {
        text: `${hasSeeds && seed != null ? `Seed ${seed} · ` : ""}${wins} wins`,
        x: x + slotW / 2, y: yc + 6, textAlign: "center", textVerticalAlign: "top",
        font: `normal 14px ${FONT}`, fill: t.inkSoft,
      },
    },
  );
}

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: TITLE,
    subtext: SUBTITLE,
    left: "center",
    top: 14,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold", fontFamily: FONT },
    subtextStyle: { color: t.inkSoft, fontSize: 15, fontFamily: FONT },
  },
  graphic: { elements: [...lines, ...greenLines, ...slotEls, ...elements] },
});
