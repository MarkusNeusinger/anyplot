// anyplot.ai
// bump-basic: Basic Bump Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TEAM = "Team";  // role: entity
const RACE = "Race";  // role: period
const RANK = "Rank (1 = best)";  // role: rank

// Data: fictional racing championship, one row per team and race.
// Each race is a valid permutation of 1..8 — no ties.
const data = [
  { [TEAM]: "Nova Racing", [RACE]: "Race 1", [RANK]: 3 },
  { [TEAM]: "Nova Racing", [RACE]: "Race 2", [RANK]: 2 },
  { [TEAM]: "Nova Racing", [RACE]: "Race 3", [RANK]: 1 },
  { [TEAM]: "Nova Racing", [RACE]: "Race 4", [RANK]: 1 },
  { [TEAM]: "Nova Racing", [RACE]: "Race 5", [RANK]: 1 },
  { [TEAM]: "Nova Racing", [RACE]: "Race 6", [RANK]: 1 },
  { [TEAM]: "Nova Racing", [RACE]: "Race 7", [RANK]: 1 },
  { [TEAM]: "Nova Racing", [RACE]: "Race 8", [RANK]: 1 },
  { [TEAM]: "Apex Motors", [RACE]: "Race 1", [RANK]: 5 },
  { [TEAM]: "Apex Motors", [RACE]: "Race 2", [RANK]: 4 },
  { [TEAM]: "Apex Motors", [RACE]: "Race 3", [RANK]: 3 },
  { [TEAM]: "Apex Motors", [RACE]: "Race 4", [RANK]: 2 },
  { [TEAM]: "Apex Motors", [RACE]: "Race 5", [RANK]: 2 },
  { [TEAM]: "Apex Motors", [RACE]: "Race 6", [RANK]: 2 },
  { [TEAM]: "Apex Motors", [RACE]: "Race 7", [RANK]: 2 },
  { [TEAM]: "Apex Motors", [RACE]: "Race 8", [RANK]: 2 },
  { [TEAM]: "Ironclad Racing", [RACE]: "Race 1", [RANK]: 8 },
  { [TEAM]: "Ironclad Racing", [RACE]: "Race 2", [RANK]: 7 },
  { [TEAM]: "Ironclad Racing", [RACE]: "Race 3", [RANK]: 6 },
  { [TEAM]: "Ironclad Racing", [RACE]: "Race 4", [RANK]: 5 },
  { [TEAM]: "Ironclad Racing", [RACE]: "Race 5", [RANK]: 4 },
  { [TEAM]: "Ironclad Racing", [RACE]: "Race 6", [RANK]: 3 },
  { [TEAM]: "Ironclad Racing", [RACE]: "Race 7", [RANK]: 3 },
  { [TEAM]: "Ironclad Racing", [RACE]: "Race 8", [RANK]: 3 },
  { [TEAM]: "Vector GP", [RACE]: "Race 1", [RANK]: 1 },
  { [TEAM]: "Vector GP", [RACE]: "Race 2", [RANK]: 1 },
  { [TEAM]: "Vector GP", [RACE]: "Race 3", [RANK]: 2 },
  { [TEAM]: "Vector GP", [RACE]: "Race 4", [RANK]: 3 },
  { [TEAM]: "Vector GP", [RACE]: "Race 5", [RANK]: 3 },
  { [TEAM]: "Vector GP", [RACE]: "Race 6", [RANK]: 4 },
  { [TEAM]: "Vector GP", [RACE]: "Race 7", [RANK]: 4 },
  { [TEAM]: "Vector GP", [RACE]: "Race 8", [RANK]: 4 },
  { [TEAM]: "Vertex Motorsport", [RACE]: "Race 1", [RANK]: 6 },
  { [TEAM]: "Vertex Motorsport", [RACE]: "Race 2", [RANK]: 6 },
  { [TEAM]: "Vertex Motorsport", [RACE]: "Race 3", [RANK]: 7 },
  { [TEAM]: "Vertex Motorsport", [RACE]: "Race 4", [RANK]: 7 },
  { [TEAM]: "Vertex Motorsport", [RACE]: "Race 5", [RANK]: 8 },
  { [TEAM]: "Vertex Motorsport", [RACE]: "Race 6", [RANK]: 6 },
  { [TEAM]: "Vertex Motorsport", [RACE]: "Race 7", [RANK]: 5 },
  { [TEAM]: "Vertex Motorsport", [RACE]: "Race 8", [RANK]: 5 },
  { [TEAM]: "Solstice Team", [RACE]: "Race 1", [RANK]: 7 },
  { [TEAM]: "Solstice Team", [RACE]: "Race 2", [RANK]: 8 },
  { [TEAM]: "Solstice Team", [RACE]: "Race 3", [RANK]: 8 },
  { [TEAM]: "Solstice Team", [RACE]: "Race 4", [RANK]: 8 },
  { [TEAM]: "Solstice Team", [RACE]: "Race 5", [RANK]: 7 },
  { [TEAM]: "Solstice Team", [RACE]: "Race 6", [RANK]: 8 },
  { [TEAM]: "Solstice Team", [RACE]: "Race 7", [RANK]: 7 },
  { [TEAM]: "Solstice Team", [RACE]: "Race 8", [RANK]: 6 },
  { [TEAM]: "Meridian F1", [RACE]: "Race 1", [RANK]: 4 },
  { [TEAM]: "Meridian F1", [RACE]: "Race 2", [RANK]: 5 },
  { [TEAM]: "Meridian F1", [RACE]: "Race 3", [RANK]: 5 },
  { [TEAM]: "Meridian F1", [RACE]: "Race 4", [RANK]: 4 },
  { [TEAM]: "Meridian F1", [RACE]: "Race 5", [RANK]: 5 },
  { [TEAM]: "Meridian F1", [RACE]: "Race 6", [RANK]: 5 },
  { [TEAM]: "Meridian F1", [RACE]: "Race 7", [RANK]: 6 },
  { [TEAM]: "Meridian F1", [RACE]: "Race 8", [RANK]: 7 },
  { [TEAM]: "Skyline Racing", [RACE]: "Race 1", [RANK]: 2 },
  { [TEAM]: "Skyline Racing", [RACE]: "Race 2", [RANK]: 3 },
  { [TEAM]: "Skyline Racing", [RACE]: "Race 3", [RANK]: 4 },
  { [TEAM]: "Skyline Racing", [RACE]: "Race 4", [RANK]: 6 },
  { [TEAM]: "Skyline Racing", [RACE]: "Race 5", [RANK]: 6 },
  { [TEAM]: "Skyline Racing", [RACE]: "Race 6", [RANK]: 7 },
  { [TEAM]: "Skyline Racing", [RACE]: "Race 7", [RANK]: 8 },
  { [TEAM]: "Skyline Racing", [RACE]: "Race 8", [RANK]: 8 },
];

// Plot: reads only data and the constants above
const races = [...new Set(data.map((d) => d[RACE]))];
const teams = [...new Set(data.map((d) => d[TEAM]))];
const ranks = data.map((d) => d[RANK]).filter((v) => v != null);
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "bump-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  tooltip: { trigger: "axis" },
  grid: { left: 80, right: 120, top: 100, bottom: 80, containLabel: true },
  xAxis: {
    type: "category",
    data: races,
    boundaryGap: true,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    inverse: true,
    min: Math.min(...ranks),
    max: Math.max(...ranks),
    interval: 1,
    name: RANK,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: teams.map((team, i) => ({
    name: team,
    type: "line",
    data: races.map((race) => data.find((d) => d[TEAM] === team && d[RACE] === race)?.[RANK] ?? null),
    color: t.palette[i % t.palette.length],
    symbol: "circle",
    symbolSize: 16,
    lineStyle: { width: 3.5 },
    itemStyle: { color: t.palette[i % t.palette.length] },
    emphasis: { focus: "series" },
    endLabel: {
      show: true,
      formatter: "{a}",
      color: t.ink,
      fontSize: 14,
      distance: 12,
    },
  })),
});
