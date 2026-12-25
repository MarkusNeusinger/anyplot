// anyplot.ai
// bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
import * as React from "react";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { AreaPlot, LinePlot } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const BRAND = t.palette[0];
const FONT = 'Roboto, "Helvetica Neue", Helvetica, Arial, sans-serif';

// Constants
const HEADER_H = 92; // title band above the chart, CSS px
const ROUND_BAND = 40; // band for the round names above the columns
const SLOT_FILL_SHARE = 0.36; // slot height as a share of one first-round pitch
const SLOT_MAX_H = 40;
const NAME_PX = 16;
const SEED_PX = 12;
const NOTE_PX = 12;
const CHAMP_PX = 21;
const ROUND_NAMES = ["Final", "Semifinals", "Quarterfinals"]; // by rounds left to play; earlier rounds are "Round of N"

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
// An invented five-a-side works cup between the departments of a machine-tool plant
const data = [
  { [ROUND]: 1, [MATCH]: 1, [TEAM_A]: "Tool Room United", [TEAM_B]: "Forge Street", [SCORE_A]: 3, [SCORE_B]: 0, [WINNER]: "Tool Room United", [TIEBREAK]: null, [SEED_A]: 1, [SEED_B]: 16 },
  { [ROUND]: 1, [MATCH]: 2, [TEAM_A]: "Die Shop", [TEAM_B]: "Maintenance XI", [SCORE_A]: 1, [SCORE_B]: 1, [WINNER]: "Maintenance XI", [TIEBREAK]: "4–3 pen.", [SEED_A]: 8, [SEED_B]: 9 },
  { [ROUND]: 1, [MATCH]: 3, [TEAM_A]: "Weld Line", [TEAM_B]: "Casting Bay", [SCORE_A]: 2, [SCORE_B]: 1, [WINNER]: "Weld Line", [TIEBREAK]: null, [SEED_A]: 5, [SEED_B]: 12 },
  { [ROUND]: 1, [MATCH]: 4, [TEAM_A]: "Machine Shop Athletic", [TEAM_B]: "Logistics Dock", [SCORE_A]: 0, [SCORE_B]: 2, [WINNER]: "Logistics Dock", [TIEBREAK]: null, [SEED_A]: 4, [SEED_B]: 13 },
  { [ROUND]: 1, [MATCH]: 5, [TEAM_A]: "Gear Cutters", [TEAM_B]: "Paint Line", [SCORE_A]: 2, [SCORE_B]: 2, [WINNER]: "Gear Cutters", [TIEBREAK]: "5–4 pen.", [SEED_A]: 6, [SEED_B]: 11 },
  { [ROUND]: 1, [MATCH]: 6, [TEAM_A]: "Press Shop Rovers", [TEAM_B]: "Design Office", [SCORE_A]: 4, [SCORE_B]: 1, [WINNER]: "Press Shop Rovers", [TIEBREAK]: null, [SEED_A]: 3, [SEED_B]: 14 },
  { [ROUND]: 1, [MATCH]: 7, [TEAM_A]: "Turbine Works", [TEAM_B]: "Quality Lab", [SCORE_A]: 1, [SCORE_B]: 0, [WINNER]: "Turbine Works", [TIEBREAK]: null, [SEED_A]: 7, [SEED_B]: 10 },
  { [ROUND]: 1, [MATCH]: 8, [TEAM_A]: "Foundry Hall", [TEAM_B]: "Assembly Line B", [SCORE_A]: 3, [SCORE_B]: 1, [WINNER]: "Foundry Hall", [TIEBREAK]: null, [SEED_A]: 2, [SEED_B]: 15 },
  { [ROUND]: 2, [MATCH]: 1, [TEAM_A]: "Tool Room United", [TEAM_B]: "Maintenance XI", [SCORE_A]: 2, [SCORE_B]: 1, [WINNER]: "Tool Room United", [TIEBREAK]: null, [SEED_A]: 1, [SEED_B]: 9 },
  { [ROUND]: 2, [MATCH]: 2, [TEAM_A]: "Weld Line", [TEAM_B]: "Logistics Dock", [SCORE_A]: 3, [SCORE_B]: 2, [WINNER]: "Weld Line", [TIEBREAK]: null, [SEED_A]: 5, [SEED_B]: 13 },
  { [ROUND]: 2, [MATCH]: 3, [TEAM_A]: "Gear Cutters", [TEAM_B]: "Press Shop Rovers", [SCORE_A]: 0, [SCORE_B]: 1, [WINNER]: "Press Shop Rovers", [TIEBREAK]: null, [SEED_A]: 6, [SEED_B]: 3 },
  { [ROUND]: 2, [MATCH]: 4, [TEAM_A]: "Turbine Works", [TEAM_B]: "Foundry Hall", [SCORE_A]: 1, [SCORE_B]: 2, [WINNER]: "Foundry Hall", [TIEBREAK]: null, [SEED_A]: 7, [SEED_B]: 2 },
  { [ROUND]: 3, [MATCH]: 1, [TEAM_A]: "Tool Room United", [TEAM_B]: "Weld Line", [SCORE_A]: 1, [SCORE_B]: 1, [WINNER]: "Weld Line", [TIEBREAK]: "4–2 pen.", [SEED_A]: 1, [SEED_B]: 5 },
  { [ROUND]: 3, [MATCH]: 2, [TEAM_A]: "Press Shop Rovers", [TEAM_B]: "Foundry Hall", [SCORE_A]: 2, [SCORE_B]: 3, [WINNER]: "Foundry Hall", [TIEBREAK]: null, [SEED_A]: 3, [SEED_B]: 2 },
  { [ROUND]: 4, [MATCH]: 1, [TEAM_A]: "Weld Line", [TEAM_B]: "Foundry Hall", [SCORE_A]: 2, [SCORE_B]: 1, [WINNER]: "Weld Line", [TIEBREAK]: null, [SEED_A]: 5, [SEED_B]: 2 },
];

