// anyplot.ai
// ecdf-basic: Basic ECDF Plot
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-25
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Seeded generator so the sample is identical on every render
function makeLcg(seed) {
    let s = seed >>> 0;
    return () => {
        s = (Math.imul(1664525, s) + 1013904223) >>> 0;
        return s / 4294967296;
    };
}

// Columns: set these to your data's column names
const HEIGHT = "Plant Height (cm)";  // role: values

// Data: replace this block with your own records, one object per row
// 100 plant heights from a normal distribution (Box-Muller), mean 15 cm, sd 3 cm
const rng = makeLcg(42);
const normal = () => 15.0 + 3.0 * Math.sqrt(-2 * Math.log(Math.max(rng(), 1e-10))) * Math.cos(2 * Math.PI * rng());
const data = Array.from({ length: 100 }, () => ({ [HEIGHT]: normal() }));

// Plot: reads only data and the constants above
const sorted = data.map((d) => d[HEIGHT]).filter((v) => v != null).sort((a, b) => a - b);
const n = sorted.length;
const pad = (sorted[n - 1] - sorted[0]) * 0.04;
// Virtual start at proportion 0, then a step of 1/n at each observation
const ecdf = [[sorted[0] - pad, 0], ...sorted.map((x, i) => [x, (i + 1) / n])];

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: { type: "line", backgroundColor: "transparent", animation: false,
             style: { fontFamily: "inherit" } },
    credits: { enabled: false },
    colors: t.palette,
    title: { text: "Plant Heights · ecdf-basic · javascript · highcharts · anyplot.ai",
             style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
    xAxis: { title: { text: HEIGHT, style: { color: t.inkSoft, fontSize: "16px" } },
             lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineColor: t.grid, gridLineWidth: 1,
             labels: { style: { color: t.inkSoft, fontSize: "14px" } } },
    yAxis: { title: { text: "Cumulative Proportion", style: { color: t.inkSoft, fontSize: "16px" } },
             min: 0, max: 1, tickInterval: 0.25,
             lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineColor: t.grid,
             labels: { style: { color: t.inkSoft, fontSize: "14px" },
                       formatter() { return this.value.toFixed(2); } } },
    legend: { enabled: false },
    tooltip: { enabled: false },
    plotOptions: { series: { animation: false, step: "right", marker: { enabled: false },
                             enableMouseTracking: false } },
    series: [{ name: "ECDF", data: ecdf, color: t.palette[0], lineWidth: 3 }],
});
