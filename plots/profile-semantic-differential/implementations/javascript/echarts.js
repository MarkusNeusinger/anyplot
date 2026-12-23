// anyplot.ai
// profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const SCALE_MIN = 1;  // low end of the semantic differential scale
const SCALE_MAX = 7;  // high end of the scale
const NEUTRAL = 4;  // neutral middle of the scale
const SYMBOLS = ["circle", "rect", "triangle", "diamond", "pin", "roundRect", "arrow", "emptyCircle"];

// Columns: set these to your data's column names
const ITEM_ORDER = "Item order";  // role: item_order
const LEFT_POLE = "Left pole";  // role: left_pole
const RIGHT_POLE = "Right pole";  // role: right_pole
const SEA_AREA = "Sea area";  // role: group
const RATING = "Mean rating (1 to 7)";  // role: mean_rating

// Data: replace this block with your own records, one object per row
const pairs = [
  ["calm", "rough"],
  ["cold", "warm"],
  ["murky", "clear"],
  ["predictable", "changeable"],
  ["sheltered", "exposed"],
  ["quiet", "busy"],
  ["dull", "scenic"],
  ["unsafe", "safe"],
  ["monotonous", "varied"],
  ["hostile", "inviting"],
];
const ratings = {
  "Brennan Sound": [2.4, 3.1, 5.8, 2.9, 2.1, 3.6, 5.2, 6.2, 3.3, 5.9],
  "Kestrel Bight": [5.6, 2.2, 3.4, 6.1, 6.3, 2.5, 6.0, 2.8, 5.4, 2.7],
  "Halvard Reach": [4.3, 4.8, 4.1, 4.4, 3.8, 5.7, 4.6, 5.0, 5.6, 5.1],
};
const data = Object.entries(ratings).flatMap(([area, values]) =>
  values.map((value, i) => ({
    [ITEM_ORDER]: i + 1,
    [LEFT_POLE]: pairs[i][0],
    [RIGHT_POLE]: pairs[i][1],
    [SEA_AREA]: area,
    [RATING]: value,
  })),
);

// Plot: reads only data and the constants above
const rows = [...new Map(data.map((d) => [d[ITEM_ORDER], d])).values()].sort(
  (a, b) => a[ITEM_ORDER] - b[ITEM_ORDER],
);
const rowKeys = rows.map((r) => String(r[ITEM_ORDER]));
const leftWord = Object.fromEntries(rows.map((r) => [String(r[ITEM_ORDER]), r[LEFT_POLE]]));
const rightWord = Object.fromEntries(rows.map((r) => [String(r[ITEM_ORDER]), r[RIGHT_POLE]]));
const areas = [...new Set(data.map((d) => d[SEA_AREA]))].filter((a) => a != null);

const poleAxis = (position, words) => ({
  type: "category",
  data: rowKeys,
  inverse: true,
  position,
  axisTick: { show: false },
  axisLine: { show: false },
  axisLabel: {
    color: t.ink,
    fontSize: 17,
    margin: 18,
    formatter: (key) => words[key] ?? "",
  },
  splitLine: { show: position === "left", lineStyle: { color: t.grid, width: 1 } },
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "profile-semantic-differential · javascript · echarts · anyplot.ai",
    subtext: `How visitors rate ${areas.length} coastal sea areas on ${rows.length} word pairs`,
    left: "center",
    top: 18,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  legend: {
    data: areas,
    top: 94,
    left: "center",
    itemWidth: 34,
    itemHeight: 16,
    itemGap: 36,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 170, right: 170, top: 150, bottom: 90 },
  xAxis: {
    type: "value",
    min: SCALE_MIN,
    max: SCALE_MAX,
    interval: 1,
    name: RATING,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, margin: 14 },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    axisTick: { show: true, length: 6, lineStyle: { color: t.inkSoft } },
    splitLine: { show: true, lineStyle: { color: t.grid, type: "dotted" } },
  },
  yAxis: [poleAxis("left", leftWord), poleAxis("right", rightWord)],
  series: [
    ...areas.map((area, i) => ({
      type: "line",
      name: area,
      yAxisIndex: 0,
      smooth: false,
      connectNulls: false,
      symbol: SYMBOLS[i],
      symbolSize: 20,
      lineStyle: { width: 4, color: t.palette[i] },
      itemStyle: { color: t.palette[i], borderColor: t.pageBg, borderWidth: 2 },
      z: 3 + i,
      data: rowKeys.map((key) => {
        const row = data.find((d) => String(d[ITEM_ORDER]) === key && d[SEA_AREA] === area);
        return [row?.[RATING] ?? null, key];
      }),
    })),
    {
      type: "line",
      name: "neutral",
      yAxisIndex: 0,
      data: [],
      silent: true,
      markLine: {
        symbol: "none",
        silent: true,
        lineStyle: { color: t.inkSoft, width: 2, type: "dashed", opacity: 0.7 },
        label: {
          show: true,
          position: "start",
          formatter: `neutral (${NEUTRAL})`,
          color: t.inkSoft,
          fontSize: 14,
          distance: 10,
        },
        data: [{ xAxis: NEUTRAL }],
      },
    },
  ],
});
