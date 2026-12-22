// anyplot.ai
// timetable-weekly: Weekly Timetable with Event Blocks
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 89/100 | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const DARK_TEXT = "#1A1A17";
const LIGHT_TEXT = "#FAF8F1";

// Text colour with the higher WCAG contrast against a block's fill
const luminance = (hex) => {
  const lin = [0, 1, 2].map((k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
};
const textOn = (hex) => {
  const l = luminance(hex);
  return (l + 0.05) / (luminance(DARK_TEXT) + 0.05) > 1.05 / (l + 0.05) ? DARK_TEXT : LIGHT_TEXT;
};

// Columns: set these to your data's column names
const DAY = "Day";  // role: day
const START = "Start";  // role: start
const END = "End";  // role: end
const TITLE = "Event";  // role: title
const CATEGORY = "Category";  // role: category

// Data: replace this block with your own records, one object per row
const data = [
  { [DAY]: "Monday", [START]: "07:00", [END]: "08:00", [TITLE]: "Early Bird Session", [CATEGORY]: "Training" },
  { [DAY]: "Monday", [START]: "10:00", [END]: "11:30", [TITLE]: "Parent & Toddler Climb", [CATEGORY]: "Youth" },
  { [DAY]: "Monday", [START]: "16:00", [END]: "17:30", [TITLE]: "Kids Climbing Club", [CATEGORY]: "Youth" },
  { [DAY]: "Monday", [START]: "17:30", [END]: "19:00", [TITLE]: "Intro to Bouldering", [CATEGORY]: "Course" },
  { [DAY]: "Monday", [START]: "18:00", [END]: "19:30", [TITLE]: "Fingerboard Training", [CATEGORY]: "Training" },
  { [DAY]: "Monday", [START]: "19:30", [END]: "21:00", [TITLE]: "Bouldering League", [CATEGORY]: "Community" },
  { [DAY]: "Tuesday", [START]: "07:00", [END]: "08:00", [TITLE]: "Mobility & Yoga", [CATEGORY]: "Training" },
  { [DAY]: "Tuesday", [START]: "12:00", [END]: "13:00", [TITLE]: "Lunch Bouldering", [CATEGORY]: "Community" },
  { [DAY]: "Tuesday", [START]: "16:30", [END]: "18:00", [TITLE]: "Teen Squad", [CATEGORY]: "Youth" },
  { [DAY]: "Tuesday", [START]: "18:00", [END]: "20:00", [TITLE]: "Technique Clinic", [CATEGORY]: "Course" },
  { [DAY]: "Tuesday", [START]: "19:00", [END]: "20:30", [TITLE]: "Strength Circuit", [CATEGORY]: "Training" },
  { [DAY]: "Wednesday", [START]: "07:00", [END]: "08:00", [TITLE]: "Early Bird Session", [CATEGORY]: "Training" },
  { [DAY]: "Wednesday", [START]: "15:00", [END]: "16:00", [TITLE]: "Kids Climbing Club", [CATEGORY]: "Youth" },
  { [DAY]: "Wednesday", [START]: "17:00", [END]: "18:30", [TITLE]: "Intro to Bouldering", [CATEGORY]: "Course" },
  { [DAY]: "Wednesday", [START]: "18:30", [END]: "20:00", [TITLE]: "Women's Climb Night", [CATEGORY]: "Community" },
  { [DAY]: "Wednesday", [START]: "18:30", [END]: "19:30", [TITLE]: "Mobility & Yoga", [CATEGORY]: "Training" },
  { [DAY]: "Wednesday", [START]: "20:00", [END]: "22:00", [TITLE]: "Route Setting Night", [CATEGORY]: "Community" },
  { [DAY]: "Thursday", [START]: "09:00", [END]: "10:00", [TITLE]: "Senior Climbers", [CATEGORY]: "Community" },
  { [DAY]: "Thursday", [START]: "16:30", [END]: "18:00", [TITLE]: "Teen Squad", [CATEGORY]: "Youth" },
  { [DAY]: "Thursday", [START]: "18:00", [END]: "19:30", [TITLE]: "Fingerboard Training", [CATEGORY]: "Training" },
  { [DAY]: "Thursday", [START]: "18:00", [END]: "20:00", [TITLE]: "Footwork Clinic", [CATEGORY]: "Course" },
  { [DAY]: "Thursday", [START]: "19:30", [END]: "21:00", [TITLE]: "Strength Circuit", [CATEGORY]: "Training" },
  { [DAY]: "Friday", [START]: "07:00", [END]: "08:00", [TITLE]: "Mobility & Yoga", [CATEGORY]: "Training" },
  { [DAY]: "Friday", [START]: "16:00", [END]: "17:30", [TITLE]: "Kids Climbing Club", [CATEGORY]: "Youth" },
  { [DAY]: "Friday", [START]: "18:00", [END]: "19:30", [TITLE]: "Intro to Bouldering", [CATEGORY]: "Course" },
  { [DAY]: "Friday", [START]: "19:30", [END]: "22:00", [TITLE]: "Friday Social Session", [CATEGORY]: "Community" },
  { [DAY]: "Saturday", [START]: "09:00", [END]: "10:30", [TITLE]: "Parent & Child Climb", [CATEGORY]: "Youth" },
  { [DAY]: "Saturday", [START]: "10:00", [END]: "12:00", [TITLE]: "Technique Clinic", [CATEGORY]: "Course" },
  { [DAY]: "Saturday", [START]: "13:00", [END]: "17:00", [TITLE]: "Youth Competition", [CATEGORY]: "Youth" },
  { [DAY]: "Saturday", [START]: "17:00", [END]: "18:00", [TITLE]: "Strength Circuit", [CATEGORY]: "Training" },
  { [DAY]: "Sunday", [START]: "10:00", [END]: "11:00", [TITLE]: "Mobility & Yoga", [CATEGORY]: "Training" },
  { [DAY]: "Sunday", [START]: "11:00", [END]: "12:30", [TITLE]: "Family Morning", [CATEGORY]: "Youth" },
  { [DAY]: "Sunday", [START]: "14:00", [END]: "15:30", [TITLE]: "Intro to Bouldering", [CATEGORY]: "Course" },
  { [DAY]: "Sunday", [START]: "19:00", [END]: "21:00", [TITLE]: "Climbing Film Night", [CATEGORY]: "Community" },
];

// Plot: reads only data and the constants above
const toMinutes = (v) => {
  const m = /(\d{1,2}):(\d{2})/.exec(String(v ?? ""));
  return m ? Number(m[1]) * 60 + Number(m[2]) : null;
};
const fmt = (min) => `${String(Math.floor(min / 60)).padStart(2, "0")}:${String(Math.round(min % 60)).padStart(2, "0")}`;

const events = data
  .map((d) => ({ ...d, s: toMinutes(d[START]), e: toMinutes(d[END]) }))
  .filter((d) => d[DAY] != null && d.s != null && d.e != null && d.e > d.s);

// Days in calendar order; names outside the week keep their order of appearance after it
const seenDays = [...new Set(events.map((d) => String(d[DAY])))];
const rank = (day) => {
  const i = WEEKDAYS.indexOf(day);
  return i >= 0 ? i : WEEKDAYS.length + seenDays.indexOf(day);
};
const days = [...seenDays].sort((a, b) => rank(a) - rank(b));
const categories = [...new Set(events.map((d) => String(d[CATEGORY] ?? "Other")))];

// Side-by-side lanes: events that overlap share a cluster; touching events do not overlap
days.forEach((day) => {
  const dayEvents = events.filter((d) => String(d[DAY]) === day).sort((a, b) => a.s - b.s || a.e - b.e);
  let cluster = [];
  let clusterEnd = -Infinity;
  let laneEnds = [];
  const close = () => cluster.forEach((ev) => (ev.lanes = laneEnds.length));
  dayEvents.forEach((ev) => {
    if (ev.s >= clusterEnd) {
      close();
      cluster = [];
      laneEnds = [];
    }
    const free = laneEnds.findIndex((end) => end <= ev.s);
    ev.lane = free >= 0 ? free : laneEnds.length;
    laneEnds[ev.lane] = ev.e;
    cluster.push(ev);
    clusterEnd = Math.max(clusterEnd, ev.e);
  });
  close();
});

const minTime = Math.floor(Math.min(...events.map((d) => d.s)) / 60) * 60;
const maxTime = Math.ceil(Math.max(...events.map((d) => d.e)) / 60) * 60;
const byCategory = categories.map((c) => events.filter((d) => String(d[CATEGORY] ?? "Other") === c));

const renderBlock = (params, api) => {
  const ev = byCategory[params.seriesIndex][params.dataIndex];
  const [cx, top] = api.coord([days.indexOf(String(ev[DAY])), ev.s]);
  const bottom = api.coord([0, ev.e])[1];
  const band = api.size([1, 0])[0] - 8;
  const w = band / ev.lanes;
  const x = cx - band / 2 + ev.lane * w;
  const h = bottom - top;
  const fill = t.palette[params.seriesIndex % t.palette.length];
  const ink = textOn(fill);
  const narrow = w < 130;
  const tiny = w < 75;
  const pad = tiny ? 5 : 8;
  const showTime = !tiny && h >= (narrow ? 70 : 40);
  const children = [
    {
      type: "rect",
      shape: { x: x + 1.5, y: top + 1.5, width: w - 3, height: h - 3, r: 4 },
      style: { fill, stroke: t.pageBg, lineWidth: 1 },
    },
    {
      type: "text",
      style: {
        text: String(ev[TITLE] ?? ""),
        x: x + pad,
        y: top + (showTime || (narrow && h >= 40) ? pad : h / 2),
        verticalAlign: showTime || (narrow && h >= 40) ? "top" : "middle",
        fill: ink,
        fontSize: tiny ? 11 : narrow ? 12 : 13,
        fontWeight: "bold",
        lineHeight: 15,
        width: w - 2 * pad,
        overflow: narrow && h >= 40 ? "break" : "truncate",
      },
    },
  ];
  if (showTime) {
    children.push({
      type: "text",
      style: {
        text: `${fmt(ev.s)}–${fmt(ev.e)}`,
        x: x + 8,
        y: narrow ? bottom - 8 : top + 26,
        verticalAlign: narrow ? "bottom" : "top",
        fill: ink,
        fontSize: 12,
        width: w - 14,
        overflow: "truncate",
      },
    });
  }
  return { type: "group", children };
};

const titleText = "Bouldering Gym Weekly Program · timetable-weekly · javascript · echarts · anyplot.ai";
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: titleText,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: Math.round(22 * Math.min(1, 67 / titleText.length)), fontWeight: "bold" },
  },
  legend: {
    data: categories,
    top: 58,
    left: "center",
    icon: "roundRect",
    itemWidth: 22,
    itemHeight: 14,
    itemGap: 28,
    textStyle: { color: t.ink, fontSize: 15 },
  },
  grid: { left: 110, right: 40, top: 140, bottom: 30 },
  xAxis: {
    type: "category",
    data: days,
    position: "top",
    axisTick: { show: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisLabel: { color: t.ink, fontSize: 16, fontWeight: "bold", margin: 12 },
    splitLine: { show: true, lineStyle: { color: t.grid, width: 1 } },
  },
  yAxis: {
    type: "value",
    inverse: true,
    min: minTime,
    max: maxTime,
    interval: 60,
    name: "Time of day",
    nameLocation: "middle",
    nameGap: 72,
    nameRotate: 90,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => fmt(v) },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid, width: 1 } },
  },
  series: categories.map((c, i) => ({
    type: "custom",
    name: c,
    itemStyle: { color: t.palette[i % t.palette.length] },
    encode: { x: 0, y: [1, 2] },
    data: byCategory[i].map((ev) => [days.indexOf(String(ev[DAY])), ev.s, ev.e]),
    renderItem: renderBlock,
  })),
});