// Plot: reads only data and the constants above
const { width, height } = window.ANYPLOT_SIZE;
const MARGIN = { top: 8, bottom: 16, left: 36, right: 36 };
const drawW = width - MARGIN.left - MARGIN.right;
const drawH = height - HEADER_H - MARGIN.top - MARGIN.bottom;

const ctx = document.createElement("canvas").getContext("2d");
const textW = (text: unknown, px: number, weight = 400) => {
  if (text == null || text === "") return 0;
  ctx.font = `${weight} ${px}px ${FONT}`;
  return ctx.measureText(String(text)).width;
};

// Rounds become columns 0, 1, 2, … in their order; match numbers are counted in steps of the smallest one
const raw = data.filter((d) => d[ROUND] != null && d[MATCH] != null);
const roundValues = [...new Set(raw.map((d) => Number(d[ROUND])))].sort((a, b) => a - b);
const matchUnit = Math.min(...raw.map((d) => Number(d[MATCH])).filter((m) => m > 0));
const matches = raw.map((d) => ({ ...d, [ROUND]: roundValues.indexOf(Number(d[ROUND])) + 1, [MATCH]: Math.round(Number(d[MATCH]) / matchUnit) }));
const rounds = roundValues.map((_, i) => i + 1);
const lastRound = rounds.length;
const roundIndex = (r: number) => r - 1;
const finalRow = matches.find((d) => d[ROUND] === lastRound);
const champion = finalRow?.[WINNER] ?? null;
const roundName = (r: number) => ROUND_NAMES[lastRound - r] ?? `Round of ${2 ** (lastRound - r + 1)}`;

// Slot geometry: every slot has the width of the longest name with its seed, note and score
const showSeeds = matches.some((d) => d[SEED_A] != null || d[SEED_B] != null);
const seedW = showSeeds ? Math.max(...matches.flatMap((d) => [textW(d[SEED_A], SEED_PX), textW(d[SEED_B], SEED_PX)])) + 12 : 0;
const scoreW = Math.max(...matches.flatMap((d) => [textW(d[SCORE_A], NAME_PX, 700), textW(d[SCORE_B], NAME_PX, 700)]));
const nameNoteW = Math.max(
  ...matches.flatMap((d) =>
    [d[TEAM_A], d[TEAM_B]].map(
      (team) => textW(team, NAME_PX, 700) + (d[TIEBREAK] && team === d[WINNER] ? textW(d[TIEBREAK], NOTE_PX) + 12 : 0),
    ),
  ),
);
const champW = Math.max(textW(champion, CHAMP_PX, 700), textW("CHAMPION", 13, 600)) + 32;
const slotW = Math.max(150, 12 + seedW + nameNoteW + 16 + scoreW + 12);
const boxW = Math.max(slotW * 0.8, champW);
const gapW = Math.min(slotW * 0.75, (drawW - rounds.length * slotW - boxW) / rounds.length);
const colX = (r: number) => roundIndex(r) * (slotW + gapW);
const boxX = rounds.length * (slotW + gapW);

