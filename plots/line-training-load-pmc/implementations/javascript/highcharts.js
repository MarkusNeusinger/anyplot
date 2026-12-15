// anyplot.ai
// line-training-load-pmc: Training Load Performance Management Chart
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-13

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const isDark = t.theme === "dark";

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const TSS = "Daily TSS"; // role: tss
const CTL = "Fitness (CTL)"; // role: ctl
const ATL = "Fatigue (ATL)"; // role: atl
const TSB = "Form (TSB)"; // role: tsb

// Constants
const LOAD_AXIS = "Training Load (TSS units)";
const ATL_DAYS = 7; // acute time constant
const CTL_DAYS = 42; // chronic time constant

// Data: replace this block with your own records, one object per day
const data = (() => {
  // No seeded RNG in the browser: a small LCG keeps the sample reproducible
  let s = 42;
  const rng = () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 0x100000000;
  };
  const days = 182; // 26-week block: build 1, build 2, peak, taper
  const start = Date.UTC(2025, 0, 1);
  const rows = [];
  let atl = 30;
  let ctl = 30;
  for (let i = 0; i < days; i++) {
    const week = Math.floor(i / 7);
    const dow = i % 7;
    const base = week < 8 ? 65 : week < 16 ? 90 : week < 22 ? 115 : 45;
    const r = rng();
    let tss;
    if (dow === 0) tss = 0; // rest day
    else if (dow === 3) tss = Math.max(0, base * 0.45 + (r - 0.5) * 20); // easy day
    else if (dow === 6) tss = Math.max(0, base * 1.9 + (r - 0.5) * 35); // long, hard day
    else tss = Math.max(0, base + (r - 0.5) * 30);
    tss = Math.round(tss);
    const tsb = ctl - atl; // form: previous-day CTL minus previous-day ATL
    atl += (tss - atl) / ATL_DAYS;
    ctl += (tss - ctl) / CTL_DAYS;
    rows.push({
      [DATE]: new Date(start + i * 86400000).toISOString().slice(0, 10),
      [TSS]: tss,
      [CTL]: Math.round(ctl * 10) / 10,
      [ATL]: Math.round(atl * 10) / 10,
      [TSB]: Math.round(tsb * 10) / 10,
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null);
const points = (col) => rows.map((d) => [new Date(d[DATE]).getTime(), d[col]]);

const first = new Date(rows[0][DATE]).getTime();
const last = new Date(rows[rows.length - 1][DATE]).getTime() + 86400000;
const span = last - first;
const tsbValues = rows.map((d) => d[TSB]).filter((v) => v != null);
const tsbHigh = Math.max(...tsbValues);
const tsbLow = Math.min(...tsbValues);

const TITLE = "Training Load PMC · line-training-load-pmc · javascript · highcharts · anyplot.ai";
const titleSize = Math.max(14, Math.round((22 * 67) / TITLE.length));

// The red fill needs more opacity on the dark page to stay visible
const negFillAlpha = isDark ? 0.55 : 0.28;
const posFillAlpha = isDark ? 0.4 : 0.25;
const bandAlpha = isDark ? 0.08 : 0.05;

// Training phases as fractions of the block: build 1, build 2, peak, taper
const phaseEdges = [0, 8 / 26, 16 / 26, 22 / 26, 1].map((f) => first + f * span);
const phases = [
  { text: "Build 1", rgb: "68,103,163", k: 1 },
  { text: "Build 2", rgb: "68,103,163", k: 1.5 },
  { text: "Peak", rgb: "174,48,48", k: 1 },
  { text: "Taper", rgb: "0,158,115", k: 1 },
];
const phaseLabelStyle = { color: t.inkSoft, fontSize: "13px", fontStyle: "italic" };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginRight: 100,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: TITLE, style: { color: t.ink, fontSize: titleSize + "px", fontWeight: "600" } },
  xAxis: {
    type: "datetime",
    lineWidth: 0,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { format: "{value:%b %d}", style: { color: t.inkSoft, fontSize: "14px" } },
    // Phase bands guide the reader through the periodization
    plotBands: phases.map((p, i) => ({
      from: phaseEdges[i],
      to: phaseEdges[i + 1],
      color: `rgba(${p.rgb},${bandAlpha * p.k})`,
      label: { text: p.text, style: phaseLabelStyle, y: 20, align: "center" },
    })),
  },
  yAxis: [
    {
      // Left: TSS, CTL and ATL share the load scale
      title: { text: LOAD_AXIS, style: { color: t.inkSoft, fontSize: "16px" } },
      min: 0,
      lineWidth: 0,
      gridLineColor: t.grid,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    },
    {
      // Right: TSB oscillates around zero on its own scale
      title: { text: TSB, style: { color: t.inkSoft, fontSize: "16px" } },
      opposite: true,
      lineWidth: 0,
      gridLineColor: "transparent",
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
      plotLines: [
        { value: 0, color: t.inkSoft, width: 1.5, dashStyle: "ShortDash", zIndex: 3 },
        // Text cues next to the green/red split
        {
          value: tsbHigh * 0.5,
          color: "transparent",
          width: 0,
          label: {
            text: "Fresh ↑",
            style: { color: t.palette[0], fontSize: "13px", fontStyle: "italic" },
            align: "right",
            x: -4,
          },
        },
        {
          value: tsbLow * 0.92,
          color: "transparent",
          width: 0,
          label: {
            text: "Fatigued ↓",
            style: { color: t.palette[4], fontSize: "13px", fontStyle: "italic" },
            align: "right",
            x: -4,
          },
        },
      ],
    },
  ],
  legend: {
    enabled: true,
    align: "center",
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    column: { borderWidth: 0, pointPadding: 0, groupPadding: 0, maxPointWidth: 4 },
    area: { marker: { enabled: false } },
    spline: { marker: { enabled: false } },
  },
  series: [
    {
      // Raw daily load: subdued bars that read as input
      name: TSS,
      type: "column",
      data: points(TSS),
      yAxis: 0,
      color: t.palette[3],
      opacity: 0.45,
      zIndex: 1,
    },
    {
      // Form: green above zero (fresh), red below (fatigued)
      name: TSB,
      type: "area",
      data: points(TSB),
      yAxis: 1,
      threshold: 0,
      color: t.palette[0],
      fillColor: `rgba(0,158,115,${posFillAlpha})`,
      negativeColor: t.palette[4],
      negativeFillColor: `rgba(174,48,48,${negFillAlpha})`,
      lineWidth: 1.5,
      zIndex: 2,
    },
    {
      // Fitness: slow, smooth
      name: CTL,
      type: "spline",
      data: points(CTL),
      yAxis: 0,
      color: t.palette[2],
      lineWidth: 3,
      zIndex: 4,
    },
    {
      // Fatigue: fast, spiky
      name: ATL,
      type: "spline",
      data: points(ATL),
      yAxis: 0,
      color: t.palette[1],
      lineWidth: 2.5,
      zIndex: 3,
    },
  ],
});
