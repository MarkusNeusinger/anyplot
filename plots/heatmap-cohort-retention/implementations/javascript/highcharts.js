// anyplot.ai
// heatmap-cohort-retention: Cohort Retention Heatmap
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-20
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COHORT = "Signup cohort";  // role: cohort
const PERIOD = "Weeks since signup";  // role: period
const RETENTION = "Retention (%)";  // role: retention_rate
const COHORT_SIZE = "Cohort size";  // role: cohort_size

// Data: replace this block with your own records, one object per row
const cohortNames = ["Jan 2024", "Feb 2024", "Mar 2024", "Apr 2024", "May 2024",
                     "Jun 2024", "Jul 2024", "Aug 2024", "Sep 2024", "Oct 2024"];
const cohortSizes = [1842, 1654, 2103, 1798, 2247, 1923, 1756, 2089, 1945, 2312];
// Week-1 retention per cohort, decaying as a power law; later cohorts have fewer weeks observed
const weekOneRetention = [0.72, 0.68, 0.75, 0.70, 0.78, 0.65, 0.71, 0.74, 0.69, 0.76];
const data = cohortNames.flatMap((name, c) =>
  Array.from({ length: cohortNames.length - c }, (_, p) => ({
    [COHORT]: name,
    [PERIOD]: p,
    [RETENTION]: Math.round(100 * Math.pow(weekOneRetention[c], p)),
    [COHORT_SIZE]: cohortSizes[c]
  }))
);

// Plot: reads only data and the constants above
const cohorts = [...new Set(data.map((d) => d[COHORT]))];
const periods = [...new Set(data.map((d) => d[PERIOD]))].sort((a, b) => a - b);
const sizeOf = (name) => data.find((d) => d[COHORT] === name)[COHORT_SIZE];
const valueMax = Math.max(...data.map((d) => d[RETENTION]));

// Retention subtitle derived from the first period after signup
const weekOne = data.filter((d) => d[PERIOD] === periods[1]);
const best = weekOne.reduce((a, b) => (b[RETENTION] > a[RETENTION] ? b : a));
const mean = Math.round(weekOne.reduce((s, d) => s + d[RETENTION], 0) / weekOne.length);

// Imprint sequential (fields) ramp: low retention light, high retention dark
function rampColor(value) {
  const f = value / valueMax;
  const stops = t.seqFields;
  let i = 1;
  while (i < stops.length - 1 && f > stops[i][0]) i++;
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  const k = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  return Highcharts.color(c0).tweenTo(Highcharts.color(c1), k);
}

// Relative luminance picks the cell text color for contrast
function textColorFor(rgb) {
  const [r, g, b] = rgb.match(/\d+(\.\d+)?/g).map(Number);
  const lin = (x) => (x / 255 <= 0.04045 ? x / 255 / 12.92 : Math.pow((x / 255 + 0.055) / 1.055, 2.4));
  const L = 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
  return L < 0.22 ? "#FAF8F1" : "#1A1A17";
}

const drawn = [];

function drawAll() {
  const ch = this;
  drawn.forEach((el) => el.destroy());
  drawn.length = 0;
  const r = ch.renderer;
  const cW = ch.plotWidth / periods.length;
  const cH = ch.plotHeight / cohorts.length;

  // Cells: one rect and one label per record; missing future periods stay empty
  data.forEach((d) => {
    const x = ch.plotLeft + periods.indexOf(d[PERIOD]) * cW;
    const y = ch.plotTop + cohorts.indexOf(d[COHORT]) * cH;
    const fill = rampColor(d[RETENTION]);
    drawn.push(r.rect(x + 1, y + 1, cW - 2, cH - 2, 3).attr({ fill, zIndex: 3 }).add());
    drawn.push(
      r.text(d[RETENTION] + "%", x + cW / 2, y + cH / 2 + 5)
        .attr({ align: "center", zIndex: 4 })
        .css({ color: textColorFor(fill), fontSize: "14px", fontWeight: "700" })
        .add()
    );
  });

  // Y labels: cohort name and size
  cohorts.forEach((name, c) => {
    drawn.push(
      r.text(`${name}  (n = ${sizeOf(name).toLocaleString("en-US")})`, ch.plotLeft - 10, ch.plotTop + (c + 0.5) * cH + 4)
        .attr({ align: "right", zIndex: 3 })
        .css({ color: t.inkSoft, fontSize: "13px" })
        .add()
    );
  });

  // X labels: "Wk N", the signup column in bold
  periods.forEach((p, i) => {
    drawn.push(
      r.text(`Wk ${p}`, ch.plotLeft + (i + 0.5) * cW, ch.plotTop + ch.plotHeight + 18)
        .attr({ align: "center", zIndex: 3 })
        .css({ color: t.inkSoft, fontSize: "14px", fontWeight: i === 0 ? "700" : "400" })
        .add()
    );
  });

  // Axis titles
  drawn.push(
    r.text(PERIOD, ch.plotLeft + ch.plotWidth / 2, ch.plotTop + ch.plotHeight + 46)
      .attr({ align: "center", zIndex: 3 })
      .css({ color: t.inkSoft, fontSize: "16px" })
      .add()
  );
  drawn.push(
    r.text(COHORT, ch.plotLeft - 168, ch.plotTop + ch.plotHeight / 2)
      .attr({ align: "center", rotation: -90, zIndex: 3 })
      .css({ color: t.inkSoft, fontSize: "16px" })
      .add()
  );

  // Color bar: high retention at the top
  const bX = ch.plotLeft + ch.plotWidth + 18;
  const bW = 14;
  const nSeg = 30;
  const sH = ch.plotHeight / nSeg;
  for (let i = 0; i < nSeg; i++) {
    drawn.push(
      r.rect(bX, ch.plotTop + i * sH, bW, sH + 0.5)
        .attr({ fill: rampColor((1 - i / nSeg) * valueMax), zIndex: 3 })
        .add()
    );
  }
  [[`${valueMax}%`, ch.plotTop + 10], [`${Math.round(valueMax / 2)}%`, ch.plotTop + ch.plotHeight / 2 + 4], ["0%", ch.plotTop + ch.plotHeight + 2]]
    .forEach(([txt, y]) => {
      drawn.push(r.text(txt, bX + bW + 4, y).css({ color: t.inkSoft, fontSize: "14px" }).add());
    });
  drawn.push(
    r.text("Retention", bX + bW / 2, ch.plotTop - 8)
      .attr({ align: "center", zIndex: 3 })
      .css({ color: t.inkSoft, fontSize: "14px" })
      .add()
  );
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [90, 80, 64, 200],
    events: { load: drawAll, redraw: drawAll }
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "heatmap-cohort-retention · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
  },
  subtitle: {
    text: `${best[COHORT]} leads all cohorts with ${best[RETENTION]}% week-${best[PERIOD]} retention — average across cohorts: ${mean}%`,
    style: { color: t.inkSoft, fontSize: "14px" }
  },
  xAxis: { visible: false },
  yAxis: { visible: false, gridLineWidth: 0 },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: []
});
