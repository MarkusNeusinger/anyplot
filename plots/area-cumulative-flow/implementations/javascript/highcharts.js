// anyplot.ai
// area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-18

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const STAGE = "Stage"; // role: stage
const COUNT = "Cumulative items"; // role: count

// Data: replace this block with your own records, one object per row
// Kanban delivery pipeline: cumulative item counts per stage over 90 days.
// Each stage's exit capacity is a little tighter than the one before it, so
// every band keeps a readable minimum WIP; Testing's exit rate (into Done) is
// the most undersized relative to its inflow, so its band widens the most
// over time — the dominant bottleneck a CFD is meant to surface.
const data = (() => {
  const rows = [];
  const days = 90;
  const stages = ["Backlog", "Analysis", "Development", "Testing", "Done"];
  const capacities = [Infinity, 11, 10, 9, 6];
  const dayMs = 24 * 3600 * 1000;
  const start = Date.UTC(2026, 0, 1);
  let seed = 42;
  const lcg = () => {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    return seed / 2147483648;
  };
  const cumulative = stages.map(() => new Array(days).fill(0));
  for (let day = 0; day < days; day++) {
    const arrivals = 8 + Math.round(lcg() * 8);
    cumulative[0][day] = (day === 0 ? 0 : cumulative[0][day - 1]) + arrivals;
    for (let stage = 1; stage < stages.length; stage++) {
      const prevDay = day === 0 ? 0 : cumulative[stage][day - 1];
      const available = cumulative[stage - 1][day] - prevDay;
      const capacityNoise = Math.round(lcg() * 3) - 1;
      const throughput = Math.max(0, Math.min(available, capacities[stage] + capacityNoise));
      cumulative[stage][day] = prevDay + throughput;
    }
  }
  for (let day = 0; day < days; day++) {
    const date = new Date(start + day * dayMs).toISOString();
    stages.forEach((name, i) => rows.push({ [DATE]: date, [STAGE]: name, [COUNT]: cumulative[i][day] }));
  }
  return rows;
})();

// Plot: reads only data and the constants above
const DAY_MS = 24 * 3600 * 1000;
const stages = [...new Set(data.map((d) => d[STAGE]))];
const dates = [...new Set(data.map((d) => d[DATE]))];
const times = dates.map((s) => new Date(s).getTime());

// WIP per stage = the gap between two adjacent cumulative curves (the count
// currently sitting in that stage). Stacking these additively reconstructs
// the cumulative-flow bands: the last stage has no next one, so it is its own
// cumulative count.
const cumulative = stages.map((name) => dates.map((date) => data.find((d) => d[STAGE] === name && d[DATE] === date)?.[COUNT] ?? null));
const wip = stages.map((name, i) =>
  cumulative[i].map((value, day) => (value == null ? null : value - (i + 1 < stages.length ? cumulative[i + 1][day] ?? 0 : 0)))
);

// Mark the day the second-to-last stage's band first crosses 100 items — the
// point where the bottleneck stops being a minor lag and becomes a visible pileup.
const bottleneckStage = Math.max(stages.length - 2, 0);
const bottleneckDay = wip[bottleneckStage].findIndex((value) => value != null && value >= 100);

// Highcharts stacks the first series on top (reversedStacks), so natural
// workflow order already puts the earliest stage's band at the top of the
// stack and the latest at the bottom, as the spec requires.
const series = stages.map((name, i) => ({
  name,
  type: "area",
  data: wip[i].map((value, day) => [times[day], value]),
  color: t.palette[i],
  lineColor: t.palette[i],
  fillOpacity: 1,
  lineWidth: 1.5,
  marker: { enabled: false },
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "area", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "area-cumulative-flow · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  xAxis: { type: "datetime", tickInterval: 14 * DAY_MS,
           lineColor: t.inkSoft, tickColor: t.inkSoft,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } },
           title: { text: DATE, style: { color: t.inkSoft, fontSize: "16px" } },
           plotLines: bottleneckDay < 0 ? [] : [{
             value: times[bottleneckDay], color: t.inkSoft, width: 1.5, dashStyle: "Dash", zIndex: 5,
             label: { text: `${stages[bottleneckStage]} band tops 100 items`, rotation: 0, x: 6, y: 14,
                      style: { color: t.inkSoft, fontSize: "12px" } } }] },
  yAxis: { title: { text: COUNT, style: { color: t.inkSoft, fontSize: "16px" } },
           min: 0, gridLineColor: t.grid,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } } },
  legend: { itemStyle: { color: t.inkSoft, fontSize: "14px" },
            itemHoverStyle: { color: t.ink } },
  tooltip: { shared: true, xDateFormat: "%b %e, %Y",
             backgroundColor: t.elevatedBg, borderColor: t.grid,
             style: { color: t.ink, fontSize: "13px" } },
  plotOptions: { series: { animation: false, stacking: "normal" } },
  series,
});
