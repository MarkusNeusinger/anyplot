// anyplot.ai
// timetable-weekly: Weekly Timetable with Event Blocks
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const COLUMN_FILL = 0.94; // share of a day column the blocks may use
const TIME_RANGE_MIN_HOURS = 1; // blocks at least this long also show their time range
const MARGIN_LEFT = 100; // room for the hour labels and the axis title
const MARGIN_RIGHT = 200; // room for the legend
const LABEL_PADDING = 6;
const INKS =["#1A1A17", "#F0EFE8"]; // the dark and the light ink of the two themes
const toHours = (hhmm) => {
  const [h, m] = hhmm.split(":").map((part) => parseInt(part, 10));
  return h + m / 60;
};
const toClock = (hours) =>
  `${String(Math.floor(hours)).padStart(2, "0")}:${String(Math.round((hours % 1) * 60)).padStart(2, "0")}`;
const luminance = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const lin = (c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
};
const inkOn = (hex) => (luminance(hex) > 0.18 ? INKS[0] : INKS[1]);

// Columns: set these to your data's column names
const DAY = "Day"; // role: day
const START = "Start"; // role: start
const END = "End"; // role: end
const TITLE = "Class"; // role: title
const CATEGORY = "Dance style"; // role: category

// Data: replace this block with your own records, one object per row (times as "HH:MM")
const data = [
  { [DAY]: "Monday", [START]: "09:30", [END]: "10:30", [TITLE]: "Adult Ballet", [CATEGORY]: "Ballet" },
  { [DAY]: "Monday", [START]: "16:00", [END]: "16:45", [TITLE]: "Tiny Dancers", [CATEGORY]: "Kids" },
  { [DAY]: "Monday", [START]: "17:00", [END]: "18:00", [TITLE]: "Junior Jazz", [CATEGORY]: "Kids" },
  { [DAY]: "Monday", [START]: "18:00", [END]: "19:30", [TITLE]: "Salsa Level 1", [CATEGORY]: "Latin" },
  { [DAY]: "Monday", [START]: "18:30", [END]: "19:30", [TITLE]: "Hip-hop Basics", [CATEGORY]: "Street" },
  { [DAY]: "Monday", [START]: "19:30", [END]: "21:00", [TITLE]: "Ballet Advanced", [CATEGORY]: "Ballet" },
  { [DAY]: "Tuesday", [START]: "10:00", [END]: "11:00", [TITLE]: "Barre Fitness", [CATEGORY]: "Ballet" },
  { [DAY]: "Tuesday", [START]: "16:30", [END]: "17:30", [TITLE]: "Kids Breaking", [CATEGORY]: "Kids" },
  { [DAY]: "Tuesday", [START]: "17:30", [END]: "19:00", [TITLE]: "Contemporary Flow", [CATEGORY]: "Contemporary" },
  { [DAY]: "Tuesday", [START]: "19:00", [END]: "20:00", [TITLE]: "Bachata", [CATEGORY]: "Latin" },
  { [DAY]: "Tuesday", [START]: "19:00", [END]: "20:30", [TITLE]: "Krump Lab", [CATEGORY]: "Street" },
  { [DAY]: "Wednesday", [START]: "09:30", [END]: "10:30", [TITLE]: "Adult Ballet", [CATEGORY]: "Ballet" },
  { [DAY]: "Wednesday", [START]: "16:00", [END]: "16:45", [TITLE]: "Tiny Dancers", [CATEGORY]: "Kids" },
  { [DAY]: "Wednesday", [START]: "17:00", [END]: "18:30", [TITLE]: "Pointe Work", [CATEGORY]: "Ballet" },
  { [DAY]: "Wednesday", [START]: "17:30", [END]: "18:30", [TITLE]: "Waacking", [CATEGORY]: "Street" },
  { [DAY]: "Wednesday", [START]: "18:30", [END]: "19:30", [TITLE]: "Argentine Tango", [CATEGORY]: "Latin" },
  { [DAY]: "Wednesday", [START]: "19:30", [END]: "21:00", [TITLE]: "Repertory", [CATEGORY]: "Contemporary" },
  { [DAY]: "Thursday", [START]: "10:00", [END]: "11:00", [TITLE]: "Barre Fitness", [CATEGORY]: "Ballet" },
  { [DAY]: "Thursday", [START]: "16:30", [END]: "17:30", [TITLE]: "Kids Hip-hop", [CATEGORY]: "Kids" },
  { [DAY]: "Thursday", [START]: "18:00", [END]: "19:30", [TITLE]: "Salsa Level 2", [CATEGORY]: "Latin" },
  { [DAY]: "Thursday", [START]: "18:00", [END]: "19:00", [TITLE]: "Floorwork", [CATEGORY]: "Contemporary" },
  { [DAY]: "Thursday", [START]: "19:30", [END]: "21:00", [TITLE]: "Ballet Advanced", [CATEGORY]: "Ballet" },
  { [DAY]: "Friday", [START]: "17:00", [END]: "18:00", [TITLE]: "Junior Jazz", [CATEGORY]: "Kids" },
  { [DAY]: "Friday", [START]: "18:00", [END]: "19:00", [TITLE]: "House Dance", [CATEGORY]: "Street" },
  { [DAY]: "Friday", [START]: "19:00", [END]: "21:30", [TITLE]: "Salsa Social", [CATEGORY]: "Latin" },
  { [DAY]: "Friday", [START]: "20:00", [END]: "21:00", [TITLE]: "Heels Choreo", [CATEGORY]: "Street" },
  { [DAY]: "Saturday", [START]: "09:00", [END]: "10:00", [TITLE]: "Tiny Dancers", [CATEGORY]: "Kids" },
  { [DAY]: "Saturday", [START]: "10:00", [END]: "11:30", [TITLE]: "Kids Ballet", [CATEGORY]: "Kids" },
  { [DAY]: "Saturday", [START]: "10:30", [END]: "12:00", [TITLE]: "Open Class", [CATEGORY]: "Contemporary" },
  { [DAY]: "Saturday", [START]: "12:00", [END]: "13:30", [TITLE]: "Masterclass", [CATEGORY]: "Ballet" },
  { [DAY]: "Saturday", [START]: "14:00", [END]: "16:00", [TITLE]: "Choreo Lab", [CATEGORY]: "Street" },
];

