// anyplot.ai
// bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const INK_MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";
const BRAND = t.palette[0]; // Imprint palette position 1: the champion's path only
const margin = { top: 128, right: 40, bottom: 36, left: 40 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const ROUND_NAMES = { 1: "Final", 2: "Semifinals", 3: "Quarterfinals", 4: "Round of 16", 5: "Round of 32" };

// Columns: set these to your data's column names
const ROUND = "Round"; // role: round
const MATCH = "Match"; // role: match
const TEAM_A = "Upper candidate"; // role: team_a
const TEAM_B = "Lower candidate"; // role: team_b
const SCORE_A = "Upper votes (thousands)"; // role: score_a
const SCORE_B = "Lower votes (thousands)"; // role: score_b
const WINNER = "Advances"; // role: winner
const TIEBREAK = "Tiebreak"; // role: tiebreak
const SEED_A = "Upper seed"; // role: seed_a
const SEED_B = "Lower seed"; // role: seed_b

// Data: replace this block with your own records, one object per row
// An invented public vote on the climate technology of the year, 16 seeded candidates
const data = [
  [1, 1, "Offshore wind", "Green steel", 41, 18, "Offshore wind", null, 1, 16],
  [1, 2, "Pumped hydro storage", "Rooftop solar", 27, 33, "Rooftop solar", null, 8, 9],
  [1, 3, "Green hydrogen", "Direct air capture", 30, 30, "Green hydrogen", "4–1 jury vote", 5, 12],
  [1, 4, "Grid-scale batteries", "Smart meters", 36, 21, "Grid-scale batteries", null, 4, 13],
  [1, 5, "Heat pumps", "Agrivoltaics", 39, 25, "Heat pumps", null, 3, 14],
  [1, 6, "Onshore wind", "Biogas digesters", 24, 26, "Biogas digesters", null, 6, 11],
  [1, 7, "Geothermal heating", "Tidal stream power", 31, 22, "Geothermal heating", null, 7, 10],
  [1, 8, "Utility-scale solar", "Electric buses", 44, 19, "Utility-scale solar", null, 2, 15],
  [2, 1, "Offshore wind", "Rooftop solar", 38, 29, "Offshore wind", null, 1, 9],
  [2, 2, "Green hydrogen", "Grid-scale batteries", 26, 34, "Grid-scale batteries", null, 5, 4],
  [2, 3, "Heat pumps", "Biogas digesters", 35, 20, "Heat pumps", null, 3, 11],
  [2, 4, "Geothermal heating", "Utility-scale solar", 28, 40, "Utility-scale solar", null, 7, 2],
  [3, 1, "Offshore wind", "Grid-scale batteries", 33, 37, "Grid-scale batteries", null, 1, 4],
  [3, 2, "Heat pumps", "Utility-scale solar", 41, 36, "Heat pumps", null, 3, 2],
  [4, 1, "Grid-scale batteries", "Heat pumps", 45, 45, "Heat pumps", "3–2 jury vote", 4, 3],
].map(([round, match, teamA, teamB, scoreA, scoreB, winner, tiebreak, seedA, seedB]) => ({
  [ROUND]: round,
  [MATCH]: match,
  [TEAM_A]: teamA,
  [TEAM_B]: teamB,
  [SCORE_A]: scoreA,
  [SCORE_B]: scoreB,
  [WINNER]: winner,
  [TIEBREAK]: tiebreak,
  [SEED_A]: seedA,
  [SEED_B]: seedB,
}));

// Plot: reads only data and the constants above
// Round and match numbers become ranks 1, 2, 3, … so any numbering keeps its order
const valid = data.filter((d) => d[ROUND] != null && d[MATCH] != null);
const roundRank = new Map(d3.sort(new Set(valid.map((d) => d[ROUND]))).map((v, i) => [v, i + 1]));
const matchRank = new Map(d3.sort(new Set(valid.map((d) => d[MATCH]))).map((v, i) => [v, i + 1]));
const matches = valid.map((d) => ({ ...d, [ROUND]: roundRank.get(d[ROUND]), [MATCH]: matchRank.get(d[MATCH]) }));
const rounds = d3.max(matches, (d) => d[ROUND]);
const finalMatch = matches.find((d) => d[ROUND] === rounds && d[MATCH] === 1);
const champion = finalMatch ? finalMatch[WINNER] : null;
const hasSeeds = matches.some((d) => d[SEED_A] != null || d[SEED_B] != null);
const fmtScore = (v) => (v == null ? "–" : d3.format(",")(v));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Slot width: measured from the longest name and score, so no name is cut off
const NAME_SIZE = 15;
const measure = svg.append("g").style("font-size", `${NAME_SIZE}px`).style("font-weight", 700);
const textWidth = (s) => {
  const node = measure.append("text").text(s).node();
  const w = node.getComputedTextLength();
  node.remove();
  return w;
};
const names = matches.flatMap((d) => [d[TEAM_A], d[TEAM_B]]).filter((s) => s != null);
const nameW = d3.max(names, (s) => textWidth(s)) ?? 0;
const scoreW = d3.max(matches.flatMap((d) => [d[SCORE_A], d[SCORE_B]]), (v) => textWidth(fmtScore(v))) ?? 0;
measure.remove();
const seedW = hasSeeds ? 28 : 0;
const slotW = Math.ceil(12 + seedW + nameW + 18 + scoreW + 12);
const gapW = (iw - (rounds + 1) * slotW) / rounds;

// Layout from round and match: column per round, each match centred between its feeders
const unit = ih / 2 ** (rounds - 1);
const slotH = Math.min(34, unit * 0.36);
const xLeft = (r) => margin.left + (r - 1) * (slotW + gapW);
const yMid = (r, m) => margin.top + (m - 0.5) * 2 ** (r - 1) * unit;

const g = svg.append("g");
const byKey = new Map(matches.map((d) => [`${d[ROUND]}-${d[MATCH]}`, d]));

// Connectors: leave the match where its slots meet, end at the middle of the slot the winner fills
const links = matches
  .filter((d) => d[ROUND] < rounds && byKey.has(`${d[ROUND] + 1}-${Math.ceil(d[MATCH] / 2)}`))
  .map((d) => {
    const r = d[ROUND];
    const m = d[MATCH];
    const x0 = xLeft(r) + slotW;
    const x1 = xLeft(r + 1);
    const y0 = yMid(r, m);
    const y1 = yMid(r + 1, Math.ceil(m / 2)) + (m % 2 === 1 ? -slotH / 2 : slotH / 2);
    const p = d3.path();
    p.moveTo(x0, y0);
    p.lineTo((x0 + x1) / 2, y0);
    p.lineTo((x0 + x1) / 2, y1);
    p.lineTo(x1, y1);
    return { path: p.toString(), onPath: champion != null && d[WINNER] === champion };
  });
g.selectAll("path.link")
  .data(links.sort((a, b) => a.onPath - b.onPath))
  .join("path")
  .attr("d", (d) => d.path)
  .attr("fill", "none")
  .attr("stroke", (d) => (d.onPath ? BRAND : INK_MUTED))
  .attr("stroke-width", (d) => (d.onPath ? 4 : 1.6))
  .attr("stroke-linejoin", "miter");

// Slots: two equal rows per match, upper and lower, touching at a thin rule
const slots = matches.flatMap((d) =>
  [
    [d[TEAM_A], d[SCORE_A], d[SEED_A], -1],
    [d[TEAM_B], d[SCORE_B], d[SEED_B], 0],
  ].map(([name, score, seed, side]) => ({
    name,
    score,
    seed,
    x: xLeft(d[ROUND]),
    y: yMid(d[ROUND], d[MATCH]) + side * slotH,
    won: name != null && name === d[WINNER],
    onPath: champion != null && name === champion,
  })),
);
const slot = g
  .selectAll("g.slot")
  .data(slots.sort((a, b) => a.onPath - b.onPath))
  .join("g")
  .attr("transform", (d) => `translate(${d.x},${d.y})`);
slot
  .append("rect")
  .attr("width", slotW)
  .attr("height", slotH)
  .attr("fill", t.elevatedBg)
  .attr("stroke", (d) => (d.onPath ? BRAND : INK_MUTED))
  .attr("stroke-width", (d) => (d.onPath ? 3.5 : 1.2));
slot
  .filter((d) => d.seed != null)
  .append("text")
  .attr("x", 12)
  .attr("y", slotH / 2)
  .attr("dy", "0.35em")
  .attr("fill", INK_MUTED)
  .style("font-size", "13px")
  .text((d) => d.seed);
slot
  .append("text")
  .attr("x", 12 + seedW)
  .attr("y", slotH / 2)
  .attr("dy", "0.35em")
  .attr("fill", (d) => (d.won ? t.ink : INK_MUTED))
  .style("font-size", `${NAME_SIZE}px`)
  .style("font-weight", (d) => (d.won ? 700 : 400))
  .text((d) => d.name ?? "");
slot
  .append("text")
  .attr("x", slotW - 12)
  .attr("y", slotH / 2)
  .attr("dy", "0.35em")
  .attr("text-anchor", "end")
  .attr("fill", (d) => (d.won ? t.ink : INK_MUTED))
  .style("font-size", `${NAME_SIZE}px`)
  .style("font-weight", (d) => (d.won ? 700 : 400))
  .style("font-variant-numeric", "tabular-nums")
  .text((d) => fmtScore(d.score));

// How a level vote was decided, right below its match
g.selectAll("text.tiebreak")
  .data(matches.filter((d) => d[TIEBREAK] != null && d[TIEBREAK] !== ""))
  .join("text")
  .attr("x", (d) => xLeft(d[ROUND]) + slotW)
  .attr("y", (d) => yMid(d[ROUND], d[MATCH]) + slotH + 17)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-style", "italic")
  .text((d) => `Level · ${d[TIEBREAK]}`);

// Champion's box after the final
if (champion != null && finalMatch) {
  const xc = xLeft(rounds + 1);
  const yc = yMid(rounds, 1);
  const boxH = slotH * 2;
  g.append("line")
    .attr("x1", xLeft(rounds) + slotW)
    .attr("x2", xc)
    .attr("y1", yc)
    .attr("y2", yc)
    .attr("stroke", BRAND)
    .attr("stroke-width", 4);
  g.append("rect")
    .attr("x", xc)
    .attr("y", yc - boxH / 2)
    .attr("width", slotW)
    .attr("height", boxH)
    .attr("fill", t.elevatedBg)
    .attr("stroke", BRAND)
    .attr("stroke-width", 3.5);
  g.append("text")
    .attr("x", xc + slotW / 2)
    .attr("y", yc - 7)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .style("letter-spacing", "0.12em")
    .text("CHAMPION");
  g.append("text")
    .attr("x", xc + slotW / 2)
    .attr("y", yc + 16)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "17px")
    .style("font-weight", 700)
    .text(champion);
}

// Round names above their columns
svg
  .selectAll("text.round")
  .data(d3.range(1, rounds + 1))
  .join("text")
  .attr("x", (r) => xLeft(r) + slotW / 2)
  .attr("y", margin.top - 20)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", 600)
  .text((r) => ROUND_NAMES[rounds - r + 1] ?? `Round ${r}`);

// Title and subtitle
const title = "Climate Tech of the Year · bracket-tournament · javascript · d3 · anyplot.ai";
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`)
  .style("font-weight", 600)
  .text(title);
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 68)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`Scores are public votes in thousands · seeds before the names · the champion's path in green`);
