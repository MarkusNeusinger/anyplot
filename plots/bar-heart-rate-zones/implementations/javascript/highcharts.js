// anyplot.ai
// bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
// Zone colors follow fitness convention (semantic exception to the ordinal Imprint order):
// Z1 static #6B6A63 (grey/recovery, same in both themes), Z2 blue, Z3 brand green, Z4 ochre, Z5 red
const ZONE_COLORS = ["#6B6A63", "#4467A3", "#009E73", "#BD8233", "#AE3030"];

// Columns: set these to your data's column names
const ZONE = "Zone";  // role: zone
const MINUTES = "Time (minutes)";  // role: minutes
const HR_LOW = "HR low (bpm)";  // role: hr_low
const HR_HIGH = "HR high (bpm)";  // role: hr_high

// Data: replace this block with your own records, one object per zone
const data = [
    { [ZONE]: "Z1 Recovery", [MINUTES]: 8, [HR_LOW]: 95, [HR_HIGH]: 124 },
    { [ZONE]: "Z2 Endurance", [MINUTES]: 20, [HR_LOW]: 125, [HR_HIGH]: 148 },
    { [ZONE]: "Z3 Aerobic", [MINUTES]: 17, [HR_LOW]: 149, [HR_HIGH]: 163 },
    { [ZONE]: "Z4 Threshold", [MINUTES]: 9, [HR_LOW]: 164, [HR_HIGH]: 178 },
    { [ZONE]: "Z5 Maximum", [MINUTES]: 6, [HR_LOW]: 179, [HR_HIGH]: 190 },
];

// Plot: reads only data and the constants above
const mmss = (minutes) => {
    const total = Math.round(minutes * 60);
    return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
};

const values = data.map((d) => d[MINUTES]);
const valid = values.filter((v) => v != null);
const totalMinutes = valid.reduce((a, b) => a + b, 0);
const meanMinutes = totalMinutes / valid.length;
const maxMinutes = Math.max(...valid);
const topIndex = values.indexOf(maxMinutes);
const topShare = Math.round((maxMinutes / totalMinutes) * 100);
const yMax = Math.ceil((maxMinutes * 1.25) / 5) * 5;

const categories = data.map((d) =>
    d[HR_LOW] != null && d[HR_HIGH] != null
        ? `${d[ZONE]}<br><span style="font-size:12px">${d[HR_LOW]}–${d[HR_HIGH]} bpm</span>`
        : d[ZONE],
);

Highcharts.chart("container", {
    chart: {
        type: "column",
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" },
        spacingTop: 24,
        spacingBottom: 32,
        spacingLeft: 20,
        spacingRight: 20,
    },
    credits: { enabled: false },
    title: {
        text: "bar-heart-rate-zones · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
        margin: 8,
    },
    subtitle: {
        text: `${totalMinutes}-minute criterium road race · ${data[topIndex][ZONE]} dominant at ${topShare}% of session`,
        style: { color: t.inkSoft, fontSize: "14px" },
        margin: 20,
    },
    xAxis: {
        categories,
        lineColor: t.inkSoft,
        tickColor: "transparent",
        labels: {
            useHTML: true,
            rotation: 0,
            style: { color: t.inkSoft, fontSize: "14px", textAlign: "center" },
            y: 20,
        },
        gridLineWidth: 0,
    },
    yAxis: {
        title: {
            text: MINUTES,
            style: { color: t.inkSoft, fontSize: "16px" },
        },
        gridLineColor: t.grid,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        min: 0,
        max: yMax,
        tickInterval: 5,
        // Reference line at the mean time per zone
        plotLines: [{
            value: meanMinutes,
            color: t.inkSoft,
            dashStyle: "Dash",
            width: 1.5,
            label: {
                text: `avg ${mmss(meanMinutes)}`,
                style: { color: t.inkSoft, fontSize: "12px" },
                align: "right",
                x: -4,
            },
            zIndex: 3,
        }],
    },
    legend: { enabled: false },
    tooltip: { enabled: false },
    plotOptions: {
        series: { animation: false },
        column: {
            borderWidth: 0,
            borderRadius: 5,
            pointPadding: 0.12,
            groupPadding: 0.2,
            dataLabels: {
                enabled: true,
                formatter: function () {
                    return mmss(this.y);
                },
                style: {
                    color: t.ink,
                    fontSize: "18px",
                    fontWeight: "700",
                    textOutline: "none",
                },
                verticalAlign: "top",
                y: -28,
            },
        },
    },
    series: [{
        name: MINUTES,
        colorByPoint: true,
        data: data.map((d, i) => ({
            y: d[MINUTES],
            color: ZONE_COLORS[i] ?? t.palette[i % t.palette.length],
            // The dominant zone gets a larger label to emphasise the focal insight
            ...(i === topIndex ? { dataLabels: { style: { fontSize: "22px", fontWeight: "800" } } } : {}),
        })),
    }],
});
