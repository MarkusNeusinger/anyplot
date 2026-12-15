// anyplot.ai
// scatter-basic: Basic Scatter Plot
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Seeded generator: the browser has no seeded RNG
let seed = 42;
function lcg() {
    seed = (seed * 1664525 + 1013904223) & 0xffffffff;
    return (seed >>> 0) / 0xffffffff;
}
function randn() {
    const u = lcg() + 1e-10;
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * lcg());
}

// Columns: set these to your data's column names
const SPEND = "Marketing Spend ($ thousands)"; // role: x
const REVENUE = "Sales Revenue ($ thousands)"; // role: y

// Data: marketing spend vs sales revenue, 120 companies, r ≈ 0.7
const data = Array.from({ length: 120 }, () => {
    const spend = 10 + lcg() * 90;
    const revenue = 350 + 8 * spend + randn() * 210;
    return {
        [SPEND]: Math.round(spend * 10) / 10,
        [REVENUE]: Math.round(revenue * 10) / 10
    };
});

// Plot: reads only data and the constants above
Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "scatter",
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" }
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "scatter-basic · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
    },
    xAxis: {
        title: { text: SPEND, style: { color: t.inkSoft, fontSize: "16px" } },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineColor: t.grid,
        gridLineWidth: 1,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } }
    },
    yAxis: {
        title: { text: REVENUE, style: { color: t.inkSoft, fontSize: "16px" } },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineColor: t.grid,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } }
    },
    legend: { enabled: false },
    tooltip: {
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        style: { color: t.ink, fontSize: "13px" },
        pointFormat: "Spend: <b>${point.x}k</b><br>Revenue: <b>${point.y}k</b>"
    },
    plotOptions: {
        series: { animation: false },
        scatter: {
            opacity: 0.65,
            marker: {
                radius: 4,
                symbol: "circle",
                lineWidth: 1,
                lineColor: t.pageBg
            }
        }
    },
    responsive: {
        rules: [{
            condition: { maxWidth: 800 },
            chartOptions: {
                title: { style: { fontSize: "16px" } },
                xAxis: {
                    title: { style: { fontSize: "12px" } },
                    labels: { style: { fontSize: "11px" } }
                },
                yAxis: {
                    title: { style: { fontSize: "12px" } },
                    labels: { style: { fontSize: "11px" } }
                }
            }
        }]
    },
    series: [
        {
            type: "scatter",
            name: "Companies",
            data: data.map((d) => [d[SPEND], d[REVENUE]]),
            color: t.palette[0]
        }
    ]
});