// Vertical layout: each match sits midway between the two matches that feed it
const span = Math.max(1, ...matches.map((d) => Number(d[MATCH]) * 2 ** roundIndex(Number(d[ROUND]))));
const pitch = (drawH - ROUND_BAND) / span;
const slotH = Math.min(SLOT_MAX_H, pitch * SLOT_FILL_SHARE);
const centerY = (r: number, m: number) => ROUND_BAND + (m - 0.5) * 2 ** roundIndex(r) * pitch;
const findMatch = (r: number, m: number) => matches.find((d) => Number(d[ROUND]) === r && Number(d[MATCH]) === m);

// Paths become line series on one shared x axis; nulls separate one path from the next
const points: { x: number; key: string | null; y: number | null }[] = [];
const addPath = (key: string, pts: [number, number][]) => {
  pts.forEach(([x, y]) => points.push({ x, key, y }));
  points.push({ x: pts[pts.length - 1][0], key: null, y: null });
};
const fills: { id: string; key: string; color: string; bottom: number }[] = [];
const addSlot = (key: string, x0: number, top: number, w: number, h: number, outline: string, color: string) => {
  addPath(key, [[x0, top], [x0, top + h]]);
  fills.push({ id: key, key, color, bottom: top + h });
  addPath(outline, [[x0, top], [x0 + w, top], [x0 + w, top + h], [x0, top + h], [x0, top]]);
};

matches.forEach((d, i) => {
  const r = Number(d[ROUND]);
  const m = Number(d[MATCH]);
  const x0 = colX(r);
  const yc = centerY(r, m);
  [d[TEAM_A], d[TEAM_B]].forEach((team, s) => {
    const onPath = champion != null && team === champion;
    addSlot(`fill-${i}-${s}`, x0, yc - slotH + s * slotH, slotW, slotH, onPath ? "slot-path" : "slot", onPath ? `${BRAND}26` : t.elevatedBg);
  });
  const next = findMatch(r + 1, Math.ceil(m / 2));
  const xMid = x0 + slotW + gapW / 2;
  if (next) {
    const nc = centerY(r + 1, Math.ceil(m / 2));
    const slot = next[TEAM_A] === d[WINNER] ? 0 : next[TEAM_B] === d[WINNER] ? 1 : (m - 1) % 2;
    const ty = nc - slotH / 2 + slot * slotH;
    const key = champion != null && d[WINNER] === champion ? "link-path" : "link";
    addPath(key, [[x0 + slotW, yc], [xMid, yc], [xMid, ty], [colX(r + 1), ty]]);
  } else if (r === lastRound && champion != null) {
    addPath("link-path", [[x0 + slotW, yc], [boxX, yc]]);
  }
});
if (finalRow && champion != null) {
  const yc = centerY(lastRound, Number(finalRow[MATCH]));
  addSlot("fill-champ", boxX, yc - slotH * 1.1, boxW, slotH * 2.2, "box-path", `${BRAND}33`);
}

const LINE_STYLE: Record<string, { color: string; width: number }> = {
  slot: { color: t.inkSoft, width: 1.2 },
  link: { color: t.inkSoft, width: 1.8 },
  "slot-path": { color: BRAND, width: 3 },
  "link-path": { color: BRAND, width: 4 },
  "box-path": { color: BRAND, width: 3.5 },
};
const seriesData = (key: string) => points.map((p) => (p.key === key ? p.y : null));
const series = [
  ...fills.map((f) => ({
    type: "line" as const,
    id: f.id,
    data: seriesData(f.key),
    area: true,
    baseline: f.bottom,
    color: f.color,
    curve: "linear" as const,
    disableHighlight: true,
  })),
  ...Object.entries(LINE_STYLE).map(([key, s]) => ({
    type: "line" as const,
    id: key,
    data: seriesData(key),
    color: s.color,
    curve: "linear" as const,
    disableHighlight: true,
  })),
];
const lineSx = Object.fromEntries([
  ['& .MuiLineChart-line[data-series^="fill"]', { display: "none" }],
  ['& .MuiLineChart-area', { opacity: 1 }],
  ...Object.entries(LINE_STYLE).map(([key, s]) => [
    `& .MuiLineChart-line[data-series="${key}"]`,
    { strokeWidth: s.width, strokeLinejoin: "miter", strokeLinecap: "square", opacity: key === "slot" || key === "link" ? 0.6 : 1 },
  ]),
]);

