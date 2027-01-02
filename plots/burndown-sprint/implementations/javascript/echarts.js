// anyplot.ai
// burndown-sprint: Agile Sprint Burndown Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Day";  // role: day
const REMAINING = "Remaining (story points)";  // role: remaining
const IDEAL = "Ideal (story points)";  // role: ideal
const SCOPE_CHANGE = "Scope change (story points)";  // role: scope_change

// Data: replace this block with your own records, one object per row
// Sprint Mon June 2 - Fri June 13 2025, 10 working days, 40 story points committed, +8 added on Jun 5.
// Weekend days (Jun 7-8) have no reading (null): the actual series stays flat over them.
// The ideal line falls straight from 40 to 0 over the 11 calendar-day intervals.
const data = [
  { [DAY]: "2025-06-02", [REMAINING]: 40, [IDEAL]: 40, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-03", [REMAINING]: 35, [IDEAL]: 36.364, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-04", [REMAINING]: 30, [IDEAL]: 32.727, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-05", [REMAINING]: 34, [IDEAL]: 29.091, [SCOPE_CHANGE]: 8 },
  { [DAY]: "2025-06-06", [REMAINING]: 30, [IDEAL]: 25.455, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-07", [REMAINING]: null, [IDEAL]: 21.818, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-08", [REMAINING]: null, [IDEAL]: 18.182, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-09", [REMAINING]: 25, [IDEAL]: 14.545, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-10", [REMAINING]: 20, [IDEAL]: 10.909, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-11", [REMAINING]: 14, [IDEAL]: 7.273, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-12", [REMAINING]: 8, [IDEAL]: 3.636, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-13", [REMAINING]: 3, [IDEAL]: 0, [SCOPE_CHANGE]: null },
];

// Plot: reads only data and the constants above
const DAY_MS = 24 * 3600 * 1000;
const at = (d) => new Date(d[DAY]).getTime();
const dated = data.filter((d) => d[DAY] != null);
const actual = dated.filter((d) => d[REMAINING] != null).map((d) => [at(d), d[REMAINING]]);
const ideal = dated.filter((d) => d[IDEAL] != null).map((d) => [at(d), d[IDEAL]]);
const scopeDays = dated.filter((d) => d[SCOPE_CHANGE] != null);
const gaps = dated.filter((d) => d[REMAINING] == null).map(at);
const lastPoint = actual[actual.length - 1];
const lastIdeal = ideal.find((p) => p[0] === lastPoint[0])[1];
const status = lastPoint[1] > lastIdeal ? "behind schedule" : "ahead of schedule";
const yMax = Math.max(...dated.map((d) => Math.max(d[REMAINING] ?? 0, d[IDEAL] ?? 0))) * 1.25;
const utcLabel = (ms, opts) => new Date(ms).toLocaleDateString("en-US", { timeZone: "UTC", ...opts });

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  useUTC: true,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "burndown-sprint · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
    subtext: "Actual above the dashed ideal line = behind schedule  ·  below it = ahead of schedule",
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
    itemGap: 10,
  },

  // Line series get line glyphs that inherit their width and dash
  legend: {
    top: 90,
    itemWidth: 44,
    itemHeight: 14,
    textStyle: { color: t.ink, fontSize: 16 },
    // The ideal series draws no markers, so its legend sample hides the symbol dot too
    data: ["Actual Remaining", { name: "Ideal Burndown", itemStyle: { opacity: 0 } }],
  },

  tooltip: {
    trigger: "axis",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 13 },
    axisPointer: { lineStyle: { color: t.inkSoft } },
    formatter: (params) => {
      const ms = params[0].data[0];
      const label = utcLabel(ms, { weekday: "short", month: "short", day: "numeric" });
      const left = actual.filter((p) => p[0] <= ms).pop();
      const idealPt = ideal.find((p) => p[0] === ms);
      const rows = [
        `Remaining: <b>${left ? left[1] : "–"} pts</b>`,
        `Ideal: <b>${idealPt ? Math.round(idealPt[1] * 10) / 10 : "–"} pts</b>`,
      ];
      return `${label}<br/>${rows.join("<br/>")}`;
    },

  },

  grid: { left: 120, right: 160, top: 160, bottom: 80 },

  xAxis: {
    type: "time",
    min: Math.min(...dated.map(at)),
    max: Math.max(...dated.map(at)),
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (val) => utcLabel(val, { month: "short", day: "numeric" }),
    },
    axisLine: { show: false },
    splitLine: { show: false },
  },

  yAxis: {
    type: "value",
    name: "Story Points Remaining",
    nameLocation: "middle",
    nameRotate: 90,
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: Math.ceil(yMax / 10) * 10,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: [
    {
      name: "Actual Remaining",
      type: "line",
      step: "end",
      data: actual,
      itemStyle: { color: t.palette[0] },
      lineStyle: { color: t.palette[0], width: 4 },
      symbol: "circle",
      symbolSize: 8,
      areaStyle: { color: t.palette[0], opacity: 0.07 },
      // Sprint outcome callout
      endLabel: {
        show: true,
        formatter: `${lastPoint[1]} pts remaining\n${status}`,
        color: t.ink,
        fontSize: 14,
        fontWeight: "bold",
        distance: 8,
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        borderWidth: 1,
        padding: [4, 8],
        borderRadius: 4,
      },
      markArea: {
        silent: true,
        itemStyle: { color: t.inkSoft, opacity: 0.1 },
        label: {
          show: true,
          position: "insideTop",
          color: t.inkSoft,
          fontSize: 14,
          formatter: "Weekend",
        },
        data: [[{ xAxis: Math.min(...gaps) }, { xAxis: Math.max(...gaps) + DAY_MS }]],
      },
      markLine: {
        silent: true,
        symbol: ["none", "none"],
        lineStyle: { color: t.amber, width: 2, type: "dashed" },
        // Amber badge (dark ink on amber) keeps its contrast on both themes
        label: {
          show: true,
          formatter: (p) => `{badge|+${p.data.change} pts  Scope Change}`,
          rich: {
            badge: {
              color: "#1A1A17",
              backgroundColor: t.amber,
              borderRadius: 4,
              padding: [3, 8, 3, 8],
              fontSize: 14,
            },
          },
          position: "end",
        },
        data: scopeDays.map((d) => ({ xAxis: at(d), change: d[SCOPE_CHANGE] })),
      },
    },
    {
      name: "Ideal Burndown",
      type: "line",
      data: ideal,
      itemStyle: { color: t.inkSoft },
      lineStyle: { color: t.inkSoft, width: 1.5, type: "dashed" },
      symbol: "none",
    },
  ],
});
