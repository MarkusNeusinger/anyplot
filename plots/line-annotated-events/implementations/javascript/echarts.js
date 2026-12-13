// anyplot.ai
// line-annotated-events: Annotated Line Plot with Event Markers
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const DAU = "Daily Active Users (thousands)"; // role: value
const EVENT = "Event"; // role: event_label

// Data: replace this block with your own records, one object per row
// Daily active users over one year (business days), with product-launch
// events boosting growth. Deterministic in-memory LCG.
let lcgState = 20260905;
function nextRandom() {
  lcgState = (lcgState * 1103515245 + 12345) % 2147483648;
  return lcgState / 2147483648;
}

const eventAtIndex = {
  35: "v2.0 Launch",
  90: "Referral Program",
  140: "Mobile App Release",
  175: "Premium Tier",
  225: "Holiday Campaign",
};
const startMs = Date.parse("2024-01-02T00:00:00Z");
const businessDays = [];
for (let i = 0; businessDays.length < 252; i++) {
  const day = new Date(startMs + i * 86400000);
  if (day.getUTCDay() !== 0 && day.getUTCDay() !== 6) businessDays.push(day);
}
let dau = 12000;
const data = businessDays.map((day, d) => {
  const event = eventAtIndex[d] ?? null;
  const noise = (nextRandom() - 0.5) * 220;
  const boost = event ? 900 + nextRandom() * 400 : 0;
  dau = Math.max(8000, dau + 18 + d * 0.15 + noise + boost);
  return { [DAY]: day.toISOString().slice(0, 10), [DAU]: Math.round(dau), [EVENT]: event };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DAY] != null && d[DAU] != null);
const series = rows.map((d) => [new Date(d[DAY]).getTime(), d[DAU]]);
const eventIdx = rows.map((d, i) => (d[EVENT] != null ? i : -1)).filter((i) => i >= 0);

// Labels alternate above/below. A label offset backward in time lands over the
// pre-event trace, which sits at about the height of a "below" placement right
// after a step, so below labels shift forward in time over the flatter
// post-event trace to get real clearance.
const eventPoints = eventIdx.map((idx, k) => {
  const below = k % 2 !== 0;
  return {
    coord: series[idx],
    label: rows[idx][EVENT],
    offset: [below ? 16 : -16, below ? 40 : -34],
    align: below ? "left" : "right",
  };
});

// Shade a 10-business-day post-event window so viewers can see how quickly
// each event moved the trend, not just where it started.
const postEventWindows = eventIdx.map((idx) => {
  const endIdx = Math.min(series.length - 1, idx + 10);
  return [{ xAxis: series[idx][0] }, { xAxis: series[endIdx][0] }];
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  useUTC: true,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-annotated-events · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "axis",
    valueFormatter: (v) => `${v.toLocaleString()} DAU`,
  },
  grid: { left: 100, right: 60, top: 110, bottom: 90 },
  xAxis: {
    type: "time",
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: DAU,
    nameLocation: "middle",
    nameGap: 70,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => (v / 1000).toFixed(0) + "k" },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: DAU,
      type: "line",
      data: series,
      showSymbol: false,
      lineStyle: { width: 3, color: t.palette[0] },
      itemStyle: { color: t.palette[0] },
      markLine: {
        silent: true,
        symbol: "none",
        label: { show: false },
        lineStyle: { type: "dashed", width: 1.5, color: t.palette[1] },
        data: eventPoints.map((p) => ({ xAxis: p.coord[0] })),
      },
      markArea: {
        silent: true,
        itemStyle: { color: t.palette[1], opacity: 0.06 },
        data: postEventWindows,
      },
      markPoint: {
        symbol: "circle",
        symbolSize: 12,
        itemStyle: { color: t.palette[1] },
        label: {
          show: true,
          color: t.ink,
          fontSize: 14,
          fontWeight: 500,
        },
        data: eventPoints.map((p) => ({
          coord: p.coord,
          label: {
            position: p.offset,
            align: p.align,
            verticalAlign: "middle",
            formatter: () => p.label,
          },
        })),
      },
    },
  ],
});