function BracketText() {
  const xs = useXScale();
  const ys = useYScale();
  const X = (v: number) => xs(v) as number;
  const Y = (v: number) => ys(v) as number;
  return (
    <g fontFamily={FONT}>
      {rounds.map((r) => (
        <text key={`round-${r}`} x={X(colX(r) + slotW / 2)} y={Y(ROUND_BAND / 2)} textAnchor="middle" dominantBaseline="central" fontSize={17} fontWeight={600} fill={t.inkSoft}>
          {roundName(r)}
        </text>
      ))}
      {matches.map((d, i) => {
        const r = Number(d[ROUND]);
        const x0 = colX(r);
        const yc = centerY(r, Number(d[MATCH]));
        const level = d[SCORE_A] != null && d[SCORE_A] === d[SCORE_B];
        return [
          [d[TEAM_A], d[SCORE_A], d[SEED_A]],
          [d[TEAM_B], d[SCORE_B], d[SEED_B]],
        ].map(([team, score, seed], s) => {
          const y = Y(yc - slotH / 2 + s * slotH);
          const won = team != null && team === d[WINNER];
          const ink = won ? t.ink : t.inkSoft;
          const weight = won ? 700 : 400;
          return (
            <g key={`slot-${i}-${s}`}>
              {showSeeds && seed != null && (
                <text x={X(x0 + 10)} y={y} dominantBaseline="central" fontSize={SEED_PX} fill={t.inkSoft}>
                  {seed}
                </text>
              )}
              <text x={X(x0 + 12 + seedW)} y={y} dominantBaseline="central" fontSize={NAME_PX} fontWeight={weight} fill={ink}>
                {team ?? ""}
              </text>
              {won && level && d[TIEBREAK] && (
                <text x={X(x0 + slotW - 12 - scoreW - 10)} y={y} textAnchor="end" dominantBaseline="central" fontSize={NOTE_PX} fontStyle="italic" fill={t.inkSoft}>
                  {d[TIEBREAK]}
                </text>
              )}
              <text x={X(x0 + slotW - 12)} y={y} textAnchor="end" dominantBaseline="central" fontSize={NAME_PX} fontWeight={weight} fill={ink}>
                {score ?? ""}
              </text>
            </g>
          );
        });
      })}
      {finalRow && champion != null && (
        <g>
          <text x={X(boxX + boxW / 2)} y={Y(centerY(lastRound, Number(finalRow[MATCH])) - slotH * 0.45)} textAnchor="middle" dominantBaseline="central" fontSize={13} fontWeight={600} letterSpacing={1.5} fill={BRAND}>
            CHAMPION
          </text>
          <text x={X(boxX + boxW / 2)} y={Y(centerY(lastRound, Number(finalRow[MATCH])) + slotH * 0.35)} textAnchor="middle" dominantBaseline="central" fontSize={CHAMP_PX} fontWeight={700} fill={t.ink}>
            {champion}
          </text>
        </g>
      )}
    </g>
  );
}

const TITLE = "Works Cup Knockout · bracket-tournament · javascript · muix · anyplot.ai";
const SUBTITLE =
  "Five-a-side football cup between the departments of a machine-tool plant · scores in goals · small numbers are seeds · green traces the champion's path";

export default function Chart() {
  return (
    <div style={{ width, height, display: "flex", flexDirection: "column", fontFamily: FONT }}>
      <div style={{ height: HEADER_H, padding: "18px 36px 0 36px", boxSizing: "border-box" }}>
        <div style={{ fontSize: 24, fontWeight: 600, color: t.ink, lineHeight: 1.25 }}>{TITLE}</div>
        <div style={{ fontSize: 16, color: t.inkSoft, marginTop: 6 }}>{SUBTITLE}</div>
      </div>
      <ChartsContainer
        width={width}
        height={height - HEADER_H}
        margin={MARGIN}
        series={series}
        xAxis={[{ id: "x", scaleType: "linear", data: points.map((p) => p.x), min: 0, max: drawW, position: "none" }]}
        yAxis={[{ id: "y", scaleType: "linear", min: 0, max: drawH, reverse: true, position: "none" }]}
        sx={lineSx}
        skipAnimation
      >
        <AreaPlot />
        <LinePlot />
        <BracketText />
      </ChartsContainer>
    </div>
  );
}
