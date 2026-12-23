// anyplot.ai
// bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SEMESTER = "Observing semester";  // role: category
const TELESCOPE = "Telescope";  // role: group
const SCIENCE = "Science category";  // role: component
const HOURS = "Allocated observing time (h)";  // role: value

// Data: replace this block with your own records, one object per row
const semesters = ["2024A", "2024B", "2025A", "2025B"];
const hoursByTelescope = {
  "Optical 4 m": {
    "Planetary science": [180, 160, 210, 150],
    "Stellar astrophysics": [620, 580, 540, 600],
    "Galaxies": [540, 600, 620, 580],
    "Cosmology": [300, 330, 280, 360],
  },
  "Infrared 3 m": {
    "Planetary science": [90, 120, 0, 80],
    "Stellar astrophysics": [480, 450, 500, 470],
    "Galaxies": [560, 540, 600, 620],
    "Cosmology": [260, 300, 340, 310],
  },
  "Radio 25 m": {
    "Planetary science": [60, 40, 70, 50],
    "Stellar astrophysics": [520, 560, 500, 540],
    "Galaxies": [820, 780, 850, 800],
    "Cosmology": [640, 700, 680, 760],
  },
};
const data = semesters.flatMap((semester, i) =>
  Object.entries(hoursByTelescope).flatMap(([telescope, areas]) =>
    Object.entries(areas).map(([area, hours]) => ({
      [SEMESTER]: semester,
      [TELESCOPE]: telescope,
      [SCIENCE]: area,
      [HOURS]: hours[i],
    })),
  ),
);

// Plot: reads only data and the constants above
const levels = (col) => [...new Set(data.map((d) => d[col]).filter((v) => v != null))];
const categories = levels(SEMESTER);
const groups = levels(TELESCOPE);
const components = levels(SCIENCE);
const valueOf = (c, g, k) =>
  data.find((d) => d[SEMESTER] === c && d[TELESCOPE] === g && d[SCIENCE] === k)?.[HOURS] ?? null;

// One stack per group (series sharing a `stack` id), one series per component;
// the lowest drawn segment of each stack carries its group label below the baseline
const series = groups.flatMap((g) =>
  components.map((k, ki) => ({
    type: "bar",
    name: k,
    stack: g,
    barGap: "8%",
    barCategoryGap: "32%",
    itemStyle: { color: t.palette[ki], borderColor: t.pageBg, borderWidth: 1.5 },
    emphasis: { focus: "series" },
    data: categories.map((c) => {
      const v = valueOf(c, g, k);
      if (!(v > 0)) return null;
      const lowest = components.find((other) => valueOf(c, g, other) > 0);
      return lowest !== k ? v : {
        value: v,
        label: { show: true, position: "bottom", distance: 10, formatter: () => g,
                 color: t.ink, fontSize: 14 },
      };
    }),
  })),
);

const title = "Telescope Time Allocation · bar-stacked-grouped · javascript · echarts · anyplot.ai";
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: { text: title, left: "center", top: 18,
           textStyle: { color: t.ink, fontSize: Math.round(22 * Math.min(1, 67 / title.length)) } },
  legend: { data: components, top: 62, itemWidth: 22, itemHeight: 14, itemGap: 28,
            textStyle: { color: t.ink, fontSize: 16 } },
  tooltip: { trigger: "item", formatter: (p) => `${p.seriesName}<br/>${p.value} h` },
  grid: { left: 110, right: 50, top: 120, bottom: 120 },
  xAxis: { type: "category", data: categories, name: SEMESTER,
           nameLocation: "middle", nameGap: 88, nameTextStyle: { color: t.ink, fontSize: 16 },
           axisLabel: { color: t.ink, fontSize: 16, fontWeight: "bold", margin: 44 },
           axisLine: { lineStyle: { color: t.inkSoft } },
           axisTick: { show: false },
           splitLine: { show: false } },
  yAxis: { type: "value", name: HOURS, nameLocation: "middle", nameGap: 72,
           nameTextStyle: { color: t.ink, fontSize: 16 },
           axisLabel: { color: t.inkSoft, fontSize: 14 },
           axisLine: { show: false },
           splitLine: { lineStyle: { color: t.grid } } },
  series,
});
