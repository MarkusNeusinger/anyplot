// anyplot.ai
// titration-curve: Acid-Base Titration Curve
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VOLUME = "Volume of NaOH added (mL)";  // role: volume_ml
const PH = "pH";                              // role: ph

// Data: replace this block with your own records, one object per row
// Strong acid/strong base titration: 25 mL 0.1 M HCl titrated with 0.1 M NaOH
const C = 0.1;                    // mol/L (both acid and base)
const V_ACID = 25.0;              // mL initial acid volume
const N_ACID = C * V_ACID / 1000; // 0.0025 mol HCl

// Volumes: dense around the equivalence point for a smooth curve
const volumes = [];
for (let i = 0; i <= 47; i++) volumes.push(+(i * 0.5).toFixed(1));      // 0-23.5, step 0.5
for (let i = 236; i <= 264; i++) volumes.push(+(i / 10).toFixed(1));    // 23.6-26.4, step 0.1
for (let i = 53; i <= 100; i++) volumes.push(+(i * 0.5).toFixed(1));    // 26.5-50.0, step 0.5

const calcPH = (v) => {
    const nBase = C * v / 1000;
    const totVol = (V_ACID + v) / 1000;
    if (v < 24.999) return -Math.log10((N_ACID - nBase) / totVol);
    if (v > 25.001) return 14 + Math.log10((nBase - N_ACID) / totVol);
    return 7.0; // equivalence point: neutral pH for strong acid/strong base
};

const data = volumes.map((v) => ({ [VOLUME]: v, [PH]: +calcPH(v).toFixed(3) }));

// Plot: reads only data and the constants above
const known = data.filter((d) => d[VOLUME] != null && d[PH] != null);
const titrationData = data.map((d) => [d[VOLUME], d[PH]]);

// Central-difference derivative dpH/dV, peaks sharply at the equivalence point
const derivData = [];
for (let i = 1; i < known.length - 1; i++) {
    const dphdv = (known[i + 1][PH] - known[i - 1][PH]) / (known[i + 1][VOLUME] - known[i - 1][VOLUME]);
    derivData.push([known[i][VOLUME], +dphdv.toFixed(3)]);
}

// Equivalence point: where the derivative peaks
const peak = derivData.reduce((best, p) => (p[1] > best[1] ? p : best), derivData[0]);
const epVolume = peak[0];
const epPH = known.find((d) => d[VOLUME] === epVolume)[PH];
const volMax = Math.max(...known.map((d) => d[VOLUME]));
const derivMax = Math.max(...derivData.map((p) => p[1]));
const derivTop = Math.ceil((derivMax * 1.05) / 10) * 10;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
    animation: false,
    color:           t.palette,
    backgroundColor: "transparent",

    title: {
        text: "titration-curve · javascript · echarts · anyplot.ai",
        left: "center",
        top: 20,
        textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
    },

    legend: {
        data: [PH, "dpH/dV"],
        top: 62,
        right: 120,
        textStyle: { color: t.inkSoft, fontSize: 16 },
        icon: "roundRect",
        itemWidth: 28,
        itemHeight: 6,
    },

    grid: { left: 90, right: 115, top: 105, bottom: 90 },

    xAxis: {
        type: "value",
        name: VOLUME,
        nameLocation: "middle",
        nameGap: 50,
        nameTextStyle: { color: t.inkSoft, fontSize: 16 },
        min: 0,
        max: Math.ceil(volMax / 5) * 5,
        axisLabel: { color: t.inkSoft, fontSize: 14 },
        axisLine: { lineStyle: { color: t.inkSoft } },
        axisTick: { show: false },
        splitLine: { show: false },
    },

    yAxis: [
        {
            type: "value",
            name: PH,
            nameLocation: "middle",
            nameGap: 50,
            nameTextStyle: { color: t.palette[0], fontSize: 16 },
            min: 0,
            max: 14,
            interval: 2,
            axisLabel: { color: t.inkSoft, fontSize: 14 },
            axisLine: { show: true, lineStyle: { color: t.palette[0] } },
            axisTick: { show: false },
            splitLine: { lineStyle: { color: t.grid } },
        },
        {
            type: "value",
            name: "dpH/dV",
            nameLocation: "middle",
            nameGap: 60,
            nameTextStyle: { color: t.palette[1], fontSize: 16 },
            min: 0,
            max: derivTop,
            axisLabel: { color: t.inkSoft, fontSize: 14 },
            axisLine: { show: true, lineStyle: { color: t.palette[1] } },
            axisTick: { show: false },
            splitLine: { show: false },
        },
    ],

    series: [
        {
            name: PH,
            type: "line",
            yAxisIndex: 0,
            data: titrationData,
            showSymbol: false,
            lineStyle: { color: t.palette[0], width: 3.5 },
            itemStyle: { color: t.palette[0] },
            markLine: {
                silent: true,
                symbol: ["none", "none"],
                lineStyle: { type: "dashed", color: t.inkSoft, width: 1.5 },
                label: {
                    show: true,
                    position: "end",
                    formatter: `EP: ${epVolume} mL, pH ${epPH.toFixed(0)}`,
                    color: t.inkSoft,
                    fontSize: 13,
                },
                data: [{ xAxis: epVolume }],
            },
            markPoint: {
                data: [{
                    coord: [epVolume, epPH],
                    symbol: "circle",
                    symbolSize: 14,
                    itemStyle: {
                        color: t.palette[0],
                        borderColor: t.pageBg,
                        borderWidth: 2.5,
                    },
                }],
                label: { show: false },
            },
        },
        {
            name: "dpH/dV",
            type: "line",
            yAxisIndex: 1,
            data: derivData,
            showSymbol: false,
            lineStyle: { color: t.palette[1], width: 2.5, opacity: 0.85 },
            itemStyle: { color: t.palette[1] },
            areaStyle: { color: t.palette[1], opacity: 0.08 },
        },
    ],
});