// Plot: reads only data and the constants above
const events = data
  .filter((d) => d[DAY] != null && d[START] != null && d[END] != null)
  .map((d) => ({ ...d, from: toHours(d[START]), to: toHours(d[END]) }));
const seenDays = [...new Set(events.map((e) => e[DAY]))];
const days = seenDays.every((d) => WEEKDAYS.includes(d))
  ? WEEKDAYS.filter((d) => seenDays.includes(d))
  : seenDays;
const categories = [...new Set(events.map((e) => e[CATEGORY]))];

// Lanes: events that overlap in a day share its column side by side; touching events do not overlap
for (const day of days) {
  const dayEvents = events.filter((e) => e[DAY] === day).sort((a, b) => a.from - b.from || a.to - b.to);
  let cluster = [];
  let clusterEnd = -Infinity;
  for (const e of [...dayEvents, null]) {
    if (e === null || e.from >= clusterEnd) {
      const laneCount = Math.max(1, ...cluster.map((c) => c.lane + 1));
      cluster.forEach((c) => (c.lanes = laneCount));
      cluster = [];
      if (e === null) break;
    }
    const laneEnds = [...new Set(cluster.map((c) => c.lane))].map((lane) =>
      Math.max(...cluster.filter((c) => c.lane === lane).map((c) => c.to)),
    );
    const free = laneEnds.findIndex((laneEnd) => laneEnd <= e.from);
    e.lane = free === -1 ? laneEnds.length : free;
    cluster.push(e);
    clusterEnd = cluster.length === 1 ? e.to : Math.max(clusterEnd, e.to);
  }
}

const firstHour = Math.floor(Math.min(...events.map((e) => e.from)));
const lastHour = Math.ceil(Math.max(...events.map((e) => e.to)));
// Imprint palette by category; past its eight hues the rest share the muted ink instead of recycling a hue
const colorOf = (category) => t.palette[categories.indexOf(category)] ?? t.inkSoft;
// Fixed margins make the plot width known, so each block label can wrap inside its block
const dayWidth = (window.ANYPLOT_SIZE.width - MARGIN_LEFT - MARGIN_RIGHT) / days.length;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [20, 30, 20, 20],
    marginLeft: MARGIN_LEFT,
    marginRight: MARGIN_RIGHT,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "timetable-weekly · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Dance school class program, ${days[0]} to ${days[days.length - 1]}`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: {
    opposite: true,
    min: 0, // the columns' pointRange of 1 pads half a day on each side
    max: days.length - 1,
    tickPositions: days.map((_, i) => i),
    lineColor: t.inkSoft,
    tickWidth: 0,
    gridLineWidth: 0,
    plotLines: days.slice(1).map((_, i) => ({ value: i + 0.5, color: t.grid, width: 1 })),
    labels: {
      formatter: ({ value }) => days[value],
      style: { color: t.ink, fontSize: "16px", fontWeight: "600" },
    },
  },
  yAxis: {
    reversed: true,
    min: firstHour,
    max: lastHour,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 1,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    title: { text: "Time of day", style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { formatter: ({ value }) => toClock(value), style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    title: { text: CATEGORY, style: { color: t.ink, fontSize: "15px", fontWeight: "600" } },
    align: "right",
    verticalAlign: "middle",
    layout: "vertical",
    symbolRadius: 3,
    symbolHeight: 16,
    symbolWidth: 16,
    itemMarginBottom: 8,
    itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "400" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "",
    pointFormat: "<b>{point.name}</b><br>{point.day} · {point.range}<br>{series.name}",
  },
  plotOptions: {
    series: { animation: false, grouping: false, groupPadding: 0, pointPadding: 0 },
    column: {
      borderColor: t.pageBg,
      borderWidth: 1.5,
      borderRadius: 4,
      dataLabels: {
        enabled: true,
        inside: true,
        crop: false,
        align: "left",
        verticalAlign: "top",
        padding: LABEL_PADDING,
        useHTML: false,
        style: { fontSize: "13px", fontWeight: "400", textOutline: "none", textOverflow: "ellipsis" },
      },
    },
  },
  series: [
    ...categories.map((category) => ({ id: category, name: category, color: colorOf(category), data: [] })),
    ...events.map((e) => {
      const slot = COLUMN_FILL / e.lanes;
      const color = colorOf(e[CATEGORY]);
      return {
        name: e[CATEGORY],
        linkedTo: e[CATEGORY],
        color,
        threshold: e.from,
        pointRange: 1,
        pointPadding: (1 - slot) / 2,
        dataLabels: {
          color: inkOn(color),
          style: { width: `${Math.floor(dayWidth * slot - 2 * LABEL_PADDING)}px` },
          format:
            e.to - e.from >= TIME_RANGE_MIN_HOURS
              ? "<b>{point.name}</b><br>{point.range}"
              : "<b>{point.name}</b>",
        },
        data: [
          {
            x: days.indexOf(e[DAY]) - COLUMN_FILL / 2 + (e.lane + 0.5) * slot,
            y: e.to,
            name: e[TITLE],
            day: e[DAY],
            range: `${toClock(e.from)}–${toClock(e.to)}`,
          },
        ],
      };
    }),
  ],
});
