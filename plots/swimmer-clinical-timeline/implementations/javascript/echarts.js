// anyplot.ai
// swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PATIENT = "Patient";  // role: patient_id
const DURATION = "Time on study (weeks)";  // role: duration
const EVENT_TIME = "Event time (weeks)";  // role: event_time
const EVENT_TYPE = "Event type";  // role: event_type
const GROUP = "Treatment arm";  // role: group

// Data: replace this block with your own records, one row per clinical event
const data = [
  { [PATIENT]: "PT-001", [DURATION]: 52, [EVENT_TIME]: 8, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-001", [DURATION]: 52, [EVENT_TIME]: 20, [EVENT_TYPE]: "complete_response", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-001", [DURATION]: 52, [EVENT_TIME]: 52, [EVENT_TYPE]: "ongoing", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-024", [DURATION]: 50, [EVENT_TIME]: 16, [EVENT_TYPE]: "complete_response", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-024", [DURATION]: 50, [EVENT_TIME]: 50, [EVENT_TYPE]: "ongoing", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-002", [DURATION]: 48, [EVENT_TIME]: 6, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-002", [DURATION]: 48, [EVENT_TIME]: 48, [EVENT_TYPE]: "ongoing", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-014", [DURATION]: 46, [EVENT_TIME]: 10, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-014", [DURATION]: 46, [EVENT_TIME]: 24, [EVENT_TYPE]: "complete_response", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-014", [DURATION]: 46, [EVENT_TIME]: 46, [EVENT_TYPE]: "ongoing", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-003", [DURATION]: 44, [EVENT_TIME]: 12, [EVENT_TYPE]: "complete_response", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-003", [DURATION]: 44, [EVENT_TIME]: 44, [EVENT_TYPE]: "ongoing", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-015", [DURATION]: 42, [EVENT_TIME]: 8, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-015", [DURATION]: 42, [EVENT_TIME]: 42, [EVENT_TYPE]: "ongoing", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-004", [DURATION]: 40, [EVENT_TIME]: 8, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-005", [DURATION]: 38, [EVENT_TIME]: 10, [EVENT_TYPE]: "complete_response", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-005", [DURATION]: 38, [EVENT_TIME]: 38, [EVENT_TYPE]: "ongoing", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-006", [DURATION]: 36, [EVENT_TIME]: 36, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-025", [DURATION]: 35, [EVENT_TIME]: 12, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-016", [DURATION]: 34, [EVENT_TIME]: 14, [EVENT_TYPE]: "complete_response", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-007", [DURATION]: 32, [EVENT_TIME]: 6, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-007", [DURATION]: 32, [EVENT_TIME]: 32, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-017", [DURATION]: 30, [EVENT_TIME]: 6, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-017", [DURATION]: 30, [EVENT_TIME]: 30, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-008", [DURATION]: 28, [EVENT_TIME]: 28, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-018", [DURATION]: 26, [EVENT_TIME]: 26, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-009", [DURATION]: 24, [EVENT_TIME]: 8, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-019", [DURATION]: 22, [EVENT_TIME]: 8, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-019", [DURATION]: 22, [EVENT_TIME]: 22, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-010", [DURATION]: 20, [EVENT_TIME]: 20, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-020", [DURATION]: 18, [EVENT_TIME]: 18, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-011", [DURATION]: 16, [EVENT_TIME]: 16, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-021", [DURATION]: 14, [EVENT_TIME]: 14, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-012", [DURATION]: 12, [EVENT_TIME]: 12, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-022", [DURATION]: 10, [EVENT_TIME]: 10, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B" },
  { [PATIENT]: "PT-013", [DURATION]: 8, [EVENT_TIME]: 8, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A" },
  { [PATIENT]: "PT-023", [DURATION]: 6, [EVENT_TIME]: 6, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B" },
];

// Plot: reads only data and the constants above
// Imprint palette: arm colors take positions 1-2, event markers the next positions
const EVENT_STYLES = {
  partial_response: { name: "Partial Response", symbol: "triangle", rotate: 0, color: t.palette[3], icon: "triangle" },
  complete_response: { name: "Complete Response", symbol: "diamond", rotate: 0, color: t.palette[2], icon: "diamond" },
  progressive_disease: { name: "Progressive Disease", symbol: "triangle", rotate: 180, color: t.palette[4], icon: "path://M0,8L-7,-4L7,-4Z" },
  ongoing: { name: "Ongoing", symbol: "arrow", rotate: 270, color: t.inkSoft, icon: "path://M0,0L10,5L0,10L3,5Z" },
};
const MARKER_SIZE = 18;

// One row per patient, longest duration first (top of the chart)
const patients = [...new Map(data.map((d) => [d[PATIENT], { id: d[PATIENT], duration: d[DURATION], group: d[GROUP] }])).values()]
  .sort((a, b) => b.duration - a.duration);
const rowOf = new Map(patients.map((p, i) => [p.id, i]));
const groups = [...new Set(patients.map((p) => p.group))];
const maxDuration = Math.max(...patients.map((p) => p.duration));
const armColor = (g) => t.palette[groups.indexOf(g)];
const eventTypes = Object.keys(EVENT_STYLES).filter((k) => data.some((d) => d[EVENT_TYPE] === k));
const armLabel = (g) => `${g} (n=${patients.filter((p) => p.group === g).length})`;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "swimmer-clinical-timeline · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 27, fontWeight: "bold" },
  },
  legend: {
    bottom: 16,
    left: "center",
    textStyle: { color: t.inkSoft, fontSize: 16 },
    itemGap: 24,
    itemWidth: 22,
    itemHeight: 14,
    data: [
      ...groups.map((g) => ({ name: armLabel(g), icon: "rect" })),
      ...eventTypes.map((k) => ({ name: EVENT_STYLES[k].name, icon: EVENT_STYLES[k].icon })),
    ],
  },
  grid: { left: 50, right: 50, top: 100, bottom: 100, containLabel: true },
  xAxis: {
    type: "value",
    min: 0,
    max: Math.ceil((maxDuration + 2) / 10) * 10,
    name: DURATION,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.inkSoft, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 15 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: patients.map((p) => p.id),
    inverse: true,
    name: PATIENT,
    nameLocation: "middle",
    nameRotate: 90,
    nameGap: 74,
    nameTextStyle: { color: t.inkSoft, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    // Legend proxies for the treatment arms (no data, legend swatch only)
    ...groups.map((g) => ({
      name: armLabel(g),
      type: "scatter",
      symbol: "rect",
      symbolSize: [20, 10],
      data: [],
      itemStyle: { color: armColor(g) },
    })),
    // Duration bars, colored by arm
    {
      name: "_bars",
      type: "bar",
      barMaxWidth: 18,
      data: patients.map((p) => ({
        value: p.duration,
        itemStyle: { color: armColor(p.group), borderRadius: [0, 2, 2, 0] },
      })),
    },
    // One scatter series per event type, at the event's time in its patient's row
    ...eventTypes.map((k) => ({
      name: EVENT_STYLES[k].name,
      type: "scatter",
      symbol: EVENT_STYLES[k].symbol,
      symbolRotate: EVENT_STYLES[k].rotate,
      symbolSize: MARKER_SIZE,
      // the ongoing arrow sits just past the bar end
      symbolOffset: k === "ongoing" ? [MARKER_SIZE, 0] : [0, 0],
      data: data.filter((d) => d[EVENT_TYPE] === k).map((d) => [d[EVENT_TIME], rowOf.get(d[PATIENT])]),
      itemStyle: { color: EVENT_STYLES[k].color, opacity: 1, borderColor: t.pageBg, borderWidth: 2 },
      z: 4,
    })),
  ],
});
