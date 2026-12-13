// anyplot.ai
// histogram-epidemic: Epidemic Curve (Epi Curve)
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ONSET_DATE = "Symptom onset date"; // role: onset_date
const CASE_TYPE = "Case type"; // role: case_type
const CASES = "New cases"; // role: case_count
const EVENT_DATE = "Event date"; // role: events
const EVENT_LABEL = "Event label"; // label of the event above

// Key interventions: date and what happened
const events = [{ [EVENT_DATE]: "2026-03-25", [EVENT_LABEL]: "Advisory issued" }];

// Seeded generator: the browser has no seeded RNG
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
}
const lcg = makeLcg(42);

// Data: replace this block with your own records, one object per row
// Simulated foodborne-illness outbreak, daily onset counts over 60 days,
// split into confirmed / probable / suspect cases. The intervention day is 24.
const data = Array.from({ length: 60 }, (_, day) => {
  const iso = new Date(Date.UTC(2026, 2, 1 + day)).toISOString().slice(0, 10);
  // Point-source outbreak: sharp rise, peak, decay; the intervention speeds the decline.
  const rise = 42 * Math.exp(-((day - 14) * (day - 14)) / 60);
  const decay = day > 24 ? Math.exp(-(day - 24) / 6) : 1;
  const noiseScale = day > 24 ? Math.max(0, 1 - (day - 24) / 25) : 1;
  const total = Math.round(Math.max(0, rise * decay) + (lcg() - 0.5) * 6 * noiseScale);
  const confirmed = Math.max(0, Math.round(total * (0.55 + lcg() * 0.1)));
  const probable = Math.max(0, Math.round(total * (0.25 + lcg() * 0.1)));
  const suspect = Math.max(0, total - confirmed - probable);
  return [
    { [ONSET_DATE]: iso, [CASE_TYPE]: "Confirmed", [CASES]: confirmed },
    { [ONSET_DATE]: iso, [CASE_TYPE]: "Probable", [CASES]: probable },
    { [ONSET_DATE]: iso, [CASE_TYPE]: "Suspect", [CASES]: suspect },
  ];
}).flat();

// Plot: reads only data and the constants above
const CUMULATIVE = "Cumulative cases";
const dates = [...new Set(data.map((d) => d[ONSET_DATE]))];
const caseTypes = [...new Set(data.map((d) => d[CASE_TYPE]))];
const dailyTotals = dates.map((day) =>
  data.filter((d) => d[ONSET_DATE] === day).reduce((sum, d) => sum + (d[CASES] ?? 0), 0),
);
let running = 0;
const cumulative = dailyTotals.map((v) => (running += v));
// Headroom keeps the event label clear of the cumulative line
const cumulativeMax = Math.ceil((running * 1.2) / 50) * 50;
const monthDay = (iso) => {
  const d = new Date(iso);
  return `${d.getUTCMonth() + 1}/${d.getUTCDate()}`;
};

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "histogram-epidemic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    top: 50,
    data: [...caseTypes, CUMULATIVE],
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 90, right: 100, top: 110, bottom: 90 },
  xAxis: {
    type: "category",
    data: dates,
    name: ONSET_DATE,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 4, rotate: 0, formatter: monthDay },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: [
    {
      type: "value",
      name: CASES,
      nameLocation: "middle",
      nameGap: 60,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
    {
      type: "value",
      name: CUMULATIVE,
      nameLocation: "middle",
      nameGap: 70,
      max: cumulativeMax,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { show: false },
    },
  ],
  series: [
    ...caseTypes.map((type, i) => ({
      name: type,
      type: "bar",
      stack: "cases",
      barCategoryGap: "0%",
      data: dates.map((day) => data.find((d) => d[ONSET_DATE] === day && d[CASE_TYPE] === type)?.[CASES] ?? null),
      itemStyle: { color: t.palette[i], borderColor: t.pageBg, borderWidth: 0.5 },
      ...(i === caseTypes.length - 1
        ? {
            markLine: {
              symbol: "none",
              silent: true,
              label: {
                formatter: (p) => p.name,
                color: t.inkSoft,
                fontSize: 13,
                position: "insideEndTop",
                distance: 6,
              },
              lineStyle: { color: t.amber, type: "dashed", width: 2 },
              data: events.map((e) => ({ xAxis: e[EVENT_DATE], name: e[EVENT_LABEL] })),
            },
          }
        : {}),
    })),
    {
      name: CUMULATIVE,
      type: "line",
      yAxisIndex: 1,
      data: cumulative,
      symbol: "none",
      lineStyle: { color: t.ink, width: 2.5, type: "solid" },
      itemStyle: { color: t.ink },
    },
  ],
});
